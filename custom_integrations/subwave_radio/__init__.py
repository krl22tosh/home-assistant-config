"""The SUB/WAVE Radio integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SubwaveApiClient, SubwaveRequestError
from .const import (
    ATTR_ENTRY_ID,
    ATTR_NAME,
    ATTR_TEXT,
    CONF_PASSWORD,
    CONF_URL,
    DOMAIN,
    MAX_REQUEST_LENGTH,
    PLATFORMS,
    SERVICE_LIKE_TRACK,
    SERVICE_REQUEST_SONG,
)
from .coordinator import SubwaveDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

SERVICE_REQUEST_SONG_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_TEXT): vol.All(
            cv.string, vol.Length(min=1, max=MAX_REQUEST_LENGTH)
        ),
        vol.Optional(ATTR_NAME): cv.string,
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)

SERVICE_LIKE_TRACK_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY_ID): cv.string,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up SUB/WAVE Radio from a config entry."""
    session = async_get_clientsession(hass)
    client = SubwaveApiClient(
        session=session,
        base_url=entry.data[CONF_URL],
        password=entry.data.get(CONF_PASSWORD),
    )

    coordinator = SubwaveDataUpdateCoordinator(hass, client, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    _async_register_services(hass)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload integration when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if not hass.data.get(DOMAIN):
            hass.services.async_remove(DOMAIN, SERVICE_REQUEST_SONG)
            hass.services.async_remove(DOMAIN, SERVICE_LIKE_TRACK)
    return unload_ok


def _resolve_coordinators(
    hass: HomeAssistant, entry_id: str | None
) -> list[SubwaveDataUpdateCoordinator]:
    entries: dict[str, Any] = hass.data.get(DOMAIN, {})
    if not entries:
        raise HomeAssistantError("No SUB/WAVE Radio stations are configured.")
    if entry_id:
        coordinator = entries.get(entry_id)
        if coordinator is None:
            raise HomeAssistantError(f"Unknown SUB/WAVE config entry: {entry_id}")
        return [coordinator]
    return list(entries.values())


def _async_register_services(hass: HomeAssistant) -> None:
    """Register domain services if not already registered."""
    if not hass.services.has_service(DOMAIN, SERVICE_REQUEST_SONG):

        async def handle_request_song(call: ServiceCall) -> None:
            text: str = call.data[ATTR_TEXT]
            requester: str | None = call.data.get(ATTR_NAME)
            entry_id: str | None = call.data.get(ATTR_ENTRY_ID)

            # Resolve Home Assistant user name if requester was not explicitly passed
            if not requester and call.context.user_id:
                user = await hass.auth.async_get_user(call.context.user_id)
                if user and user.name:
                    requester = user.name.split()[0]

            for coordinator in _resolve_coordinators(hass, entry_id):
                try:
                    await coordinator.client.async_request_song(
                        text=text, name=requester
                    )
                except SubwaveRequestError as err:
                    raise HomeAssistantError(str(err)) from err
                await coordinator.async_request_refresh()

        hass.services.async_register(
            DOMAIN,
            SERVICE_REQUEST_SONG,
            handle_request_song,
            schema=SERVICE_REQUEST_SONG_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_LIKE_TRACK):

        async def handle_like_track(call: ServiceCall) -> None:
            entry_id: str | None = call.data.get(ATTR_ENTRY_ID)
            for coordinator in _resolve_coordinators(hass, entry_id):
                try:
                    await coordinator.client.async_like_track()
                except SubwaveRequestError as err:
                    raise HomeAssistantError(str(err)) from err
                await coordinator.async_request_refresh()

        hass.services.async_register(
            DOMAIN,
            SERVICE_LIKE_TRACK,
            handle_like_track,
            schema=SERVICE_LIKE_TRACK_SCHEMA,
        )
