"""Shared base entity."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .device import GlowriumDevice


class GlowriumEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, device: GlowriumDevice) -> None:
        self._device = device
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device.address)},
            connections={("bluetooth", device.address)},
            manufacturer="Glowrium",
            model="A2",
            name="Aquarium Glowrium",
        )

    @property
    def available(self) -> bool:
        return self._device.connected

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._device.register_callback(self.async_write_ha_state))
