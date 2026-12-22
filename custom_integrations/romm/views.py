"""HTTP proxy and EmulatorJS player views for RomM."""

from __future__ import annotations

import asyncio
import html
import json
import logging
from typing import Any
from urllib.parse import quote

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant

from .api import RommApiClient, RommApiError
from .const import (
    DEFAULT_EJS_CDN,
    DOMAIN,
    PLATFORM_TO_EJS_CORE,
    SIGNED_URL_TTL,
)

_LOGGER = logging.getLogger(__name__)


def _get_active_client_and_cdn(hass: HomeAssistant) -> tuple[RommApiClient, str] | None:
    """Return the first configured RomM client and EmulatorJS CDN URL."""
    entries = hass.data.get(DOMAIN, {})
    for val in entries.values():
        if isinstance(val, dict) and "client" in val:
            return val["client"], val.get("ejs_cdn", DEFAULT_EJS_CDN)
    return None


def _resolve_ejs_core(platform_slug: str | None) -> str | None:
    """Map a RomM platform slug to an EmulatorJS core name."""
    if not platform_slug:
        return None
    slug = platform_slug.lower().strip()
    return PLATFORM_TO_EJS_CORE.get(slug)


def _extract_file_name(rom: dict[str, Any]) -> str:
    """Extract the downloadable file name from a RomM ROM object."""
    if rom.get("fs_name"):
        return str(rom["fs_name"])
    files = rom.get("files") or []
    if files and isinstance(files, list):
        first = files[0]
        if isinstance(first, dict) and first.get("file_name"):
            return str(first["file_name"])
    return f"{rom.get('id', 'rom')}.bin"


def _extract_cover_path(rom: dict[str, Any]) -> str | None:
    """Extract the best available cover image path/URL from a RomM ROM object."""
    return (
        rom.get("path_cover_small")
        or rom.get("path_cover_large")
        or rom.get("url_cover")
    )


def _is_rom_favourite(rom: dict[str, Any], force_fav: bool = False) -> bool:
    """Determine if a ROM is favorited by the user."""
    if force_fav:
        return True
    rom_user = rom.get("rom_user") or {}
    return bool(
        rom_user.get("is_favourite")
        or rom_user.get("is_favorite")
        or rom.get("is_favourite")
        or rom.get("is_favorite")
        or rom.get("favourite")
    )


def _serialize_rom(
    hass: HomeAssistant,
    rom: dict[str, Any],
    covers_cache: dict[str, str],
    force_fav: bool = False,
) -> dict[str, Any] | None:
    """Serialize a RomM ROM dict for the frontend."""
    rom_id = rom.get("id")
    if rom_id is None:
        return None

    cover_path = _extract_cover_path(rom)
    cover_url = None
    if cover_path:
        covers_cache[str(rom_id)] = cover_path
        cover_url = async_sign_path(
            hass, f"/api/romm/cover/{rom_id}", SIGNED_URL_TTL
        )

    platform_obj = rom.get("platform") or {}
    p_slug = (
        rom.get("platform_slug")
        or rom.get("platform_fs_slug")
        or platform_obj.get("slug")
        or platform_obj.get("fs_slug")
        or ""
    )
    core = _resolve_ejs_core(p_slug)

    return {
        "id": rom_id,
        "name": rom.get("name")
        or rom.get("fs_name_no_ext")
        or rom.get("fs_name")
        or f"ROM {rom_id}",
        "file_name": _extract_file_name(rom),
        "platform_id": rom.get("platform_id") or platform_obj.get("id"),
        "platform_slug": p_slug,
        "platform_name": rom.get("platform_display_name")
        or rom.get("platform_name")
        or platform_obj.get("name")
        or p_slug,
        "ejs_core": core,
        "playable": core is not None,
        "is_favourite": _is_rom_favourite(rom, force_fav=force_fav),
        "cover_url": cover_url,
        "summary": rom.get("summary"),
        "size_bytes": rom.get("fs_size_bytes", 0),
    }


