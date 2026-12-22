"""Binary sensor platform for SUB/WAVE Radio."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SubwaveDataUpdateCoordinator
from .entity import SubwaveEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SUB/WAVE Radio binary sensors."""
    coordinator: SubwaveDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SubwaveOnAirBinarySensor(coordinator)])


class SubwaveOnAirBinarySensor(SubwaveEntity, BinarySensorEntity):
    """Binary sensor indicating whether the SUB/WAVE station is on-air."""

    _attr_translation_key = "on_air"
    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_icon = "mdi:broadcast"

    def __init__(self, coordinator: SubwaveDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "on_air")

    @property
    def is_on(self) -> bool:
        """Return true if the station reports on-air."""
        if self.coordinator.data is None:
            return False
        return self.coordinator.data.healthy

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """Return raw health status string."""
        if self.coordinator.data is None:
            return None
        return {"status": self.coordinator.data.status}
