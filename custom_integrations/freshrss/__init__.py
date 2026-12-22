"""The FreshRSS integration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import (
    Event,
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import FreshRSSClient, FreshRSSConnectionError
from .const import (
    CONF_API_PASSWORD,
    CONF_STREAM_ID,
    CONF_SUMMARY_LENGTH,
    CONF_URL,
    CONF_USERNAME,
    CONF_VERIFY_SSL,
    DEFAULT_STORY_FETCH_COUNT,
    DEFAULT_STREAM_ID,
    DEFAULT_SUMMARY_LENGTH,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    SERVICE_GET_STORIES,
    SERVICE_MARK_READ,
    SERVICE_REFRESH,
    SERVICE_SEND_DIGEST,
    SERVICE_SEND_LATEST,
    SERVICE_STAR_STORY,
)
from .coordinator import FreshRSSDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BUTTON, Platform.SWITCH]

GET_STORIES_SCHEMA = vol.Schema(
    {
        vol.Optional("limit", default=DEFAULT_STORY_FETCH_COUNT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=200)
        ),
        vol.Optional("unread_only", default=False): bool,
        vol.Optional("stream_id"): str,
    }
)

SEND_DIGEST_SCHEMA = vol.Schema(
    {
        vol.Optional("limit", default=10): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=25)
        ),
        vol.Optional("unread_only", default=True): bool,
        vol.Optional("stream_id"): str,
        vol.Optional("notify_service"): str,
        vol.Optional("title"): str,
    }
)

ITEM_ACTION_SCHEMA = vol.Schema(
    {
        vol.Required("item_id"): str,
    }
)

_ACTION_LISTENER_KEY = f"{DOMAIN}_mobile_action_unsub"
_PANEL_REGISTERED_KEY = f"{DOMAIN}_panel_registered"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up FreshRSS from a config entry."""
    session = async_get_clientsession(hass)
    client = FreshRSSClient(
        session=session,
        base_url=entry.data[CONF_URL],
        username=entry.data[CONF_USERNAME],
        api_password=entry.data[CONF_API_PASSWORD],
        verify_ssl=entry.data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
    )

    coordinator = FreshRSSDataUpdateCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    _async_register_services(hass)
    _async_register_action_listener(hass)
    await _async_register_panel(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a FreshRSS config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        domain_data: dict[str, Any] = hass.data.get(DOMAIN, {})
        domain_data.pop(entry.entry_id, None)
        remaining_coordinators = [
            v
            for v in domain_data.values()
            if isinstance(v, FreshRSSDataUpdateCoordinator)
        ]
        if not remaining_coordinators:
            for svc in (
                SERVICE_REFRESH,
                SERVICE_SEND_LATEST,
                SERVICE_GET_STORIES,
                SERVICE_SEND_DIGEST,
                SERVICE_MARK_READ,
                SERVICE_STAR_STORY,
            ):
                hass.services.async_remove(DOMAIN, svc)
            unsub = domain_data.pop(_ACTION_LISTENER_KEY, None)
            if callable(unsub):
                unsub()
            if domain_data.pop(_PANEL_REGISTERED_KEY, False):
                frontend.async_remove_panel(hass, DOMAIN)
    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload entry when options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


def _get_coordinators(hass: HomeAssistant) -> list[FreshRSSDataUpdateCoordinator]:
    return [
        v
        for v in hass.data.get(DOMAIN, {}).values()
        if isinstance(v, FreshRSSDataUpdateCoordinator)
    ]


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Auto-create the FreshRSS sidebar dashboard panel once."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get(_PANEL_REGISTERED_KEY):
        return

    frontend_dir = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                url_path=f"/{DOMAIN}_static",
                path=str(frontend_dir),
                cache_headers=False,
            )
        ]
    )

    await panel_custom.async_register_panel(
        hass=hass,
        frontend_url_path=DOMAIN,
        webcomponent_name="freshrss-panel",
        sidebar_title="FreshRSS",
        sidebar_icon="mdi:rss",
        module_url=f"/{DOMAIN}_static/freshrss-panel.js?v=1.1.0",
        embed_iframe=False,
        require_admin=False,
    )
    domain_data[_PANEL_REGISTERED_KEY] = True