class RommPlatformsView(HomeAssistantView):
    """Return platforms from RomM."""

    url = "/api/romm/platforms"
    name = "api:romm:platforms"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        active = _get_active_client_and_cdn(hass)
        if not active:
            return web.json_response({"error": "RomM not configured"}, status=503)

        client, _ = active
        try:
            platforms = await client.async_get_platforms()
        except RommApiError as err:
            return web.json_response({"error": str(err)}, status=502)

        result = []
        for plat in platforms:
            slug = plat.get("slug") or plat.get("fs_slug") or ""
            core = _resolve_ejs_core(slug) or _resolve_ejs_core(plat.get("fs_slug"))
            result.append(
                {
                    "id": plat.get("id"),
                    "name": plat.get("name") or plat.get("display_name") or slug,
                    "slug": slug,
                    "rom_count": plat.get("rom_count", 0),
                    "ejs_core": core,
                    "playable": core is not None,
                }
            )
        return web.json_response({"platforms": result})


class RommRomsView(HomeAssistantView):
    """Return ROMs from RomM with favorites pinned first and signed cover URLs."""

    url = "/api/romm/roms"
    name = "api:romm:roms"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        active = _get_active_client_and_cdn(hass)
        if not active:
            return web.json_response({"error": "RomM not configured"}, status=503)

        client, _ = active
        platform_id = request.query.get("platform_id")
        search = request.query.get("search")
        favourite_only = request.query.get("favourite_only", "").lower() == "true"
        try:
            limit = min(int(request.query.get("limit", "48")), 200)
            offset = max(int(request.query.get("offset", "0")), 0)
        except ValueError:
            limit, offset = 48, 0

        covers_cache: dict[str, str] = hass.data.setdefault(DOMAIN, {}).setdefault(
            "_covers", {}
        )

        try:
            if favourite_only:
                fav_data = await client.async_get_roms(
                    platform_id=platform_id,
                    search_term=search,
                    limit=limit,
                    offset=offset,
                    favourite=True,
                )
                items = [
                    item
                    for rom in fav_data.get("items", [])
                    if (
                        item := _serialize_rom(
                            hass, rom, covers_cache, force_fav=True
                        )
                    )
                    is not None
                ]
                return web.json_response(
                    {"items": items, "total": fav_data.get("total", len(items))}
                )

            if offset == 0:
                # Fetch favorites in parallel so they are always pinned first,
                # even when the user's full ROM library is huge.
                fav_task = client.async_get_roms(
                    platform_id=platform_id,
                    search_term=search,
                    limit=200,
                    offset=0,
                    favourite=True,
                )
                reg_task = client.async_get_roms(
                    platform_id=platform_id,
                    search_term=search,
                    limit=limit,
                    offset=0,
                )
                fav_res, reg_res = await asyncio.gather(
                    fav_task, reg_task, return_exceptions=True
                )

                if isinstance(reg_res, Exception):
                    raise reg_res

                seen_ids: set[Any] = set()
                items: list[dict[str, Any]] = []

                if not isinstance(fav_res, Exception):
                    for rom in fav_res.get("items", []):
                        serialized = _serialize_rom(
                            hass, rom, covers_cache, force_fav=True
                        )
                        if serialized and serialized["id"] not in seen_ids:
                            seen_ids.add(serialized["id"])
                            items.append(serialized)

                for rom in reg_res.get("items", []):
                    serialized = _serialize_rom(hass, rom, covers_cache)
                    if serialized and serialized["id"] not in seen_ids:
                        seen_ids.add(serialized["id"])
                        items.append(serialized)

                return web.json_response(
                    {
                        "items": items,
                        "total": reg_res.get("total", len(items)),
                        "raw_offset": len(reg_res.get("items", [])),
                    }
                )

            # Subsequent pages (offset > 0): fetch regular page and exclude any
            # favorites already shown at the top on page 1.
            reg_data = await client.async_get_roms(
                platform_id=platform_id,
                search_term=search,
                limit=limit,
                offset=offset,
            )
            items = []
            for rom in reg_data.get("items", []):
                serialized = _serialize_rom(hass, rom, covers_cache)
                if serialized and not serialized["is_favourite"]:
                    items.append(serialized)

            return web.json_response(
                {
                    "items": items,
                    "total": reg_data.get("total", len(items)),
                    "raw_offset": offset + len(reg_data.get("items", [])),
                }
            )
        except RommApiError as err:
            return web.json_response({"error": str(err)}, status=502)


