"""The RomM (ROM Manager) integration."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import RommApiClient
from .const import (
    CONF_EJS_CDN,
    CONF_ENABLE_PANEL,
    CONF_PANEL_ICON,
    CONF_PANEL_TITLE,
    CONF_PASSWORD,
    CONF_URL,
    CONF_USERNAME,
    CONF_VERIFY_SSL,
    DEFAULT_EJS_CDN,
    DEFAULT_ENABLE_PANEL,
    DEFAULT_PANEL_ICON,
    DEFAULT_PANEL_TITLE,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    PLATFORMS_HA,
)
from .coordinator import RommDataUpdateCoordinator
from .views import async_register_views

_LOGGER = logging.getLogger(__name__)

FRONTEND_URL_BASE = "/romm_static"
PANEL_URL_PATH = "romm"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up RomM from a config entry."""
    domain_data = hass.data.setdefault(DOMAIN, {})

    merged = {**entry.data, **entry.options}
    url = merged[CONF_URL]
    username = merged.get(CONF_USERNAME, "")
    password = merged.get(CONF_PASSWORD, "")
    verify_ssl = merged.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
    ejs_cdn = merged.get(CONF_EJS_CDN, DEFAULT_EJS_CDN)

    session = async_get_clientsession(hass, verify_ssl=verify_ssl)
    client = RommApiClient(session, url, username, password)

    coordinator = RommDataUpdateCoordinator(hass, client)
    await coordinator.async_config_entry_first_refresh()

    domain_data[entry.entry_id] = {
        "client": client,
        "coordinator": coordinator,
        "ejs_cdn": ejs_cdn,
    }

    async_register_views(hass)
    await _async_register_frontend(hass, merged)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS_HA)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def _async_register_frontend(hass: HomeAssistant, config: dict) -> None:
    """Register static assets, Lovelace card, and optional sidebar panel."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    frontend_dir = Path(__file__).parent / "frontend"

    if not domain_data.get("_static_registered"):
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    FRONTEND_URL_BASE, str(frontend_dir), cache_headers=False
                )
            ]
        )
        frontend.add_extra_js_url(hass, f"{FRONTEND_URL_BASE}/romm-card.js")
        domain_data["_static_registered"] = True

    enable_panel = config.get(CONF_ENABLE_PANEL, DEFAULT_ENABLE_PANEL)
    panel_title = config.get(CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE)
    panel_icon = config.get(CONF_PANEL_ICON, DEFAULT_PANEL_ICON)

    if enable_panel:
        await panel_custom.async_register_panel(
            hass,
            webcomponent_name="romm-panel",
            frontend_url_path=PANEL_URL_PATH,
            sidebar_title=panel_title,
            sidebar_icon=panel_icon,
            module_url=f"{FRONTEND_URL_BASE}/romm-panel.js",
            require_admin=False,
        )
        domain_data["_panel_registered"] = True
    elif domain_data.get("_panel_registered"):
        frontend.async_remove_panel(hass, PANEL_URL_PATH)
        domain_data["_panel_registered"] = False


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS_HA)
    if unload_ok:
        domain_data = hass.data.get(DOMAIN, {})
        domain_data.pop(entry.entry_id, None)
        remaining_entries = [
            k for k in domain_data if not str(k).startswith("_")
        ]
        if not remaining_entries and domain_data.get("_panel_registered"):
            frontend.async_remove_panel(hass, PANEL_URL_PATH)
            domain_data["_panel_registered"] = False
    return unload_ok
