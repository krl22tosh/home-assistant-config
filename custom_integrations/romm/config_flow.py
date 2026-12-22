"""Config flow for RomM integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import RommApiClient, RommApiError, RommAuthError, RommConnectionError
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
)

_LOGGER = logging.getLogger(__name__)


def _normalize_url(raw_url: str) -> str:
    url = raw_url.strip().rstrip("/")
    if url and not url.startswith(("http://", "https://")):
        url = f"http://{url}"
    if url.endswith("/api"):
        url = url[:-4]
    return url


class RommConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for RomM."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        error_detail = ""

        if user_input is not None:
            url = _normalize_url(user_input[CONF_URL])
            username = user_input.get(CONF_USERNAME, "").strip()
            password = user_input.get(CONF_PASSWORD, "")
            verify_ssl = user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)

            await self.async_set_unique_id(url.lower())
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass, verify_ssl=verify_ssl)
            client = RommApiClient(session, url, username, password)

            try:
                await client.async_test_connection()
            except RommAuthError as err:
                _LOGGER.warning("RomM auth error for %s: %s", url, err)
                errors["base"] = "invalid_auth"
                error_detail = str(err)
            except (RommConnectionError, TimeoutError) as err:
                _LOGGER.warning("RomM connection error for %s: %s", url, err)
                errors["base"] = "cannot_connect"
                error_detail = str(err)
            except RommApiError as err:
                _LOGGER.warning("RomM API error for %s: %s", url, err)
                errors["base"] = "api_error"
                error_detail = str(err)
            except Exception as err:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception connecting to RomM at %s", url)
                errors["base"] = "unknown"
                error_detail = f"{type(err).__name__}: {err}"
            else:
                data = {
                    CONF_URL: url,
                    CONF_USERNAME: username,
                    CONF_PASSWORD: password,
                    CONF_VERIFY_SSL: verify_ssl,
                    CONF_ENABLE_PANEL: user_input.get(
                        CONF_ENABLE_PANEL, DEFAULT_ENABLE_PANEL
                    ),
                    CONF_PANEL_TITLE: user_input.get(
                        CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE
                    ),
                    CONF_PANEL_ICON: user_input.get(
                        CONF_PANEL_ICON, DEFAULT_PANEL_ICON
                    ),
                }
                return self.async_create_entry(title=f"RomM ({url})", data=data)

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_URL,
                    default=(user_input or {}).get(CONF_URL, "http://"),
                ): str,
                vol.Optional(
                    CONF_USERNAME,
                    default=(user_input or {}).get(CONF_USERNAME, ""),
                ): str,
                vol.Optional(
                    CONF_PASSWORD,
                    default=(user_input or {}).get(CONF_PASSWORD, ""),
                ): str,
                vol.Optional(
                    CONF_VERIFY_SSL,
                    default=(user_input or {}).get(
                        CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL
                    ),
                ): bool,
                vol.Optional(
                    CONF_ENABLE_PANEL,
                    default=(user_input or {}).get(
                        CONF_ENABLE_PANEL, DEFAULT_ENABLE_PANEL
                    ),
                ): bool,
                vol.Optional(
                    CONF_PANEL_TITLE,
                    default=(user_input or {}).get(
                        CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE
                    ),
                ): str,
                vol.Optional(
                    CONF_PANEL_ICON,
                    default=(user_input or {}).get(
                        CONF_PANEL_ICON, DEFAULT_PANEL_ICON
                    ),
                ): str,
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={"error_detail": error_detail},
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> RommOptionsFlowHandler:
        """Get the options flow for this handler."""
        return RommOptionsFlowHandler(config_entry)


class RommOptionsFlowHandler(config_entries.OptionsFlow):
    """Handle RomM options."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self._config_entry.data, **self._config_entry.options}
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_ENABLE_PANEL,
                    default=current.get(CONF_ENABLE_PANEL, DEFAULT_ENABLE_PANEL),
                ): bool,
                vol.Optional(
                    CONF_PANEL_TITLE,
                    default=current.get(CONF_PANEL_TITLE, DEFAULT_PANEL_TITLE),
                ): str,
                vol.Optional(
                    CONF_PANEL_ICON,
                    default=current.get(CONF_PANEL_ICON, DEFAULT_PANEL_ICON),
                ): str,
                vol.Optional(
                    CONF_EJS_CDN,
                    default=current.get(CONF_EJS_CDN, DEFAULT_EJS_CDN),
                ): str,
                vol.Optional(
                    CONF_VERIFY_SSL,
                    default=current.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
                ): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