class RommLaunchView(HomeAssistantView):
    """Return a signed EmulatorJS player URL for a ROM."""

    url = "/api/romm/launch/{rom_id}"
    name = "api:romm:launch"
    requires_auth = True

    async def get(self, request: web.Request, rom_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        active = _get_active_client_and_cdn(hass)
        if not active:
            return web.json_response({"error": "RomM not configured"}, status=503)

        client, _ = active
        try:
            rom = await client.async_get_rom(rom_id)
        except RommApiError as err:
            return web.json_response({"error": str(err)}, status=502)

        platform_obj = rom.get("platform") or {}
        p_slug = (
            rom.get("platform_slug")
            or rom.get("platform_fs_slug")
            or platform_obj.get("slug")
            or platform_obj.get("fs_slug")
            or ""
        )
        core = request.query.get("core") or _resolve_ejs_core(p_slug)
        if not core:
            return web.json_response(
                {"error": f"No EmulatorJS core mapped for platform '{p_slug}'"},
                status=400,
            )

        file_name = _extract_file_name(rom)
        rom_name = rom.get("name") or rom.get("fs_name_no_ext") or file_name

        launch_cache: dict[str, dict[str, str]] = hass.data.setdefault(
            DOMAIN, {}
        ).setdefault("_launch", {})
        launch_cache[str(rom_id)] = {
            "core": core,
            "file_name": file_name,
            "name": rom_name,
        }

        signed_player = async_sign_path(
            hass, f"/api/romm/player/{rom_id}", SIGNED_URL_TTL
        )
        return web.json_response(
            {
                "player_url": signed_player,
                "core": core,
                "name": rom_name,
                "file_name": file_name,
            }
        )


class RommPlayerView(HomeAssistantView):
    """Serve a touch-optimized EmulatorJS HTML player for a ROM."""

    url = "/api/romm/player/{rom_id}"
    name = "api:romm:player"
    requires_auth = True

    async def get(self, request: web.Request, rom_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        active = _get_active_client_and_cdn(hass)
        if not active:
            return web.Response(text="RomM not configured", status=503)

        client, ejs_cdn = active
        launch_cache: dict[str, dict[str, str]] = hass.data.get(DOMAIN, {}).get(
            "_launch", {}
        )
        meta = launch_cache.get(str(rom_id))

        if not meta:
            try:
                rom = await client.async_get_rom(rom_id)
            except RommApiError as err:
                return web.Response(text=f"Error loading ROM: {err}", status=502)

            platform_obj = rom.get("platform") or {}
            p_slug = (
                rom.get("platform_slug")
                or rom.get("platform_fs_slug")
                or platform_obj.get("slug")
                or platform_obj.get("fs_slug")
                or ""
            )
            core = _resolve_ejs_core(p_slug) or "nes"
            file_name = _extract_file_name(rom)
            rom_name = rom.get("name") or rom.get("fs_name_no_ext") or file_name
        else:
            core = meta["core"]
            file_name = meta["file_name"]
            rom_name = meta["name"]

        encoded_file = quote(file_name, safe="")
        signed_rom_url = async_sign_path(
            hass,
            f"/api/romm/rom/{rom_id}/content/{encoded_file}",
            SIGNED_URL_TTL,
        )

        cdn_base = ejs_cdn.rstrip("/") + "/"
        safe_title = html.escape(rom_name)
        ejs_config = {
            "EJS_player": "#game",
            "EJS_core": core,
            "EJS_gameName": rom_name,
            "EJS_gameUrl": signed_rom_url,
            "EJS_pathtodata": cdn_base,
            "EJS_startOnLoaded": True,
            "EJS_color": "#009ac7",
            "EJS_defaultOptions": {
                "virtual-gamepad": "enabled",
            },
        }

        page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
  <title>{safe_title}</title>
  <style>
    * {{
      box-sizing: border-box;
      -webkit-tap-highlight-color: transparent;
    }}
    html, body {{
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: #0b0e14;
      color: #f1f5f9;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      touch-action: none;
      overscroll-behavior: none;
      user-select: none;
      -webkit-user-select: none;
    }}
    #game {{
      width: 100%;
      height: 100%;
      max-width: 100vw;
      max-height: 100vh;
      touch-action: none;
    }}
  </style>
