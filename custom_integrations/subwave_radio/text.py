"""Text platform for SUB/WAVE Radio song requests."""

from __future__ import annotations

from homeassistant.components.text import TextEntity, TextMode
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
    """Set up SUB/WAVE Radio text entities."""
    coordinator: SubwaveDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SubwaveSongRequestText(coordinator)])


class SubwaveSongRequestText(SubwaveEntity, TextEntity):
    """Text entity that submits a song/vibe request to the SUB/WAVE AI DJ."""

    _attr_translation_key = "song_request"
    _attr_icon = "mdi:music-note-plus"
    _attr_native_min = 0
    _attr_native_max = 255
    _attr_mode = TextMode.TEXT
    _attr_native_value = ""

    def __init__(self, coordinator: SubwaveDataUpdateCoordinator) -> None:
        super().__init__(coordinator, "song_request")

    async def async_set_value(self, value: str) -> None:
        """Submit the entered text as a song request, then clear on success."""
        cleaned = value.strip()
        if not cleaned:
            self._attr_native_value = ""
            self.async_write_ha_state()
            return

        requester: str | None = None
        if self._context and self._context.user_id:
            user = await self.hass.auth.async_get_user(self._context.user_id)
            if user and user.name:
                requester = user.name.split()[0]

        try:
            await self.coordinator.client.async_request_song(
                text=cleaned, name=requester
            )
        except SubwaveRequestError as err:
            self._attr_native_value = cleaned
            self.async_write_ha_state()
            raise HomeAssistantError(str(err)) from err

        # Clear input box after accepted (202)
        self._attr_native_value = ""
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
