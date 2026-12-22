"""Sensor platform for RomM."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import RommDataUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RomM sensors based on a config entry."""
    coordinator: RommDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]
    async_add_entities(
        [
            RommTotalRomsSensor(coordinator, entry),
            RommTotalPlatformsSensor(coordinator, entry),
        ]
    )


class RommTotalRomsSensor(
    CoordinatorEntity[RommDataUpdateCoordinator], SensorEntity
):
    """Sensor reporting total ROM count in RomM."""

    _attr_has_entity_name = True
    _attr_name = "Total ROMs"
    _attr_icon = "mdi:gamepad-variant"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: RommDataUpdateCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_total_roms"

    @property
    def native_value(self) -> int:
        if not self.coordinator.data:
            return 0
        return int(self.coordinator.data.get("total_roms", 0))


class RommTotalPlatformsSensor(
    CoordinatorEntity[RommDataUpdateCoordinator], SensorEntity
):
    """Sensor reporting total platforms in RomM."""

    _attr_has_entity_name = True
    _attr_name = "Total Platforms"
    _attr_icon = "mdi:controller"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: RommDataUpdateCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_total_platforms"

    @property
    def native_value(self) -> int:
        if not self.coordinator.data:
            return 0
        return int(self.coordinator.data.get("platform_count", 0))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.coordinator.data:
            return {}
        platforms = self.coordinator.data.get("platforms", [])
        return {
            "platforms": {
                p.get("name", p.get("slug", "unknown")): p.get("rom_count", 0)
                for p in platforms
            }
        }
