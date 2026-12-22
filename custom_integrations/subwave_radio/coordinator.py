"""DataUpdateCoordinator for SUB/WAVE Radio."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    SubwaveApiClient,
    SubwaveAuthError,
    SubwaveConnectionError,
    SubwaveStationData,
)
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class SubwaveDataUpdateCoordinator(DataUpdateCoordinator[SubwaveStationData]):
    """Coordinator that polls SUB/WAVE station state."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        client: SubwaveApiClient,
        entry: ConfigEntry,
    ) -> None:
        scan_interval = entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client
        self.config_entry = entry

    async def _async_update_data(self) -> SubwaveStationData:
        """Fetch latest data from the SUB/WAVE station."""
        try:
            return await self.client.async_fetch_all()
        except SubwaveAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except SubwaveConnectionError as err:
            raise UpdateFailed(str(err)) from err
