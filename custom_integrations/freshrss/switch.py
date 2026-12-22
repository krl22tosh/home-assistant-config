"""Switch platform for FreshRSS."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_AUTO_NOTIFY,
    CONF_INCLUDE_IMAGE,
    CONF_MARK_READ_ON_NOTIFY,
    DEFAULT_AUTO_NOTIFY,
    DEFAULT_INCLUDE_IMAGE,
    DEFAULT_MARK_READ_ON_NOTIFY,
    DOMAIN,
)
from .coordinator import FreshRSSDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class FreshRSSSwitchDescription(SwitchEntityDescription):
    """Describes a FreshRSS option switch."""

    option_key: str
    default_value: bool


SWITCH_DESCRIPTIONS: tuple[FreshRSSSwitchDescription, ...] = (
    FreshRSSSwitchDescription(
        key="auto_notify",
        name="Auto notifications",
        icon="mdi:bell-outline",
        option_key=CONF_AUTO_NOTIFY,
        default_value=DEFAULT_AUTO_NOTIFY,
    ),
    FreshRSSSwitchDescription(
        key="include_image",
        name="Include story images",
        icon="mdi:image-outline",
        option_key=CONF_INCLUDE_IMAGE,
        default_value=DEFAULT_INCLUDE_IMAGE,
    ),
    FreshRSSSwitchDescription(
        key="mark_read_on_notify",
        name="Mark read on notify",
        icon="mdi:email-check-outline",
        option_key=CONF_MARK_READ_ON_NOTIFY,
        default_value=DEFAULT_MARK_READ_ON_NOTIFY,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FreshRSS switch entities."""
    coordinator: FreshRSSDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        FreshRSSSwitchEntity(coordinator, entry, description)
        for description in SWITCH_DESCRIPTIONS
    )


class FreshRSSSwitchEntity(
    CoordinatorEntity[FreshRSSDataUpdateCoordinator], SwitchEntity
):
    """Representation of a FreshRSS option toggle switch."""

    entity_description: FreshRSSSwitchDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: FreshRSSDataUpdateCoordinator,
        entry: ConfigEntry,
        description: FreshRSSSwitchDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="FreshRSS",
            manufacturer="FreshRSS",
            model="Google Reader API",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def is_on(self) -> bool:
        """Return true if the option is enabled."""
        return bool(
            self.coordinator.get_option(
                self.entity_description.option_key,
                self.entity_description.default_value,
            )
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable the option."""
        await self.coordinator.async_set_option(
            self.entity_description.option_key, True
        )
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable the option."""
        await self.coordinator.async_set_option(
            self.entity_description.option_key, False
        )
        self.async_write_ha_state()
