"""Async API client for RomM (ROM Manager)."""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote

import aiohttp

_LOGGER = logging.getLogger(__name__)


class RommApiError(Exception):
    """Base exception for RomM API errors."""


class RommAuthError(RommApiError):
    """Authentication failed."""


class RommConnectionError(RommApiError):
    """Connection to RomM failed."""


class RommApiClient:
    """Async client for communicating with a RomM instance."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base_url: str,
        username: str,
        password: str,
    ) -> None:
        self._session = session
        self.base_url = base_url.rstrip("/")
        self._username = username
        self._password = password
        self._token: str | None = None
        self._fav_collection_id: int | None = None
        self._fav_collection_checked: bool = False

    def _auth_headers(self) -> dict[str, str]:
        if self._token:
            return {"Authorization": f"Bearer {self._token}"}
        return {}

    def _basic_auth(self) -> aiohttp.BasicAuth | None:
        if self._token or not self._username:
            return None
        return aiohttp.BasicAuth(self._username, self._password)

    async def _ensure_token(self) -> bool:
        """Attempt OAuth2 password token exchange via /api/token."""
        if not self._username or not self._password:
            return False
        url = f"{self.base_url}/api/token"
        form_data = {
            "username": self._username,
            "password": self._password,
            "grant_type": "password",
            "scope": (
                "me.read platforms.read roms.read assets.read "
                "firmware.read collections.read"
            ),
        }
        try:
            async with self._session.post(
                url,
                data=form_data,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status == 200:
                    payload = await resp.json(content_type=None)
                    token = payload.get("access_token")
                    if token:
                        self._token = token
                        return True
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            _LOGGER.debug("OAuth2 token request failed: %s", err)
        return False

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        timeout: int = 20,
    ) -> Any:
        url = f"{self.base_url}{path}"
        req_timeout = aiohttp.ClientTimeout(total=timeout)

        for attempt in range(2):
            try:
                async with self._session.request(
                    method,
                    url,
                    params=params,
                    headers=self._auth_headers(),
                    auth=self._basic_auth(),
                    timeout=req_timeout,
                ) as resp:
                    if resp.status in (401, 403):
                        if attempt == 0 and await self._ensure_token():
                            continue
                        raise RommAuthError(f"Authentication failed (HTTP {resp.status})")
                    if resp.status >= 400:
                        text = await resp.text()
                        raise RommApiError(
                            f"HTTP {resp.status} for {path}: {text[:200]}"
                        )
                    try:
                        return await resp.json(content_type=None)
                    except ValueError as err:
                        text = await resp.text()
                        raise RommApiError(
                            f"Non-JSON response from {path} (check RomM URL): {text[:120]}"
                        ) from err
            except (aiohttp.ClientError, TimeoutError) as err:
                raise RommConnectionError(f"Error connecting to RomM: {err}") from err

        raise RommAuthError("Authentication failed")

    async def async_test_connection(self) -> dict[str, Any]:
        """Verify connectivity and authentication against RomM."""
        platforms = await self.async_get_platforms()
        heartbeat: dict[str, Any] = {}
        try:
            heartbeat = await self._request("GET", "/api/heartbeat")
        except RommApiError:
            pass
        version = "unknown"
        if isinstance(heartbeat, dict):
            sys_info = heartbeat.get("SYSTEM")
            if isinstance(sys_info, dict) and sys_info.get("VERSION"):
                version = str(sys_info["VERSION"])
            elif heartbeat.get("version"):
                version = str(heartbeat["version"])
        return {
            "platforms_count": len(platforms),
            "version": version,
        }

    async def async_get_platforms(self) -> list[dict[str, Any]]:
        """Fetch all platforms from RomM."""
        data = await self._request("GET", "/api/platforms")
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and "items" in data:
            return data["items"]
        return []

    async def async_get_collections(self) -> list[dict[str, Any]]:
        """Fetch user collections from RomM."""
        data = await self._request("GET", "/api/collections")
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and "items" in data:
            return data["items"]
        return []

    async def async_get_favourite_collection_id(self) -> int | None:
        """Find the RomM collection ID used for Favorites/Favourites."""
        if self._fav_collection_checked and self._fav_collection_id is not None:
            return self._fav_collection_id

        try:
            collections = await self.async_get_collections()
        except RommApiError as err:
            _LOGGER.debug("Failed to fetch RomM collections: %s", err)
            return None

        self._fav_collection_checked = True
        for col in collections:
            name = str(col.get("name") or "").strip().lower()
            if name in ("favourites", "favorites"):
                col_id = col.get("id")
                if col_id is not None:
                    self._fav_collection_id = int(col_id)
                    return self._fav_collection_id
        return None

    async def async_get_roms(
        self,
        platform_id: int | str | None = None,
        search_term: str | None = None,
        limit: int = 60,
        offset: int = 0,
        favourite: bool | None = None,
    ) -> dict[str, Any]:
        """Fetch ROMs with optional platform filter, search, favourite collection filter, and pagination."""
        params: dict[str, Any] = {
            "limit": limit,
            "offset": offset,
            "order_by": "name",
            "order_dir": "asc",
        }
        if platform_id is not None and str(platform_id) != "":
            params["platform_id"] = int(platform_id)
        if search_term:
            params["search_term"] = search_term

        if favourite is True:
            fav_col_id = await self.async_get_favourite_collection_id()
            if fav_col_id is None:
                return {"items": [], "total": 0}
            params["collection_id"] = fav_col_id

        data = await self._request("GET", "/api/roms", params=params)
        if isinstance(data, list):
            return {"items": data, "total": len(data)}
        if isinstance(data, dict):
            items = data.get("items", [])
            total = data.get("total", len(items))
            return {"items": items, "total": total}
        return {"items": [], "total": 0}

    async def async_get_rom(self, rom_id: int | str) -> dict[str, Any]:
        """Fetch detailed metadata for a single ROM."""
        return await self._request("GET", f"/api/roms/{rom_id}")

    async def async_open_rom_stream(
        self, rom_id: int | str, file_name: str
    ) -> aiohttp.ClientResponse:
        """Open a streaming GET response for a ROM file from RomM."""
        encoded_name = quote(file_name, safe="")
        url = f"{self.base_url}/api/roms/{rom_id}/content/{encoded_name}"

        for attempt in range(2):
            resp = await self._session.get(
                url,
                headers=self._auth_headers(),
                auth=self._basic_auth(),
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=15),
            )
            if resp.status in (401, 403):
                await resp.release()
                if attempt == 0 and await self._ensure_token():
                    continue
                raise RommAuthError(f"Auth failed streaming ROM {rom_id}")
            if resp.status >= 400:
                await resp.release()
                raise RommApiError(f"Failed to stream ROM {rom_id}: HTTP {resp.status}")
            return resp

        raise RommAuthError(f"Auth failed streaming ROM {rom_id}")

    async def async_fetch_cover(self, cover_path: str) -> tuple[bytes, str] | None:
        """Fetch cover image bytes and content-type from RomM or external URL."""
        if not cover_path:
            return None

        if cover_path.startswith(("http://", "https://")):
            url = cover_path
            headers: dict[str, str] = {}
            auth = None
        else:
            path = cover_path if cover_path.startswith("/") else f"/{cover_path}"
            url = f"{self.base_url}{path}"
            headers = self._auth_headers()
            auth = self._basic_auth()

        try:
            async with self._session.get(
                url,
                headers=headers,
                auth=auth,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status == 200:
                    content_type = resp.headers.get("Content-Type", "image/png")
                    return await resp.read(), content_type
                if resp.status in (401, 403) and not cover_path.startswith(
                    ("http://", "https://")
                ):
                    if await self._ensure_token():
                        async with self._session.get(
                            url,
                            headers=self._auth_headers(),
                            timeout=aiohttp.ClientTimeout(total=15),
                        ) as retry_resp:
                            if retry_resp.status == 200:
                                return (
                                    await retry_resp.read(),
                                    retry_resp.headers.get(
                                        "Content-Type", "image/png"
                                    ),
                                )
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.debug("Failed to fetch cover %s: %s", cover_path, err)
        return None
