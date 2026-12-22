"""Constants for the SUB/WAVE Radio integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "subwave_radio"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.MEDIA_PLAYER,
    Platform.SENSOR,
    Platform.TEXT,
]

CONF_URL = "url"
CONF_PASSWORD = "password"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_NAME = "SUB/WAVE Radio"
DEFAULT_SCAN_INTERVAL = 10
MIN_SCAN_INTERVAL = 5
MAX_SCAN_INTERVAL = 120
MAX_REQUEST_LENGTH = 280

# SUB/WAVE HTTP API endpoints (relative to station base URL)
API_HEALTH = "/api/health"
API_NOW_PLAYING = "/api/now-playing"
API_STATE = "/api/state"
API_SESSION = "/api/session"
API_SCHEDULE = "/api/schedule"
API_REQUEST = "/api/request"
API_LIKE = "/api/like"
API_STATION_AUTH = "/api/station-auth"
API_ARTWORK_CURRENT = "/api/artwork/current"
DEFAULT_STREAM_MOUNT = "/stream.mp3"

# Services
SERVICE_REQUEST_SONG = "request_song"
SERVICE_LIKE_TRACK = "like_track"

ATTR_TEXT = "text"
ATTR_NAME = "name"
ATTR_ENTRY_ID = "entry_id"
