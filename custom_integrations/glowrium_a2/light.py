"""One dimmable light entity per color channel."""
from __future__ import annotations

from typing import Any

from homeassistant.components.light import ATTR_BRIGHTNESS, ColorMode, LightEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import GlowriumConfigEntry
from .const import CHANNELS
from .device import GlowriumDevice
from .entity import GlowriumEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: GlowriumConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    device = entry.runtime_data
    async_add_entities(GlowriumChannelLight(device, key, name) for key, name in CHANNELS.items())


class GlowriumChannelLight(GlowriumEntity, LightEntity):
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(self, device: GlowriumDevice, key: int, name: str) -> None:
        super().__init__(device)
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{device.address}_{key}"

    @property
    def _percent(self) -> int | None:
        return self._device.channels.get(self._key)

    @property
    def is_on(self) -> bool | None:
        pct = self._percent
        return None if pct is None else pct > 0

    @property
    def brightness(self) -> int | None:
        pct = self._percent
        return None if pct is None else round(pct * 255 / 100)

    async def async_turn_on(self, **kwargs: Any) -> None:
        if ATTR_BRIGHTNESS in kwargs:
            pct = max(1, round(kwargs[ATTR_BRIGHTNESS] * 100 / 255))
        else:
            pct = self._device.last_on.get(self._key, 100)
        await self._device.async_set_channel(self._key, pct)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._device.async_set_channel(self._key, 0)
