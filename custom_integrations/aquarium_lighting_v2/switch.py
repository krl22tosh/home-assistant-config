from homeassistant.components.switch import SwitchEntity
from .const import DOMAIN

class TankScheduleSwitch(SwitchEntity):
    _attr_name = "Tank Schedule"
    _attr_has_entity_name = False
    _attr_unique_id = "aquarium_lighting_v2_schedule"
    _attr_icon = "mdi:calendar-clock"
    def __init__(self, controller):
        self.controller = controller
        self._attr_device_info = {"identifiers": {(DOMAIN, controller.entry.entry_id)}, "name": "Tank Lighting", "manufacturer": "Tank Lighting"}
    @property
    def is_on(self): return self.controller.schedule_enabled
    async def async_turn_on(self): await self.controller.async_set_schedule(True)
    async def async_turn_off(self): await self.controller.async_set_schedule(False)

class TankRandomStormsSwitch(SwitchEntity):
    _attr_suggested_object_id = "tank_lighting_tank_random_storms"
    _attr_name = "Tank Random Storms"
    _attr_has_entity_name = False
    _attr_unique_id = "aquarium_lighting_v2_random_storms"
    _attr_icon = "mdi:weather-lightning"

    def __init__(self, controller):
        self.controller = controller
        self._attr_device_info = {"identifiers": {(DOMAIN, controller.entry.entry_id)}, "name": "Tank Lighting", "manufacturer": "Tank Lighting"}

    @property
    def is_on(self):
        return self.controller.random_storms

    async def async_turn_on(self):
        await self.controller.async_set_random_storms(True)

    async def async_turn_off(self):
        await self.controller.async_set_random_storms(False)

class TankRotationSwitch(SwitchEntity):
    _attr_has_entity_name = False
    def __init__(self, controller, key, name, unique_id, icon):
        self.controller = controller; self.key = key
        self._attr_name = name; self._attr_unique_id = unique_id; self._attr_icon = icon
        self._attr_suggested_object_id = f"tank_{key}_rotation" if key != "events" else "tank_event_rotation"
        self._attr_device_info = {"identifiers": {(DOMAIN, controller.entry.entry_id)}, "name": "Tank Lighting", "manufacturer": "Tank Lighting"}
    @property
    def is_on(self): return self.controller.rotation_enabled.get(self.key, False)
    async def async_turn_on(self):
        await self.controller.async_set_rotation(self.key, True); self.async_write_ha_state()
    async def async_turn_off(self):
        await self.controller.async_set_rotation(self.key, False); self.async_write_ha_state()

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    rotations = [
        ("world", "World Rotation", "world_rotation", "mdi:earth"),
        ("weather", "Weather Rotation", "weather_rotation", "mdi:weather-partly-cloudy"),
        ("atmosphere", "Atmosphere Rotation", "atmosphere_rotation", "mdi:weather-cloudy"),
        ("mood", "Mood Rotation", "mood_rotation", "mdi:palette-swatch"),
        ("director", "Director Rotation", "director_rotation", "mdi:movie-open"),
        ("spectrum", "Spectrum Rotation", "spectrum_rotation", "mdi:palette"),
        ("moonlight", "Moonlight Rotation", "moonlight_rotation", "mdi:moon-waning-crescent"),
        ("events", "Cinematic Event Rotation", "event_rotation", "mdi:movie-roll"),
    ]
    async_add_entities([TankScheduleSwitch(c), TankRandomStormsSwitch(c), *[TankRotationSwitch(c, *item) for item in rotations]])
