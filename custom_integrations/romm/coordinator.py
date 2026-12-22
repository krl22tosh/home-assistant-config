"""DataUpdateCoordinator for RomM."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import RommApiClient, RommApiError
from .const import DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class RommDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to poll RomM library summary."""

    def __init__(self, hass: HomeAssistant, client: RommApiClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch platforms and compute library totals."""
        try:
            platforms = await self.client.async_get_platforms()
        except RommApiError as err:
            raise UpdateFailed(f"Error communicating with RomM: {err}") from err

        total_roms = sum(int(p.get("rom_count", 0) or 0) for p in platforms)
        return {
            "platforms": platforms,
            "platform_count": len(platforms),
            "total_roms": total_roms,
        }
