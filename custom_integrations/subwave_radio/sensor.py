"""Sensor platform for SUB/WAVE Radio."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SubwaveStationData
from .const import DOMAIN
from .coordinator import SubwaveDataUpdateCoordinator
from .entity import SubwaveEntity


def _extract_show_name(data: SubwaveStationData) -> str | None:
    show = data.show
    if isinstance(show, dict):
        return show.get("name") or show.get("title")
    if isinstance(show, str) and show.strip():
        return show.strip()
    return None


def _extract_latest_booth_text(data: SubwaveStationData) -> str | None:
    if not data.booth_logs:
        return None
    latest = data.booth_logs[-1] if isinstance(data.booth_logs[-1], dict) else {}
    text = latest.get("text") or latest.get("script") or latest.get("message")
    if isinstance(text, str) and text.strip():
        return text.strip()[:255]
    return None


@dataclass(frozen=True, kw_only=True)
class SubwaveSensorEntityDescription(SensorEntityDescription):
    """Describe a SUB/WAVE sensor entity."""

    value_fn: Callable[[SubwaveStationData, SubwaveDataUpdateCoordinator], Any]
    attrs_fn: Callable[[SubwaveStationData, SubwaveDataUpdateCoordinator], dict[str, Any]] | None = None


SENSORS: tuple[SubwaveSensorEntityDescription, ...] = (
    SubwaveSensorEntityDescription(
        key="now_playing",
        translation_key="now_playing",
        icon="mdi:music-note",
        value_fn=lambda data, _c: data.now_playing.get("title"),
        attrs_fn=lambda data, coord: {
            "artist": data.now_playing.get("artist"),
            "album": data.now_playing.get("album"),
            "year": data.now_playing.get("year"),
            "genre": data.now_playing.get("genre"),
            "bpm": data.now_playing.get("bpm"),
            "key": data.now_playing.get("key"),
            "moods": data.now_playing.get("moods"),
            "energy": data.now_playing.get("energy"),
            "duration": data.now_playing.get("duration"),
            "elapsed": data.now_playing.get("elapsed"),
            "subsonic_id": data.now_playing.get("subsonicId")
            or data.now_playing.get("subsonic_id"),
            "artwork_url": coord.client.get_artwork_url(data.now_playing),
            "stream_url": coord.client.get_stream_url(data.stream),
        },
    ),
    SubwaveSensorEntityDescription(
        key="current_artist",
        translation_key="current_artist",
        icon="mdi:account-music",
        value_fn=lambda data, _c: data.now_playing.get("artist"),
    ),
    SubwaveSensorEntityDescription(
        key="current_dj",
        translation_key="current_dj",
        icon="mdi:microphone",
        value_fn=lambda data, _c: data.dj.get("name") or data.dj.get("persona"),
        attrs_fn=lambda data, _c: {
            "station": data.dj.get("station"),
            "tagline": data.dj.get("tagline"),
        },
    ),
    SubwaveSensorEntityDescription(
        key="current_show",
        translation_key="current_show",
        icon="mdi:radio",
        value_fn=lambda data, _c: _extract_show_name(data),
        attrs_fn=lambda data, _c: (
            data.show if isinstance(data.show, dict) else {}
        ),
    ),
    SubwaveSensorEntityDescription(
        key="listeners",
        translation_key="listeners",
        icon="mdi:headphones",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, _c: data.listeners,
    ),
    SubwaveSensorEntityDescription(
        key="dominant_mood",
        translation_key="dominant_mood",
        icon="mdi:emoticon-outline",
        value_fn=lambda data, _c: data.context.get("dominantMood"),
        attrs_fn=lambda data, _c: {
            "weather": data.context.get("weather"),
        },
    ),
    SubwaveSensorEntityDescription(
        key="latest_booth_log",
        translation_key="latest_booth_log",
        icon="mdi:message-text-outline",
        value_fn=lambda data, _c: _extract_latest_booth_text(data),
        attrs_fn=lambda data, _c: {
            "full_text": (
                data.booth_logs[-1].get("text")
                or data.booth_logs[-1].get("script")
                or data.booth_logs[-1].get("message")
                if data.booth_logs and isinstance(data.booth_logs[-1], dict)
                else None
            ),
            "recent_count": len(data.booth_logs),
        },
    ),
    SubwaveSensorEntityDescription(
        key="queue_length",
        translation_key="queue_length",
        icon="mdi:playlist-music",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data, _c: len(data.queue),
        attrs_fn=lambda data, _c: {
            "upcoming": [
                {
                    "title": item.get("title"),
                    "artist": item.get("artist"),
                    "requested_by": item.get("requestedBy") or item.get("requester"),
                }
                for item in data.queue[:10]
                if isinstance(item, dict)
            ]
        },
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SUB/WAVE Radio sensors."""
    coordinator: SubwaveDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        SubwaveSensor(coordinator, description) for description in SENSORS
    )


class SubwaveSensor(SubwaveEntity, SensorEntity):
    """Representation of a SUB/WAVE Radio sensor."""

    entity_description: SubwaveSensorEntityDescription

    def __init__(
        self,
        coordinator: SubwaveDataUpdateCoordinator,
        description: SubwaveSensorEntityDescription,
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the state of the sensor."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(
            self.coordinator.data, self.coordinator
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra state attributes."""
        if self.coordinator.data is None or self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(
            self.coordinator.data, self.coordinator
        )
