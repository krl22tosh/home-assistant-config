"""Config flow for FreshRSS integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    FreshRSSAuthError,
    FreshRSSClient,
    FreshRSSConnectionError,
    normalize_greader_base_url,
)
from .const import (
    CONF_API_PASSWORD,
    CONF_AUTO_NOTIFY,
    CONF_INCLUDE_IMAGE,
    CONF_MARK_READ_ON_NOTIFY,
    CONF_MAX_STORIES_PER_POLL,
    CONF_NOTIFY_SERVICE,
    CONF_SCAN_INTERVAL,
    CONF_STORY_FETCH_COUNT,
    CONF_STREAM_ID,
    CONF_SUMMARY_LENGTH,
    CONF_URL,
    CONF_USERNAME,
    CONF_VERIFY_SSL,
    DEFAULT_AUTO_NOTIFY,
    DEFAULT_INCLUDE_IMAGE,
    DEFAULT_MARK_READ_ON_NOTIFY,
    DEFAULT_MAX_STORIES_PER_POLL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STORY_FETCH_COUNT,
    DEFAULT_STREAM_ID,
    DEFAULT_SUMMARY_LENGTH,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class FreshRSSConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for FreshRSS."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            normalized_base = normalize_greader_base_url(user_input[CONF_URL])
            unique_id = f"{normalized_base}::{user_input[CONF_USERNAME].strip().lower()}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass)
            client = FreshRSSClient(
                session=session,
                base_url=user_input[CONF_URL],
                username=user_input[CONF_USERNAME].strip(),
                api_password=user_input[CONF_API_PASSWORD],
                verify_ssl=user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
            )

            try:
                await client.async_authenticate()
            except FreshRSSAuthError:
                errors["base"] = "invalid_auth"
            except FreshRSSConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error authenticating with FreshRSS")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=f"FreshRSS ({user_input[CONF_USERNAME].strip()})",
                    data={
                        CONF_URL: user_input[CONF_URL].strip(),
                        CONF_USERNAME: user_input[CONF_USERNAME].strip(),
                        CONF_API_PASSWORD: user_input[CONF_API_PASSWORD],
                        CONF_VERIFY_SSL: user_input.get(
                            CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL
                        ),
                        CONF_NOTIFY_SERVICE: user_input.get(
                            CONF_NOTIFY_SERVICE, ""
                        ).strip(),
                    },
                )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_URL): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.URL)
                ),
                vol.Required(CONF_USERNAME): TextSelector(),
                vol.Required(CONF_API_PASSWORD): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Optional(
                    CONF_NOTIFY_SERVICE, default="persistent_notification"
                ): TextSelector(),
                vol.Optional(CONF_VERIFY_SSL, default=DEFAULT_VERIFY_SSL): BooleanSelector(),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return FreshRSSOptionsFlowHandler(config_entry)


class FreshRSSOptionsFlowHandler(OptionsFlow):
    """Handle FreshRSS options."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._config_entry = config_entry

    def _current(self, key: str, default: Any) -> Any:
        if key in self._config_entry.options:
            return self._config_entry.options[key]
        if key in self._config_entry.data:
            return self._config_entry.data[key]
        return default

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the FreshRSS options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_NOTIFY_SERVICE,
                    default=self._current(CONF_NOTIFY_SERVICE, ""),
                ): TextSelector(),
                vol.Optional(
                    CONF_AUTO_NOTIFY,
                    default=self._current(CONF_AUTO_NOTIFY, DEFAULT_AUTO_NOTIFY),
                ): BooleanSelector(),
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=self._current(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=60,
                        max=86400,
                        step=30,
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(
                    CONF_STREAM_ID,
                    default=self._current(CONF_STREAM_ID, DEFAULT_STREAM_ID),
                ): TextSelector(),
                vol.Optional(
                    CONF_STORY_FETCH_COUNT,
                    default=self._current(
                        CONF_STORY_FETCH_COUNT, DEFAULT_STORY_FETCH_COUNT
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=10,
                        max=200,
                        step=5,
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(
                    CONF_MAX_STORIES_PER_POLL,
                    default=self._current(
                        CONF_MAX_STORIES_PER_POLL, DEFAULT_MAX_STORIES_PER_POLL
                    ),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=1,
                        max=25,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(
                    CONF_SUMMARY_LENGTH,
                    default=self._current(CONF_SUMMARY_LENGTH, DEFAULT_SUMMARY_LENGTH),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=80,
                        max=1000,
                        step=20,
                        mode=NumberSelectorMode.BOX,
                    )
                ),
                vol.Optional(
                    CONF_INCLUDE_IMAGE,
                    default=self._current(CONF_INCLUDE_IMAGE, DEFAULT_INCLUDE_IMAGE),
                ): BooleanSelector(),
                vol.Optional(
                    CONF_MARK_READ_ON_NOTIFY,
                    default=self._current(
                        CONF_MARK_READ_ON_NOTIFY, DEFAULT_MARK_READ_ON_NOTIFY
                    ),
                ): BooleanSelector(),
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
