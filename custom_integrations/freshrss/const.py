"""Constants for the FreshRSS integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "freshrss"

CONF_URL: Final = "url"
CONF_USERNAME: Final = "username"
CONF_API_PASSWORD: Final = "api_password"
CONF_VERIFY_SSL: Final = "verify_ssl"
CONF_NOTIFY_SERVICE: Final = "notify_service"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_STREAM_ID: Final = "stream_id"
CONF_MAX_STORIES_PER_POLL: Final = "max_stories_per_poll"
CONF_STORY_FETCH_COUNT: Final = "story_fetch_count"
CONF_SUMMARY_LENGTH: Final = "summary_length"
CONF_INCLUDE_IMAGE: Final = "include_image"
CONF_MARK_READ_ON_NOTIFY: Final = "mark_read_on_notify"
CONF_AUTO_NOTIFY: Final = "auto_notify"

DEFAULT_VERIFY_SSL: Final = True
DEFAULT_SCAN_INTERVAL: Final = 300
DEFAULT_STREAM_ID: Final = "user/-/state/com.google/reading-list"
DEFAULT_MAX_STORIES_PER_POLL: Final = 5
DEFAULT_STORY_FETCH_COUNT: Final = 50
DEFAULT_SUMMARY_LENGTH: Final = 280
DEFAULT_INCLUDE_IMAGE: Final = True
DEFAULT_MARK_READ_ON_NOTIFY: Final = False
DEFAULT_AUTO_NOTIFY: Final = True

EVENT_NEW_STORY: Final = "freshrss_new_story"

ACTION_PREFIX_MARK_READ: Final = "FRESHRSS_MARK_READ"
ACTION_PREFIX_STAR: Final = "FRESHRSS_STAR"

SERVICE_REFRESH: Final = "refresh"
SERVICE_SEND_LATEST: Final = "send_latest_story"
SERVICE_GET_STORIES: Final = "get_stories"
SERVICE_SEND_DIGEST: Final = "send_digest"
SERVICE_MARK_READ: Final = "mark_read"
SERVICE_STAR_STORY: Final = "star_story"

STORAGE_VERSION: Final = 1
STORAGE_KEY_PREFIX: Final = "freshrss_seen_stories"
MAX_SEEN_IDS: Final = 2000
