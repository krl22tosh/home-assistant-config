"""Glowrium A2 reef light (Bluetooth)."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant

from .device import GlowriumDevice

PLATFORMS = [Platform.LIGHT, Platform.SENSOR]

type GlowriumConfigEntry = ConfigEntry[GlowriumDevice]


async def async_setup_entry(hass: HomeAssistant, entry: GlowriumConfigEntry) -> bool:
    device = GlowriumDevice(hass, entry.data[CONF_ADDRESS], entry.title)
    entry.runtime_data = device
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    device.start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GlowriumConfigEntry) -> bool:
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_stop()
    return unload_ok
