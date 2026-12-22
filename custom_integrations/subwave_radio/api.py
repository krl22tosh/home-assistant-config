"""Async HTTP API client for SUB/WAVE Radio."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import aiohttp

from .const import (
    API_ARTWORK_CURRENT,
    API_HEALTH,
    API_LIKE,
    API_NOW_PLAYING,
    API_REQUEST,
    API_SCHEDULE,
    API_SESSION,
    API_STATE,
    API_STATION_AUTH,
    DEFAULT_STREAM_MOUNT,
    MAX_REQUEST_LENGTH,
)


class SubwaveApiError(Exception):
    """Base exception for SUB/WAVE API errors."""


class SubwaveConnectionError(SubwaveApiError):
    """Raised when the SUB/WAVE station cannot be reached."""


class SubwaveAuthError(SubwaveApiError):
    """Raised when private station authentication fails."""


class SubwaveRequestError(SubwaveApiError):
    """Raised when a song request or action is rejected by the station."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(slots=True)
class SubwaveStationData:
    """Aggregated state fetched from a SUB/WAVE station."""

    healthy: bool
    status: str
    now_playing: dict[str, Any]
    dj: dict[str, Any]
    show: dict[str, Any] | str | None
    listeners: int
    context: dict[str, Any]
    stream: dict[str, Any]
    queue: list[dict[str, Any]]
    history: list[dict[str, Any]]
    booth_logs: list[dict[str, Any]]
    private_locked: bool
    raw_now_playing: dict[str, Any]


def normalize_base_url(url: str) -> str:
    """Normalize station origin URL without a trailing slash."""
    cleaned = url.strip().rstrip("/")
    if not cleaned.startswith(("http://", "https://")):
        cleaned = f"http://{cleaned}"
    return cleaned


