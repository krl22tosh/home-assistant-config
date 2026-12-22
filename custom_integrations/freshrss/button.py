"""Button platform for FreshRSS."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from dataclasses import dataclass
from typing import Any

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FreshRSSDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class FreshRSSButtonDescription(ButtonEntityDescription):
    """Describes a FreshRSS button entity."""

    press_fn: Callable[[FreshRSSDataUpdateCoordinator], Coroutine[Any, Any, None]]


async def _press_refresh(coordinator: FreshRSSDataUpdateCoordinator) -> None:
    await coordinator.async_request_refresh()


async def _press_send_latest(coordinator: FreshRSSDataUpdateCoordinator) -> None:
    if coordinator.data:
        pool = coordinator.data.stories or coordinator.data.recent_stories
        if pool:
            await coordinator.async_dispatch_story(pool[0])


async def _press_send_digest(coordinator: FreshRSSDataUpdateCoordinator) -> None:
    await coordinator.async_send_digest(limit=10, unread_only=True)


BUTTON_DESCRIPTIONS: tuple[FreshRSSButtonDescription, ...] = (
    FreshRSSButtonDescription(
        key="refresh_feeds",
        name="Refresh feeds",
        icon="mdi:refresh",
        press_fn=_press_refresh,
    ),
    FreshRSSButtonDescription(
        key="send_latest_story",
        name="Send latest story notification",
        icon="mdi:bell-ring-outline",
        press_fn=_press_send_latest,
    ),
    FreshRSSButtonDescription(
        key="send_digest",
        name="Send digest notification",
        icon="mdi:newspaper-variant-multiple-outline",
        press_fn=_press_send_digest,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FreshRSS button entities."""
    coordinator: FreshRSSDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        FreshRSSButtonEntity(coordinator, entry, description)
        for description in BUTTON_DESCRIPTIONS
    )


class FreshRSSButtonEntity(
    CoordinatorEntity[FreshRSSDataUpdateCoordinator], ButtonEntity
):
    """Representation of a FreshRSS control button."""

    entity_description: FreshRSSButtonDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: FreshRSSDataUpdateCoordinator,
        entry: ConfigEntry,
        description: FreshRSSButtonDescription,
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

    async def async_press(self) -> None:
        """Handle the button press."""
        await self.entity_description.press_fn(self.coordinator)
