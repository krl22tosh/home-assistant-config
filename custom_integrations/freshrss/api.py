"""FreshRSS Google Reader API client."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import html
from html.parser import HTMLParser
import re
from typing import Any
from urllib.parse import quote, urljoin

import aiohttp


class FreshRSSError(Exception):
    """Base exception for FreshRSS client errors."""


class FreshRSSAuthError(FreshRSSError):
    """Raised when authentication fails."""


class FreshRSSConnectionError(FreshRSSError):
    """Raised when connection to FreshRSS fails."""


@dataclass(slots=True)
class FreshRSSStory:
    """Normalized representation of a FreshRSS story."""

    item_id: str
    title: str
    summary: str
    url: str
    image_url: str | None
    feed_title: str
    published: datetime | None

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary representation."""
        return {
            "item_id": self.item_id,
            "title": self.title,
            "summary": self.summary,
            "url": self.url,
            "image_url": self.image_url,
            "feed_title": self.feed_title,
            "published": self.published.isoformat() if self.published else None,
        }


class _HTMLContentParser(HTMLParser):
    """Extract clean plain text and first usable image URL from HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text_parts: list[str] = []
        self.image_urls: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_lower = tag.lower()
        if tag_lower in ("script", "style", "noscript"):
            self._skip_depth += 1
            return

        if tag_lower in ("p", "br", "div", "li", "h1", "h2", "h3", "h4", "blockquote"):
            self.text_parts.append(" ")

        if tag_lower == "img":
            attr_map = {k.lower(): (v or "").strip() for k, v in attrs}
            src = (
                attr_map.get("src")
                or attr_map.get("data-src")
                or attr_map.get("data-lazy-src")
                or ""
            )
            if not src or src.startswith("data:"):
                return
            width = attr_map.get("width", "")
            height = attr_map.get("height", "")
            if width in ("0", "1") and height in ("0", "1"):
                return
            self.image_urls.append(src)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in ("script", "style", "noscript") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self.text_parts.append(data)


def normalize_greader_base_url(raw_url: str) -> str:
    """Normalize a FreshRSS URL to its Google Reader API base endpoint."""
    url = raw_url.strip().rstrip("/")
    if not url:
        return url
    if url.endswith("/api/greader.php"):
        return url
    if url.endswith("/p/api/greader.php"):
        return url
    return f"{url}/api/greader.php"


def _truncate_summary(text: str, max_length: int) -> str:
    """Collapse whitespace and truncate at a word boundary."""
    cleaned = re.sub(r"\s+", " ", html.unescape(text)).strip()
    if max_length <= 0 or len(cleaned) <= max_length:
        return cleaned
    cutoff = cleaned[: max_length - 1].rsplit(" ", 1)[0].strip()
    if not cutoff:
        cutoff = cleaned[: max_length - 1].strip()
    return f"{cutoff}…"


def _is_image_url(url: str) -> bool:
    """Return True if URL looks like an image path."""
    lower = url.lower().split("?", 1)[0]
    return lower.endswith((".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"))


def parse_story_item(
    item: dict[str, Any],
    summary_length: int = 280,
) -> FreshRSSStory:
    """Parse a Google Reader API stream item into a FreshRSSStory."""
    item_id = str(item.get("id") or "")
    title = html.unescape(str(item.get("title") or "Untitled Story")).strip()

    origin = item.get("origin") or {}
    feed_title = html.unescape(str(origin.get("title") or "FreshRSS")).strip()

    article_url = ""
    for link_key in ("canonical", "alternate"):
        links = item.get(link_key)
        if isinstance(links, list) and links:
            href = links[0].get("href")
            if href:
                article_url = str(href).strip()
                break

    raw_html = ""
    summary_obj = item.get("summary")
    content_obj = item.get("content")
    if isinstance(summary_obj, dict) and summary_obj.get("content"):
        raw_html = str(summary_obj["content"])
    elif isinstance(content_obj, dict) and content_obj.get("content"):
        raw_html = str(content_obj["content"])

    parser = _HTMLContentParser()
    if raw_html:
        parser.feed(raw_html)
        parser.close()

    summary_text = _truncate_summary("".join(parser.text_parts), summary_length)
    if not summary_text:
        summary_text = title

    image_url: str | None = None

    enclosures = item.get("enclosure")
    if isinstance(enclosures, list):
        for enc in enclosures:
            if not isinstance(enc, dict):
                continue
            href = str(enc.get("href") or "").strip()
            mime = str(enc.get("type") or "").lower()
            if href and (mime.startswith("image/") or _is_image_url(href)):
                image_url = href
                break

    if not image_url:
        thumb = item.get("thumbnail")
        if isinstance(thumb, dict) and thumb.get("url"):
            image_url = str(thumb["url"]).strip()
        elif isinstance(thumb, list) and thumb and isinstance(thumb[0], dict):
            if thumb[0].get("url"):
                image_url = str(thumb[0]["url"]).strip()

    if not image_url and parser.image_urls:
        candidate = parser.image_urls[0]
        if article_url and not candidate.startswith(("http://", "https://")):
            candidate = urljoin(article_url, candidate)
        if candidate.startswith(("http://", "https://")):
            image_url = candidate

    published_dt: datetime | None = None
    published_ts = item.get("published")
    if isinstance(published_ts, (int, float)):
        try:
            published_dt = datetime.fromtimestamp(float(published_ts), tz=timezone.utc)
        except (ValueError, OSError):
            published_dt = None

    return FreshRSSStory(
        item_id=item_id,
        title=title,
        summary=summary_text,
        url=article_url,
        image_url=image_url,
        feed_title=feed_title,
        published=published_dt,
    )


class FreshRSSClient:
    """Async client for FreshRSS's Google Reader compatible API."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base_url: str,
        username: str,
        api_password: str,
        verify_ssl: bool = True,
    ) -> None:
        self._session = session
        self._api_base = normalize_greader_base_url(base_url)
        self._username = username
        self._api_password = api_password
        self._verify_ssl = verify_ssl
        self._auth_token: str | None = None

    @property
    def api_base(self) -> str:
        """Return normalized Google Reader API base URL."""
        return self._api_base

    def _ssl_param(self) -> bool | None:
        return None if self._verify_ssl else False

    async def async_authenticate(self) -> str:
        """Authenticate against ClientLogin and cache the Auth token."""
        url = f"{self._api_base}/accounts/ClientLogin"
        payload = {
            "Email": self._username,
            "Passwd": self._api_password,
        }
        try:
            async with self._session.post(
                url,
                data=payload,
                ssl=self._ssl_param(),
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                body = await resp.text()
                if resp.status in (401, 403):
                    raise FreshRSSAuthError("Invalid FreshRSS username or API password")
                if resp.status >= 400:
                    raise FreshRSSConnectionError(
                        f"FreshRSS returned HTTP {resp.status} during login"
                    )
        except aiohttp.ClientError as err:
            raise FreshRSSConnectionError(f"Failed to connect to FreshRSS: {err}") from err
        except TimeoutError as err:
            raise FreshRSSConnectionError("Timed out connecting to FreshRSS") from err

        for line in body.splitlines():
            if line.startswith("Auth="):
                token = line.split("=", 1)[1].strip()
                if token:
                    self._auth_token = token
                    return token

        raise FreshRSSAuthError("FreshRSS login response did not include an Auth token")

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        retry_auth: bool = True,
    ) -> str:
        """Perform an authenticated request against the FreshRSS API."""
        if not self._auth_token:
            await self.async_authenticate()

        url = f"{self._api_base}{path}"
        headers = {"Authorization": f"GoogleLogin auth={self._auth_token}"}

        try:
            async with self._session.request(
                method,
                url,
                headers=headers,
                params=params,
                data=data,
                ssl=self._ssl_param(),
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                if resp.status == 401 and retry_auth:
                    self._auth_token = None
                    await self.async_authenticate()
                    return await self._request(
                        method,
                        path,
                        params=params,
                        data=data,
                        retry_auth=False,
                    )
                if resp.status in (401, 403):
                    raise FreshRSSAuthError("FreshRSS authentication rejected")
                if resp.status >= 400:
                    raise FreshRSSConnectionError(
                        f"FreshRSS API error HTTP {resp.status} for {path}"
                    )
                return await resp.text()
        except aiohttp.ClientError as err:
            raise FreshRSSConnectionError(f"FreshRSS request failed: {err}") from err
        except TimeoutError as err:
            raise FreshRSSConnectionError("Timed out waiting for FreshRSS") from err

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Perform an authenticated JSON request."""
        import json

        text = await self._request(method, path, params=params)
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as err:
            raise FreshRSSConnectionError(
                f"Invalid JSON from FreshRSS ({path}): {err}"
            ) from err
        if not isinstance(parsed, dict):
            raise FreshRSSConnectionError(f"Unexpected JSON payload from {path}")
        return parsed

    async def async_get_unread_count(self) -> int:
        """Fetch total unread item count across all feeds."""
        data = await self._request_json(
            "GET",
            "/reader/api/0/unread-count",
            params={"output": "json"},
        )
        if isinstance(data.get("max"), int):
            return data["max"]
        unread_counts = data.get("unreadcounts") or []
        return sum(
            int(entry.get("count", 0))
            for entry in unread_counts
            if isinstance(entry, dict) and str(entry.get("id", "")).startswith("feed/")
        )

    async def async_get_stories(
        self,
        stream_id: str = "user/-/state/com.google/reading-list",
        count: int = 50,
        summary_length: int = 280,
        unread_only: bool = True,
    ) -> list[FreshRSSStory]:
        """Fetch stories from the configured stream (unread-only or all recent)."""
        encoded_stream = quote(stream_id, safe="/-:")
        params: dict[str, Any] = {
            "n": str(count),
            "output": "json",
        }
        if unread_only:
            params["xt"] = "user/-/state/com.google/read"

        data = await self._request_json(
            "GET",
            f"/reader/api/0/stream/contents/{encoded_stream}",
            params=params,
        )
        raw_items = data.get("items") or []
        stories: list[FreshRSSStory] = []
        for raw_item in raw_items:
            if isinstance(raw_item, dict):
                story = parse_story_item(raw_item, summary_length=summary_length)
                if story.item_id:
                    stories.append(story)
        return stories

    async def async_get_unread_stories(
        self,
        stream_id: str = "user/-/state/com.google/reading-list",
        count: int = 50,
        summary_length: int = 280,
    ) -> list[FreshRSSStory]:
        """Fetch unread stories from the configured stream."""
        return await self.async_get_stories(
            stream_id=stream_id,
            count=count,
            summary_length=summary_length,
            unread_only=True,
        )

    async def async_edit_tag(self, item_ids: list[str], tag: str) -> None:
        """Apply a Google Reader state tag to one or more item IDs."""
        if not item_ids:
            return
        edit_token = (await self._request("GET", "/reader/api/0/token")).strip()
        for item_id in item_ids:
            await self._request(
                "POST",
                "/reader/api/0/edit-tag",
                data={
                    "a": tag,
                    "i": item_id,
                    "T": edit_token,
                },
            )

    async def async_mark_as_read(self, item_ids: list[str]) -> None:
        """Mark the given item IDs as read in FreshRSS."""
        await self.async_edit_tag(item_ids, "user/-/state/com.google/read")

    async def async_star_items(self, item_ids: list[str]) -> None:
        """Star/favorite the given item IDs in FreshRSS."""
        await self.async_edit_tag(item_ids, "user/-/state/com.google/starred")
