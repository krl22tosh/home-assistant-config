"""Tank Lighting 2.0 - deliberately small local aquarium lighting controller."""
from __future__ import annotations
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import voluptuous as vol
from homeassistant.helpers import config_validation as cv
from .const import DOMAIN, PLATFORMS
from .controller import TankController

async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    hass.data.setdefault(DOMAIN, {})
    async def import_settings(call):
        controllers = hass.data.get(DOMAIN, {})
        if not controllers:
            raise vol.Invalid("Aquarium Lighting is not loaded")
        controller = next(iter(controllers.values()))
        await controller.async_import_settings(call.data["settings"])

    hass.services.async_register(
        DOMAIN,
        "import_settings",
        import_settings,
        schema=vol.Schema({vol.Required("settings"): cv.string}),
    )
    return True

async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if entry.version < 4:
        hass.config_entries.async_update_entry(entry, version=4)
    return True

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if entry.title != "Tank Lighting":
        hass.config_entries.async_update_entry(entry, title="Tank Lighting")
    controller = TankController(hass, entry)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = controller
    await controller.async_start()
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    # Migrate entity IDs by stable unique_id. This preserves registry metadata,
    # entity customizations, and the existing config-entry association.
    registry = er.async_get(hass)
    desired_ids = {
        ("select", "aquarium_lighting_v2_world"): "select.tank_world",
        ("select", "aquarium_lighting_v2_world_weather"): "select.tank_weather",
        ("select", "aquarium_lighting_v2_world_photoperiod"): "select.tank_daylight",
        ("select", "aquarium_lighting_v2_world_moonlight"): "select.tank_moonlight",
        ("select", "aquarium_lighting_v2_lighting_profile"): "select.tank_profile",
        ("switch", "aquarium_lighting_v2_schedule"): "switch.tank_schedule",
        ("switch", "aquarium_lighting_v2_random_storms"): "switch.tank_lighting_tank_random_storms",
        ("number", "aquarium_lighting_v2_transition_minutes"): "number.tank_transition",
        ("number", "aquarium_lighting_v2_sunrise_offset"): "number.tank_sunrise_offset",
        ("number", "aquarium_lighting_v2_sunset_offset"): "number.tank_sunset_offset",
        ("time", "aquarium_lighting_v2_moon_off_time"): "time.tank_moon_off",
        ("button", "aquarium_lighting_v2_storm_now"): "button.tank_storm_now",
        ("sensor", "aquarium_lighting_v2_status"): "sensor.tank_status",
    }
    for entity in list(registry.entities.values()):
        if entity.config_entry_id != entry.entry_id or entity.platform != DOMAIN:
            continue
        target = desired_ids.get((entity.domain, entity.unique_id))
        if target and entity.entity_id != target and registry.async_get(target) is None:
            registry.async_update_entity(entity.entity_id, new_entity_id=target)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the controller when fixture entity options change."""
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        controller = hass.data[DOMAIN].pop(entry.entry_id)
        await controller.async_stop()
    return unloaded
