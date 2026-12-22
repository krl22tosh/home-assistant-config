"""Minimal fixture setup for Tank Lighting."""
from __future__ import annotations
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from homeassistant.core import callback
from .const import DOMAIN

DEFAULTS = {
    "fluval_master": "light.aquarium_fluval_light",
    "colorcast": "light.aquarium_atmosphere",
    "glowrium_white": "light.aquarium_glowrium_white",
    "glowrium_blue": "light.aquarium_glowrium_blue",
    "glowrium_cyan": "light.aquarium_glowrium_cyan",
    "glowrium_red": "light.aquarium_glowrium_red",
    "glowrium_violet": "light.aquarium_glowrium_violet",
    "glowrium_uva": "light.aquarium_glowrium_uva",
}

FIELDS = {
    "fluval_master": "Fluval light (required)",
    "colorcast": "ColorCast light (optional)",
    "glowrium_white": "Glowrium white (optional)",
    "glowrium_blue": "Glowrium blue (optional)",
    "glowrium_cyan": "Glowrium cyan (optional)",
    "glowrium_red": "Glowrium red (optional)",
    "glowrium_violet": "Glowrium violet (optional)",
    "glowrium_uva": "Glowrium UVA (optional)",
}


def _schema(current=None):
    current = current or {}
    fields = {}
    for key, label in FIELDS.items():
        default = current.get(key, DEFAULTS[key])
        entity = selector.EntitySelector(selector.EntitySelectorConfig(domain="light", multiple=False))
        if key == "fluval_master":
            fields[vol.Required(key, default=default)] = entity
        else:
            fields[vol.Optional(key, default=default)] = entity
    return vol.Schema(fields)


def _fixture_error(user_input):
    """Reject mapping one physical light to multiple independent roles."""
    configured = [value for value in user_input.values() if value]
    return "fixture_entities_must_be_unique" if len(configured) != len(set(configured)) else None


class TankLightingConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 4

    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            if not user_input.get("fluval_master"):
                return self.async_show_form(step_id="user", data_schema=_schema(user_input), errors={"base": "fluval_required"})
            if error := _fixture_error(user_input):
                return self.async_show_form(step_id="user", data_schema=_schema(user_input), errors={"base": error})
            return self.async_create_entry(title="Tank Lighting", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema())

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TankLightingOptionsFlow(config_entry)


class TankLightingOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self.entry = config_entry

    async def async_step_init(self, user_input=None):
        current = {**DEFAULTS, **self.entry.data, **self.entry.options}
        if user_input is not None:
            if error := _fixture_error(user_input):
                return self.async_show_form(step_id="init", data_schema=_schema({**current, **user_input}), errors={"base": error})
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=_schema(current))
