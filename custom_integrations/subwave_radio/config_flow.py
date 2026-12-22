"""Config flow for SUB/WAVE Radio integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    SubwaveApiClient,
    SubwaveAuthError,
    SubwaveConnectionError,
    normalize_base_url,
)
from .const import (
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_URL,
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


class SubwaveConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SUB/WAVE Radio."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            base_url = normalize_base_url(user_input[CONF_URL])
            password = user_input.get(CONF_PASSWORD) or ""
            station_name = (user_input.get(CONF_NAME) or "").strip()

            session = async_get_clientsession(self.hass)
            client = SubwaveApiClient(session, base_url, password=password or None)

            try:
                if password:
                    await client.async_authenticate()
                await client.async_get_health()
                now_playing = await client.async_get_now_playing()
            except SubwaveAuthError:
                errors["base"] = "invalid_auth"
            except SubwaveConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error validating SUB/WAVE station")
                errors["base"] = "unknown"
            else:
                if not station_name:
                    dj_info = now_playing.get("dj")
                    if isinstance(dj_info, dict) and dj_info.get("station"):
                        station_name = str(dj_info["station"])
                    else:
                        station_name = DEFAULT_NAME

                await self.async_set_unique_id(base_url.lower())
                self._abort_if_unique_id_configured()

                data: dict[str, Any] = {
                    CONF_URL: base_url,
                    CONF_NAME: station_name,
                }
                if password:
                    data[CONF_PASSWORD] = password

                return self.async_create_entry(title=station_name, data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_URL, default="http://localhost:7700"): str,
                vol.Optional(CONF_NAME, default=""): str,
                vol.Optional(CONF_PASSWORD, default=""): str,
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> SubwaveOptionsFlow:
        """Return the options flow."""
        return SubwaveOptionsFlow(config_entry)


class SubwaveOptionsFlow(config_entries.OptionsFlow):
    """Handle options for SUB/WAVE Radio."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the integration options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_interval = self._config_entry.options.get(
            CONF_SCAN_INTERVAL,
            self._config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=current_interval,
                ): vol.All(
                    vol.Coerce(int),
                    vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                ),
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
