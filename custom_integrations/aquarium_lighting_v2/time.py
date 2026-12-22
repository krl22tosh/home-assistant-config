"""Schedule time controls and moonlight cutoff."""
from datetime import time as dt_time
from homeassistant.components.time import TimeEntity
from .const import DOMAIN

class TankTimeSetting(TimeEntity):
    _attr_has_entity_name = False
    def __init__(self, controller, key, name, unique_id, icon):
        self.controller = controller; self.key = key
        self._attr_name = name; self._attr_unique_id = unique_id; self._attr_icon = icon
        self._attr_suggested_object_id = {"sunrise_time": "tank_sunrise_time", "sunset_time": "tank_sunset_time", "moon_off_time": "tank_moon_off"}[key]
        self._attr_device_info = {"identifiers": {(DOMAIN, controller.entry.entry_id)}, "name": "Tank Lighting", "manufacturer": "Tank Lighting"}
    @property
    def native_value(self): return getattr(self.controller, self.key)
    async def async_set_value(self, value: dt_time):
        if self.key == "moon_off_time": await self.controller.async_set_moon_off_time(value)
        else: await self.controller.async_set_schedule_time("sunrise" if self.key == "sunrise_time" else "sunset", value)
        self.async_write_ha_state()

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        TankTimeSetting(c, "sunrise_time", "Tank Sunrise Time", "aquarium_lighting_v3_sunrise_time", "mdi:weather-sunset-up"),
        TankTimeSetting(c, "sunset_time", "Tank Sunset Time", "aquarium_lighting_v3_sunset_time", "mdi:weather-sunset-down"),
        TankTimeSetting(c, "moon_off_time", "Tank Blackout Time", "aquarium_lighting_v2_moon_off_time", "mdi:moon-waning-crescent"),
    ])
