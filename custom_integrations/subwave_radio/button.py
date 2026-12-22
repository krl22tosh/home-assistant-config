"""Button platform for SUB/WAVE Radio."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SubwaveRequestError
from .const import DOMAIN
from .coordinator import SubwaveDataUpdateCoordinator
from .entity import SubwaveEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SUB/WAVE Radio buttons."""
    coordinator: SubwaveDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SubwaveLikeButton(coordinator)])


class SubwaveLikeButton(SubwaveEntity, ButtonEntity):
    """Button to like the currently airing track."""

    _attr_translation_key = "like_track"
    _attr_icon = "mdi:heart"

    def __init__(self, coordinator: SubwaveDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "like_track")

    async def async_press(self) -> None:
        """Send a like for the current track."""
        try:
            await self.coordinator.client.async_like_track()
        except SubwaveRequestError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