</head>
<body>
  <div id="game"></div>
  <script>
    const cfg = {json.dumps(ejs_config)};
    for (const [k, v] of Object.entries(cfg)) {{
      window[k] = v;
    }}
    document.addEventListener("gesturestart", (e) => e.preventDefault(), {{ passive: false }});
    document.addEventListener("touchmove", (e) => {{
      if (e.scale !== 1) e.preventDefault();
    }}, {{ passive: false }});
  </script>
  <script src="{html.escape(cdn_base)}loader.js"></script>
</body>
</html>
"""
        return web.Response(text=page_html, content_type="text/html")


class RommRomStreamView(HomeAssistantView):
    """Stream ROM binary bytes from RomM to the browser."""

    url = "/api/romm/rom/{rom_id}/content/{file_name}"
    name = "api:romm:rom_stream"
    requires_auth = True

    async def get(
        self, request: web.Request, rom_id: str, file_name: str
    ) -> web.StreamResponse:
        hass: HomeAssistant = request.app["hass"]
        active = _get_active_client_and_cdn(hass)
        if not active:
            return web.Response(text="RomM not configured", status=503)

        client, _ = active
        try:
            upstream = await client.async_open_rom_stream(rom_id, file_name)
        except RommApiError as err:
            return web.Response(text=str(err), status=502)

        headers = {
            "Content-Type": upstream.headers.get(
                "Content-Type", "application/octet-stream"
            ),
            "Cache-Control": "private, max-age=3600",
        }
        if "Content-Length" in upstream.headers:
            headers["Content-Length"] = upstream.headers["Content-Length"]

        response = web.StreamResponse(status=200, headers=headers)
        await response.prepare(request)

        try:
            async for chunk in upstream.content.iter_chunked(65536):
                await response.write(chunk)
            await response.write_eof()
        finally:
            await upstream.release()

        return response


class RommCoverView(HomeAssistantView):
    """Proxy ROM cover art from RomM."""

    url = "/api/romm/cover/{rom_id}"
    name = "api:romm:cover"
    requires_auth = True

    async def get(self, request: web.Request, rom_id: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        active = _get_active_client_and_cdn(hass)
        if not active:
            return web.Response(status=503)

        client, _ = active
        covers_cache: dict[str, str] = hass.data.get(DOMAIN, {}).get("_covers", {})
        cover_path = covers_cache.get(str(rom_id))

        if not cover_path:
            try:
                rom = await client.async_get_rom(rom_id)
                cover_path = _extract_cover_path(rom)
                if cover_path:
                    covers_cache[str(rom_id)] = cover_path
            except RommApiError:
                return web.Response(status=404)

        if not cover_path:
            return web.Response(status=404)

        result = await client.async_fetch_cover(cover_path)
        if not result:
            return web.Response(status=404)

        body, content_type = result
        return web.Response(
            body=body,
            content_type=content_type,
            headers={"Cache-Control": "public, max-age=86400"},
        )


def async_register_views(hass: HomeAssistant) -> None:
    """Register RomM HTTP views once."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    if domain_data.get("_views_registered"):
        return

    hass.http.register_view(RommPlatformsView())
    hass.http.register_view(RommRomsView())
    hass.http.register_view(RommLaunchView())
    hass.http.register_view(RommPlayerView())
    hass.http.register_view(RommRomStreamView())
    hass.http.register_view(RommCoverView())
    domain_data["_views_registered"] = True
