"""One simple manual action."""
from homeassistant.components.button import ButtonEntity
from .const import DOMAIN

class TankStormButton(ButtonEntity):
    _attr_name = "Tank Storm Now"
    _attr_has_entity_name = False
    _attr_unique_id = "aquarium_lighting_v2_storm_now"
    _attr_icon = "mdi:weather-lightning-rainy"
    def __init__(self, controller):
        self.controller = controller
        self._attr_device_info = {
            "identifiers": {(DOMAIN, controller.entry.entry_id)},
            "name": "Tank Lighting", "manufacturer": "Tank Lighting",
        }
    async def async_press(self):
        await self.controller.async_storm_now()

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([TankStormButton(hass.data[DOMAIN][entry.entry_id])])
