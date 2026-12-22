"""Water temperature sensor."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import GlowriumConfigEntry
from .device import GlowriumDevice
from .entity import GlowriumEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: GlowriumConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([GlowriumTemperature(entry.runtime_data)])


class GlowriumTemperature(GlowriumEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_name = "Water temperature"

    def __init__(self, device: GlowriumDevice) -> None:
        super().__init__(device)
        self._attr_unique_id = f"{device.address}_temperature"

    @property
    def native_value(self) -> float | None:
        return self._device.temperature
