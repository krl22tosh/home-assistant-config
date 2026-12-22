"""DataUpdateCoordinator for FreshRSS."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import hashlib
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    FreshRSSAuthError,
    FreshRSSClient,
    FreshRSSConnectionError,
    FreshRSSStory,
)
from .const import (
    ACTION_PREFIX_MARK_READ,
    ACTION_PREFIX_STAR,
    CONF_AUTO_NOTIFY,
    CONF_INCLUDE_IMAGE,
    CONF_MARK_READ_ON_NOTIFY,
    CONF_MAX_STORIES_PER_POLL,
    CONF_NOTIFY_SERVICE,
    CONF_SCAN_INTERVAL,
    CONF_STORY_FETCH_COUNT,
    CONF_STREAM_ID,
    CONF_SUMMARY_LENGTH,
    DEFAULT_AUTO_NOTIFY,
    DEFAULT_INCLUDE_IMAGE,
    DEFAULT_MARK_READ_ON_NOTIFY,
    DEFAULT_MAX_STORIES_PER_POLL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STORY_FETCH_COUNT,
    DEFAULT_STREAM_ID,
    DEFAULT_SUMMARY_LENGTH,
    DOMAIN,
    EVENT_NEW_STORY,
    MAX_SEEN_IDS,
    STORAGE_KEY_PREFIX,
    STORAGE_VERSION,
)

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class FreshRSSData:
    """Data exposed by the FreshRSS coordinator."""

    unread_count: int
    stories: list[FreshRSSStory]
    recent_stories: list[FreshRSSStory]


class FreshRSSDataUpdateCoordinator(DataUpdateCoordinator[FreshRSSData]):
    """Coordinator that polls FreshRSS and dispatches notifications for new stories."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: FreshRSSClient,
    ) -> None:
        self.client = client
        self.config_entry = config_entry
        self._store: Store[dict[str, list[str]]] = Store(
            hass,
            STORAGE_VERSION,
            f"{STORAGE_KEY_PREFIX}_{config_entry.entry_id}",
        )
        self._seen_ids: list[str] = []
        self._seen_set: set[str] = set()
        self._initialized_seen = False
        # Maps compact action token -> full FreshRSS item_id for lock-screen actions
        self._action_item_map: dict[str, str] = {}

        scan_interval = self.get_option(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{config_entry.entry_id}",
            update_interval=timedelta(seconds=int(scan_interval)),
        )

    def get_option(self, key: str, default: Any) -> Any:
        """Read setting from options first, then entry data, then default."""
        if key in self.config_entry.options:
            return self.config_entry.options[key]
        if key in self.config_entry.data:
            return self.config_entry.data[key]
        return default

    async def async_set_option(self, key: str, value: Any) -> None:
        """Persist a single option change on the config entry."""
        new_options = dict(self.config_entry.options)
        new_options[key] = value
        self.hass.config_entries.async_update_entry(
            self.config_entry, options=new_options
        )

    def _register_action_token(self, item_id: str) -> str:
        """Create a compact deterministic token for Companion App action payloads."""
        token = hashlib.sha1(item_id.encode("utf-8")).hexdigest()[:12]
        self._action_item_map[token] = item_id
        if len(self._action_item_map) > 500:
            oldest_key = next(iter(self._action_item_map))
            self._action_item_map.pop(oldest_key, None)
        return token

    def resolve_action_item_id(self, action_name: str) -> tuple[str | None, str | None]:
        """Resolve an actionable notification action string to (action_type, item_id)."""
        for prefix, action_type in (
            (f"{ACTION_PREFIX_MARK_READ}_", "mark_read"),
            (f"{ACTION_PREFIX_STAR}_", "star"),
        ):
            if action_name.startswith(prefix):
                token = action_name[len(prefix) :]
                return action_type, self._action_item_map.get(token)

        if action_name == ACTION_PREFIX_MARK_READ:
            return "mark_read", None
        if action_name == ACTION_PREFIX_STAR:
            return "star", None
        return None, None

    async def _async_setup(self) -> None:
        """Load previously seen story IDs from persistent storage."""
        stored = await self._store.async_load()
        if isinstance(stored, dict) and isinstance(stored.get("seen_ids"), list):
            self._seen_ids = [str(item) for item in stored["seen_ids"]]
            self._seen_set = set(self._seen_ids)
            self._initialized_seen = True

    async def _async_save_seen(self) -> None:
        """Persist bounded seen story IDs."""
        if len(self._seen_ids) > MAX_SEEN_IDS:
            self._seen_ids = self._seen_ids[-MAX_SEEN_IDS:]
            self._seen_set = set(self._seen_ids)
        await self._store.async_save({"seen_ids": self._seen_ids})

    async def _async_update_data(self) -> FreshRSSData:
        """Fetch unread count, unread stories, and recent stories; notify on new items."""
        stream_id = str(self.get_option(CONF_STREAM_ID, DEFAULT_STREAM_ID))
        summary_length = int(
            self.get_option(CONF_SUMMARY_LENGTH, DEFAULT_SUMMARY_LENGTH)
        )
        max_per_poll = int(
            self.get_option(CONF_MAX_STORIES_PER_POLL, DEFAULT_MAX_STORIES_PER_POLL)
        )
        story_fetch_count = int(
            self.get_option(CONF_STORY_FETCH_COUNT, DEFAULT_STORY_FETCH_COUNT)
        )
        fetch_count = max(story_fetch_count, max_per_poll)

        try:
            unread_count = await self.client.async_get_unread_count()
            unread_stories = await self.client.async_get_stories(
                stream_id=stream_id,
                count=fetch_count,
                summary_length=summary_length,
                unread_only=True,
            )
            recent_stories = await self.client.async_get_stories(
                stream_id=stream_id,
                count=story_fetch_count,
                summary_length=summary_length,
                unread_only=False,
            )
        except FreshRSSAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FreshRSSConnectionError as err:
            raise UpdateFailed(str(err)) from err

        if not self._initialized_seen:
            for story in unread_stories:
                if story.item_id not in self._seen_set:
                    self._seen_ids.append(story.item_id)
                    self._seen_set.add(story.item_id)
            self._initialized_seen = True
            await self._async_save_seen()
            return FreshRSSData(
                unread_count=unread_count,
                stories=unread_stories,
                recent_stories=recent_stories,
            )

        new_stories = [s for s in unread_stories if s.item_id not in self._seen_set]
        if new_stories:
            to_notify = list(reversed(new_stories[:max_per_poll]))
            for story in new_stories:
                if story.item_id not in self._seen_set:
                    self._seen_ids.append(story.item_id)
                    self._seen_set.add(story.item_id)
            await self._async_save_seen()

            auto_notify = bool(self.get_option(CONF_AUTO_NOTIFY, DEFAULT_AUTO_NOTIFY))
            notified_ids: list[str] = []
            for story in to_notify:
                await self.async_dispatch_story(story, send_notify=auto_notify)
                notified_ids.append(story.item_id)

            if auto_notify and self.get_option(
                CONF_MARK_READ_ON_NOTIFY, DEFAULT_MARK_READ_ON_NOTIFY
            ):
                try:
                    await self.client.async_mark_as_read(notified_ids)
                except FreshRSSConnectionError as err:
                    _LOGGER.warning("Failed to mark notified stories as read: %s", err)

        return FreshRSSData(
            unread_count=unread_count,
            stories=unread_stories,
            recent_stories=recent_stories,
        )

    async def async_dispatch_story(
        self, story: FreshRSSStory, *, send_notify: bool = True
    ) -> None:
        """Fire a Home Assistant event and optionally send configured notifications."""
        include_image = bool(self.get_option(CONF_INCLUDE_IMAGE, DEFAULT_INCLUDE_IMAGE))
        image_url = story.image_url if include_image else None

        self.hass.bus.async_fire(
            EVENT_NEW_STORY,
            {
                "entry_id": self.config_entry.entry_id,
                "item_id": story.item_id,
                "title": story.title,
                "summary": story.summary,
                "url": story.url,
                "image_url": image_url,
                "feed_title": story.feed_title,
                "published": story.published.isoformat() if story.published else None,
            },
        )

        if not send_notify:
            return

        raw_targets = str(self.get_option(CONF_NOTIFY_SERVICE, "") or "").strip()
        if not raw_targets:
            return

        targets = [t.strip() for t in raw_targets.split(",") if t.strip()]
        for target in targets:
            await self._async_send_to_target(target, story, image_url)

    async def async_send_digest(
        self,
        *,
        limit: int = 10,
        stream_id: str | None = None,
        unread_only: bool = True,
        notify_service: str | None = None,
        title: str | None = None,
    ) -> int:
        """Bundle top stories into a single digest notification with lead image."""
        target_stream = stream_id or str(
            self.get_option(CONF_STREAM_ID, DEFAULT_STREAM_ID)
        )
        summary_length = min(
            140,
            int(self.get_option(CONF_SUMMARY_LENGTH, DEFAULT_SUMMARY_LENGTH)),
        )
        stories = await self.client.async_get_stories(
            stream_id=target_stream,
            count=limit,
            summary_length=summary_length,
            unread_only=unread_only,
        )
        if not stories:
            return 0

        include_image = bool(self.get_option(CONF_INCLUDE_IMAGE, DEFAULT_INCLUDE_IMAGE))
        lead_image = (
            next((s.image_url for s in stories if s.image_url), None)
            if include_image
            else None
        )
        digest_title = title or f"FreshRSS Digest ({len(stories)} stories)"

        raw_targets = (
            notify_service
            if notify_service is not None
            else str(self.get_option(CONF_NOTIFY_SERVICE, "") or "")
        ).strip()
        if not raw_targets:
            return len(stories)

        targets = [t.strip() for t in raw_targets.split(",") if t.strip()]
        for target in targets:
            await self._async_send_digest_to_target(
                target=target,
                title=digest_title,
                stories=stories,
                lead_image=lead_image,
            )
        return len(stories)

    async def _async_send_digest_to_target(
        self,
        *,
        target: str,
        title: str,
        stories: list[FreshRSSStory],
        lead_image: str | None,
    ) -> None:
        """Send a bundled digest notification to a single HA notify target."""
        if "." in target:
            domain, service = target.split(".", 1)
        else:
            domain, service = "notify", target

        if (domain, service) in (
            ("notify", "persistent_notification"),
            ("persistent_notification", "create"),
        ):
            lines: list[str] = []
            if lead_image:
                lines.append(f"![Digest Cover]({lead_image})")
            for s in stories:
                link_part = f" ([Read]({s.url}))" if s.url else ""
                lines.append(f"- **{s.feed_title}**: {s.title}{link_part}\n  {s.summary}")
            service_data: dict[str, Any] = {
                "title": title,
                "message": "\n\n".join(lines),
            }
            call_domain, call_service = "persistent_notification", "create"
        else:
            lines = [f"• {s.feed_title}: {s.title}" for s in stories]
            extra_data: dict[str, Any] = {}
            if lead_image:
                extra_data["image"] = lead_image
                extra_data["entity_picture"] = lead_image
            if stories[0].url:
                extra_data["url"] = stories[0].url
                extra_data["clickAction"] = stories[0].url

            service_data = {
                "title": title,
                "message": "\n".join(lines),
            }
            if extra_data:
                service_data["data"] = extra_data
            call_domain, call_service = domain, service

        try:
            await self.hass.services.async_call(
                call_domain,
                call_service,
                service_data,
                blocking=False,
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.error(
                "Error calling %s.%s for FreshRSS digest: %s",
                call_domain,
                call_service,
                err,
            )

    async def _async_send_to_target(
        self,
        target: str,
        story: FreshRSSStory,
        image_url: str | None,
    ) -> None:
        """Send a notification with image, summary, and lock-screen action buttons."""
        if "." in target:
            domain, service = target.split(".", 1)
        else:
            domain, service = "notify", target

        title = f"{story.feed_title}: {story.title}" if story.feed_title else story.title

        if (domain, service) in (
            ("notify", "persistent_notification"),
            ("persistent_notification", "create"),
        ):
            parts = [story.summary]
            if image_url:
                parts.append(f"![{story.title}]({image_url})")
            if story.url:
                parts.append(f"[Read full story]({story.url})")
            service_data: dict[str, Any] = {
                "title": title,
                "message": "\n\n".join(parts),
            }
            call_domain, call_service = "persistent_notification", "create"
        else:
            token = self._register_action_token(story.item_id)
            extra_data: dict[str, Any] = {
                "actions": [
                    {
                        "action": f"{ACTION_PREFIX_MARK_READ}_{token}",
                        "title": "Mark Read",
                    },
                    {
                        "action": f"{ACTION_PREFIX_STAR}_{token}",
                        "title": "Star",
                    },
                ]
            }
            if image_url:
                extra_data["image"] = image_url
                extra_data["entity_picture"] = image_url
            if story.url:
                extra_data["url"] = story.url
                extra_data["clickAction"] = story.url

            service_data = {
                "title": title,
                "message": story.summary,
                "data": extra_data,
            }
            call_domain, call_service = domain, service

        try:
            await self.hass.services.async_call(
                call_domain,
                call_service,
                service_data,
                blocking=False,
            )
        except Exception as err:  # noqa: BLE001
            _LOGGER.error(
                "Error calling %s.%s for FreshRSS story '%s': %s",
                call_domain,
                call_service,
                story.title,
                err,
            )
