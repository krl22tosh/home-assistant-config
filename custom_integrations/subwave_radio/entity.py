"""Base entity for SUB/WAVE Radio."""

from __future__ import annotations

from homeassistant.const import CONF_NAME
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_URL, DEFAULT_NAME, DOMAIN
from .coordinator import SubwaveDataUpdateCoordinator


class SubwaveEntity(CoordinatorEntity[SubwaveDataUpdateCoordinator]):
    """Base class for SUB/WAVE Radio entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SubwaveDataUpdateCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        station_name = entry.data.get(CONF_NAME, DEFAULT_NAME)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            entry_type=DeviceEntryType.SERVICE,
            identifiers={(DOMAIN, entry.entry_id)},
            name=station_name,
            manufacturer="SUB/WAVE",
            model="Agentic AI Radio Station",
            configuration_url=entry.data.get(CONF_URL),
        )
