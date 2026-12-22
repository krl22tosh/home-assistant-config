"""Media player platform for SUB/WAVE Radio station state and stream metadata."""

from __future__ import annotations

from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerState,
    MediaType,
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
    """Set up SUB/WAVE Radio media player."""
    coordinator: SubwaveDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SubwaveStationMediaPlayer(coordinator)])


class SubwaveStationMediaPlayer(SubwaveEntity, MediaPlayerEntity):
    """Represents the live SUB/WAVE broadcast stream and now-playing metadata."""

    _attr_translation_key = "station"
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_media_content_type = MediaType.MUSIC

    def __init__(self, coordinator: SubwaveDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "station")

    @property
    def state(self) -> MediaPlayerState:
        """Return PLAYING when the station is on-air, otherwise OFF."""
        if self.coordinator.data and self.coordinator.data.healthy:
            return MediaPlayerState.PLAYING
        return MediaPlayerState.OFF

    @property
    def media_title(self) -> str | None:
        """Return the current track title."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.now_playing.get("title")

    @property
    def media_artist(self) -> str | None:
        """Return the current track artist."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.now_playing.get("artist")

    @property
    def media_album_name(self) -> str | None:
        """Return the current track album."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.now_playing.get("album")

    @property
    def media_duration(self) -> int | None:
        """Return the duration of current track in seconds."""
        if not self.coordinator.data:
            return None
        duration = self.coordinator.data.now_playing.get("duration")
        return int(duration) if isinstance(duration, (int, float)) else None

    @property
    def media_position(self) -> int | None:
        """Return the elapsed position of current track in seconds."""
        if not self.coordinator.data:
            return None
        elapsed = self.coordinator.data.now_playing.get("elapsed")
        return int(elapsed) if isinstance(elapsed, (int, float)) else None

    @property
    def media_image_url(self) -> str | None:
        """Return cover art URL."""
        if not self.coordinator.data:
            return None
        return self.coordinator.client.get_artwork_url(
            self.coordinator.data.now_playing
        )

    @property
    def media_content_id(self) -> str | None:
        """Return the Icecast stream URL for casting or external players."""
        if not self.coordinator.data:
            return self.coordinator.client.get_stream_url()
        return self.coordinator.client.get_stream_url(self.coordinator.data.stream)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return broadcast stream descriptor and DJ metadata."""
        if not self.coordinator.data:
            return None
        data = self.coordinator.data
        return {
            "stream_url": self.media_content_id,
            "dj": data.dj.get("name") or data.dj.get("persona"),
            "station": data.dj.get("station"),
            "listeners": data.listeners,
            "stream_format": data.stream.get("format"),
            "stream_bitrate": data.stream.get("bitrate"),
        }