def _async_register_action_listener(hass: HomeAssistant) -> None:
    """Listen for Companion App lock-screen notification button actions."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if _ACTION_LISTENER_KEY in domain_data:
        return

    async def handle_mobile_action(event: Event) -> None:
        action = str(event.data.get("action") or "")
        if not action.startswith("FRESHRSS_"):
            return

        for coordinator in _get_coordinators(hass):
            action_type, item_id = coordinator.resolve_action_item_id(action)
            if not action_type or not item_id:
                continue
            try:
                if action_type == "mark_read":
                    await coordinator.client.async_mark_as_read([item_id])
                    await coordinator.async_request_refresh()
                elif action_type == "star":
                    await coordinator.client.async_star_items([item_id])
            except FreshRSSConnectionError as err:
                _LOGGER.error(
                    "Failed to execute FreshRSS action '%s' for %s: %s",
                    action_type,
                    item_id,
                    err,
                )
            return

    domain_data[_ACTION_LISTENER_KEY] = hass.bus.async_listen(
        "mobile_app_notification_action",
        handle_mobile_action,
    )


def _async_register_services(hass: HomeAssistant) -> None:
    """Register FreshRSS services once."""
    if hass.services.has_service(DOMAIN, SERVICE_REFRESH):
        return

    async def handle_refresh(_call: ServiceCall) -> None:
        for coordinator in _get_coordinators(hass):
            await coordinator.async_request_refresh()

    async def handle_send_latest(_call: ServiceCall) -> None:
        for coordinator in _get_coordinators(hass):
            if coordinator.data:
                pool = coordinator.data.stories or coordinator.data.recent_stories
                if pool:
                    await coordinator.async_dispatch_story(pool[0])

    async def handle_get_stories(call: ServiceCall) -> ServiceResponse:
        limit: int = call.data.get("limit", DEFAULT_STORY_FETCH_COUNT)
        unread_only: bool = call.data.get("unread_only", False)
        override_stream: str | None = call.data.get("stream_id")

        all_stories: list[dict[str, Any]] = []
        for coordinator in _get_coordinators(hass):
            stream_id = override_stream or str(
                coordinator.get_option(CONF_STREAM_ID, DEFAULT_STREAM_ID)
            )
            summary_length = int(
                coordinator.get_option(CONF_SUMMARY_LENGTH, DEFAULT_SUMMARY_LENGTH)
            )
            stories = await coordinator.client.async_get_stories(
                stream_id=stream_id,
                count=limit,
                summary_length=summary_length,
                unread_only=unread_only,
            )
            all_stories.extend(s.as_dict() for s in stories)

        return {"stories": all_stories[:limit]}

    async def handle_send_digest(call: ServiceCall) -> None:
        for coordinator in _get_coordinators(hass):
            await coordinator.async_send_digest(
                limit=call.data.get("limit", 10),
                stream_id=call.data.get("stream_id"),
                unread_only=call.data.get("unread_only", True),
                notify_service=call.data.get("notify_service"),
                title=call.data.get("title"),
            )

    async def handle_mark_read(call: ServiceCall) -> None:
        item_id = str(call.data["item_id"])
        for coordinator in _get_coordinators(hass):
            await coordinator.client.async_mark_as_read([item_id])
            await coordinator.async_request_refresh()

    async def handle_star_story(call: ServiceCall) -> None:
        item_id = str(call.data["item_id"])
        for coordinator in _get_coordinators(hass):
            await coordinator.client.async_star_items([item_id])

    hass.services.async_register(DOMAIN, SERVICE_REFRESH, handle_refresh)
    hass.services.async_register(DOMAIN, SERVICE_SEND_LATEST, handle_send_latest)
    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_STORIES,
        handle_get_stories,
        schema=GET_STORIES_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_DIGEST,
        handle_send_digest,
        schema=SEND_DIGEST_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_MARK_READ,
        handle_mark_read,
        schema=ITEM_ACTION_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_STAR_STORY,
        handle_star_story,
        schema=ITEM_ACTION_SCHEMA,
    )
