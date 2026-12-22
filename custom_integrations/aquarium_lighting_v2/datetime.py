"""One-date schedule override start (sunrise anchor)."""
from homeassistant.components.datetime import DateTimeEntity
from homeassistant.util import dt as dt_util
from .const import DOMAIN

class TankScheduleDateTime(DateTimeEntity):
    _attr_name = "Tank Schedule Date & Time"
    _attr_has_entity_name = False
    _attr_unique_id = "aquarium_lighting_v3_schedule_datetime"
    _attr_icon = "mdi:calendar-clock"
    _attr_suggested_object_id = "tank_schedule_datetime"
    def __init__(self, controller):
        self.controller = controller
        self._attr_device_info = {"identifiers": {(DOMAIN, controller.entry.entry_id)}, "name": "Tank Lighting", "manufacturer": "Tank Lighting"}
    @property
    def native_value(self): return self.controller.schedule_datetime
    async def async_set_value(self, value):
        await self.controller.async_set_schedule_datetime(value)
        self.async_write_ha_state()

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([TankScheduleDateTime(hass.data[DOMAIN][entry.entry_id])])
