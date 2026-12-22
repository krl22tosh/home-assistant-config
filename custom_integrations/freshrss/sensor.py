"""Sensor platform for FreshRSS."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FreshRSSDataUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FreshRSS sensors from a config entry."""
    coordinator: FreshRSSDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            FreshRSSUnreadCountSensor(coordinator, entry),
            FreshRSSLatestStorySensor(coordinator, entry),
        ]
    )


class _FreshRSSBaseSensor(
    CoordinatorEntity[FreshRSSDataUpdateCoordinator], SensorEntity
):
    """Base class for FreshRSS sensors."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: FreshRSSDataUpdateCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="FreshRSS",
            manufacturer="FreshRSS",
            model="Google Reader API",
            entry_type=DeviceEntryType.SERVICE,
        )


class FreshRSSUnreadCountSensor(_FreshRSSBaseSensor):
    """Sensor reporting total unread stories in FreshRSS."""

    _attr_name = "Unread stories"
    _attr_icon = "mdi:rss"
    _attr_native_unit_of_measurement = "stories"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self,
        coordinator: FreshRSSDataUpdateCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_unread_count"

    @property
    def native_value(self) -> int | None:
        """Return total unread count."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.unread_count


class FreshRSSLatestStorySensor(_FreshRSSBaseSensor):
    """Sensor exposing the latest story and up to 50 recent stories."""

    _attr_name = "Latest story"
    _attr_icon = "mdi:newspaper-variant-outline"

    def __init__(
        self,
        coordinator: FreshRSSDataUpdateCoordinator,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_latest_story"

    def _active_stories(self):
        if not self.coordinator.data:
            return []
        return self.coordinator.data.stories or self.coordinator.data.recent_stories

    @property
    def native_value(self) -> str | None:
        """Return the title of the newest story."""
        stories = self._active_stories()
        if not stories:
            return "No stories"
        return stories[0].title[:255]

    @property
    def entity_picture(self) -> str | None:
        """Expose the latest story image as the entity picture."""
        stories = self._active_stories()
        if not stories:
            return None
        return stories[0].image_url

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return summary, URL, image, feed title, and recent stories (default 50)."""
        if not self.coordinator.data:
            return {}
        stories = self._active_stories()
        if not stories:
            return {}
        latest = stories[0]
        recent = self.coordinator.data.recent_stories or stories
        return {
            "summary": latest.summary,
            "url": latest.url,
            "image_url": latest.image_url,
            "feed_title": latest.feed_title,
            "published": latest.published.isoformat() if latest.published else None,
            "recent_stories": [s.as_dict() for s in recent],
        }
