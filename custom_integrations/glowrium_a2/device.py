"""BLE connection handling for the Glowrium A2."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import CHANNELS, CMD_UUID, KEY_TEMP, NOTIFY_UUID, RECONNECT_DELAY
from .protocol import decode, encode_set

_LOGGER = logging.getLogger(__name__)


class GlowriumDevice:
    """Keeps one persistent BLE connection and mirrors the light's state."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        self.hass = hass
        self.address = address
        self.name = name
        self.connected = False
        self.channels: dict[int, int] = {}  # key -> 0..100
        self.last_on: dict[int, int] = {}  # key -> last non-zero level
        self.temperature: float | None = None  # degrees C
        self._client: BleakClientWithServiceCache | None = None
        self._task: asyncio.Task | None = None
        self._lock = asyncio.Lock()
        self._disconnected = asyncio.Event()
        self._listeners: list[Callable[[], None]] = []

    # --- listeners -------------------------------------------------------
    def register_callback(self, cb: Callable[[], None]) -> Callable[[], None]:
        self._listeners.append(cb)

        def _unsub() -> None:
            if cb in self._listeners:
                self._listeners.remove(cb)

        return _unsub

    def _push(self) -> None:
        for cb in list(self._listeners):
            cb()

    # --- lifecycle -------------------------------------------------------
    def start(self) -> None:
        self._task = self.hass.async_create_background_task(
            self._run(), f"glowrium {self.address}"
        )

    async def async_stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        await self._drop_client()

    async def _drop_client(self) -> None:
        client, self._client = self._client, None
        self.connected = False
        if client:
            try:
                await client.disconnect()
            except Exception:  # noqa: BLE001
                pass

    def _on_disconnect(self, _client) -> None:
        self.hass.loop.call_soon_threadsafe(self._disconnected.set)

    async def _run(self) -> None:
        while True:
            try:
                ble_device = bluetooth.async_ble_device_from_address(
                    self.hass, self.address, connectable=True
                )
                if ble_device is None:
                    raise BleakError("light not in range of any Bluetooth adapter")
                self._disconnected.clear()
                client = await establish_connection(
                    BleakClientWithServiceCache,
                    ble_device,
                    self.name,
                    disconnected_callback=self._on_disconnect,
                )
                self._client = client
                await client.start_notify(NOTIFY_UUID, self._on_notify)
                initial = await client.read_gatt_char(NOTIFY_UUID)
                self._apply(bytes(initial))
                self.connected = True
                self._push()
                _LOGGER.debug("Connected to %s", self.address)
                await self._disconnected.wait()
                _LOGGER.debug("Disconnected from %s", self.address)
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Glowrium connection problem: %s", err)
            finally:
                await self._drop_client()
                self._push()
            await asyncio.sleep(RECONNECT_DELAY)

    # --- state -----------------------------------------------------------
    def _on_notify(self, _char, data: bytearray) -> None:
        self.hass.loop.call_soon_threadsafe(self._apply_and_push, bytes(data))

    def _apply_and_push(self, data: bytes) -> None:
        self._apply(data)
        self._push()

    def _apply(self, data: bytes) -> None:
        try:
            obj = decode(data)
        except ValueError:
            _LOGGER.debug("Could not decode notification: %s", data.hex())
            return
        if not isinstance(obj, dict):
            return
        for key, value in obj.items():
            if key in CHANNELS and isinstance(value, int) and not isinstance(value, bool):
                self.channels[key] = value
                if value > 0:
                    self.last_on[key] = value
            elif key == KEY_TEMP and isinstance(value, int) and not isinstance(value, bool):
                self.temperature = value / 10

    # --- commands --------------------------------------------------------
    async def async_set_channel(self, key: int, percent: int) -> None:
        percent = max(0, min(100, percent))
        client = self._client
        if client is None or not client.is_connected:
            raise HomeAssistantError("Glowrium light is not connected")
        async with self._lock:
            await client.write_gatt_char(CMD_UUID, encode_set(key, percent), response=True)
        self.channels[key] = percent
        if percent > 0:
            self.last_on[key] = percent
        self._push()