class SubwaveApiClient:
    """Async client for SUB/WAVE's public listener HTTP API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base_url: str,
        password: str | None = None,
        timeout_seconds: int = 10,
    ) -> None:
        self._session = session
        self._base_url = normalize_base_url(base_url)
        self._password = password or None
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self._auth_token: str | None = None

    @property
    def base_url(self) -> str:
        """Return normalized station base URL."""
        return self._base_url

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {"Accept": "application/json"}
        if self._auth_token:
            headers["Authorization"] = f"Bearer {self._auth_token}"
        return headers

    async def _request_json(
        self,
        method: str,
        path: str,
        json_body: dict[str, Any] | None = None,
        *,
        allow_404: bool = False,
    ) -> tuple[int, Any]:
        url = f"{self._base_url}{path}"
        try:
            async with self._session.request(
                method,
                url,
                json=json_body,
                headers=self._headers(),
                timeout=self._timeout,
            ) as resp:
                if resp.status == 404 and allow_404:
                    return resp.status, None
                if resp.status in (401, 403):
                    raise SubwaveAuthError(
                        f"Authentication required or rejected ({resp.status}) at {path}"
                    )
                text = await resp.text()
                try:
                    data = await resp.json(content_type=None) if text else {}
                except Exception:
                    data = {"raw": text}
                return resp.status, data
        except SubwaveApiError:
            raise
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise SubwaveConnectionError(
                f"Unable to reach SUB/WAVE at {url}: {err}"
            ) from err

    async def async_authenticate(self) -> None:
        """Authenticate against a private SUB/WAVE station if a password is set."""
        if not self._password:
            return
        status, data = await self._request_json(
            "POST",
            API_STATION_AUTH,
            {"password": self._password},
            allow_404=True,
        )
        if status == 404:
            return
        if status >= 400:
            raise SubwaveAuthError("Invalid station password")
        if isinstance(data, dict):
            token = data.get("token") or data.get("auth")
            if isinstance(token, str) and token:
                self._auth_token = token

    async def async_get_health(self) -> dict[str, Any]:
        """Fetch /api/health."""
        status, data = await self._request_json("GET", API_HEALTH)
        if status >= 400 or not isinstance(data, dict):
            raise SubwaveConnectionError(f"Health check failed with HTTP {status}")
        return data

    async def async_get_now_playing(self) -> dict[str, Any]:
        """Fetch /api/now-playing."""
        status, data = await self._request_json("GET", API_NOW_PLAYING)
        if status >= 400 or not isinstance(data, dict):
            raise SubwaveConnectionError(f"Now-playing check failed with HTTP {status}")
        return data

    async def async_get_state(self) -> dict[str, Any]:
        """Fetch /api/state (queue, history, privacy flags)."""
        status, data = await self._request_json("GET", API_STATE, allow_404=True)
        if status == 404 or status >= 400 or not isinstance(data, dict):
            return {}
        return data

    async def async_get_session(self) -> dict[str, Any]:
        """Fetch /api/session (spoken booth links and DJ reasoning)."""
        status, data = await self._request_json("GET", API_SESSION, allow_404=True)
        if status == 404 or status >= 400 or not isinstance(data, dict):
            return {}
        return data

    async def async_get_schedule(self) -> dict[str, Any]:
        """Fetch /api/schedule (7x24 programming grid)."""
        status, data = await self._request_json("GET", API_SCHEDULE, allow_404=True)
        if status == 404 or status >= 400 or not isinstance(data, dict):
            return {}
        return data

    async def async_fetch_all(self) -> SubwaveStationData:
        """Fetch health, now-playing, state, and session concurrently."""
        if self._password and not self._auth_token:
            await self.async_authenticate()

        health_task = self.async_get_health()
        now_playing_task = self.async_get_now_playing()
        state_task = self.async_get_state()
        session_task = self.async_get_session()

        health, now_playing_payload, state_payload, session_payload = (
            await asyncio.gather(
                health_task,
                now_playing_task,
                state_task,
                session_task,
            )
        )

        station_status = str(health.get("status", "unknown"))
        healthy = station_status.lower() in ("on-air", "ok", "healthy", "live")

        track = now_playing_payload.get("nowPlaying")
        if not isinstance(track, dict):
            track = {}

        dj = now_playing_payload.get("dj")
        if not isinstance(dj, dict):
            dj = {}

        context = now_playing_payload.get("context")
        if not isinstance(context, dict):
            context = {}

        stream = now_playing_payload.get("stream")
        if not isinstance(stream, dict):
            stream = {}

        listeners_raw = now_playing_payload.get("listeners", 0)
        try:
            listeners = int(listeners_raw)
        except (TypeError, ValueError):
            listeners = 0

        queue_raw = state_payload.get("queue", [])
        queue = queue_raw if isinstance(queue_raw, list) else []

        history_raw = state_payload.get("history", [])
        history = history_raw if isinstance(history_raw, list) else []

        booth_raw = session_payload.get("links") or session_payload.get("booth") or []
        booth_logs = booth_raw if isinstance(booth_raw, list) else []

        private_locked = bool(
            state_payload.get("privatePlayer") or state_payload.get("listenerAuth")
        )

        return SubwaveStationData(
            healthy=healthy,
            status=station_status,
            now_playing=track,
            dj=dj,
            show=now_playing_payload.get("show"),
            listeners=listeners,
            context=context,
            stream=stream,
            queue=queue,
            history=history,
            booth_logs=booth_logs,
            private_locked=private_locked,
            raw_now_playing=now_playing_payload,
        )

    async def async_request_song(
        self, text: str, name: str | None = None
    ) -> dict[str, Any]:
        """Submit a listener request via POST /api/request."""
        cleaned_text = text.strip()
        if not cleaned_text:
            raise SubwaveRequestError("Request text cannot be empty.", 400)
        if len(cleaned_text) > MAX_REQUEST_LENGTH:
            raise SubwaveRequestError(
                f"Request text exceeds {MAX_REQUEST_LENGTH} characters.", 400
            )

        payload: dict[str, Any] = {"text": cleaned_text}
        if name and name.strip():
            payload["name"] = name.strip()

        status, data = await self._request_json("POST", API_REQUEST, payload)
        if status == 202 or 200 <= status < 300:
            return data if isinstance(data, dict) else {"status": "accepted"}
        if status == 429:
            raise SubwaveRequestError(
                "Rate limit reached: please wait before sending another request.", 429
            )
        if status == 503:
            raise SubwaveRequestError(
                "Station is currently not accepting requests (closed or paused).", 503
            )
        if status == 400:
            raise SubwaveRequestError(
                "Station rejected the request as invalid or too long.", 400
            )
        raise SubwaveRequestError(
            f"Station returned HTTP {status} for song request.", status
        )

    async def async_like_track(self) -> dict[str, Any]:
        """Like the currently airing track via POST /api/like."""
        status, data = await self._request_json("POST", API_LIKE, {})
        if status >= 400:
            raise SubwaveRequestError(
                f"Unable to like track (HTTP {status}).", status
            )
        return data if isinstance(data, dict) else {"status": "liked"}

    def get_stream_url(self, stream_info: dict[str, Any] | None = None) -> str:
        """Build the Icecast audio stream URL."""
        mount = DEFAULT_STREAM_MOUNT
        if stream_info and isinstance(stream_info.get("mount"), str):
            raw_mount = stream_info["mount"].strip()
            if raw_mount:
                mount = raw_mount if raw_mount.startswith("/") else f"/{raw_mount}"
        url = f"{self._base_url}{mount}"
        token = self._auth_token or self._password
        if token and stream_info is not None:
            # Only append ?auth= if private/authenticated
            pass
        if self._auth_token:
            url = f"{url}?{urlencode({'auth': self._auth_token})}"
        return url

    def get_artwork_url(self, now_playing: dict[str, Any] | None = None) -> str | None:
        """Return cover art URL for the currently playing track."""
        if now_playing:
            for key in ("artworkUrl", "artwork_url", "coverArt", "coverUrl"):
                val = now_playing.get(key)
                if isinstance(val, str) and val:
                    if val.startswith(("http://", "https://")):
                        return val
                    path = val if val.startswith("/") else f"/{val}"
                    return f"{self._base_url}{path}"
        return f"{self._base_url}{API_ARTWORK_CURRENT}"
