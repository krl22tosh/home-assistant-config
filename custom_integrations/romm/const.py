"""Constants for the RomM integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "romm"

CONF_URL = "url"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_VERIFY_SSL = "verify_ssl"
CONF_ENABLE_PANEL = "enable_panel"
CONF_PANEL_TITLE = "panel_title"
CONF_PANEL_ICON = "panel_icon"
CONF_EJS_CDN = "ejs_cdn"

DEFAULT_PANEL_TITLE = "RomM Arcade"
DEFAULT_PANEL_ICON = "mdi:gamepad-variant"
DEFAULT_VERIFY_SSL = True
DEFAULT_ENABLE_PANEL = True
DEFAULT_EJS_CDN = "https://cdn.emulatorjs.org/stable/data/"

SCAN_INTERVAL = timedelta(minutes=10)
SIGNED_URL_TTL = timedelta(hours=4)

PLATFORMS_HA = ["sensor"]

# Mapping from RomM platform slugs (and common aliases) to EmulatorJS core identifiers.
# See https://emulatorjs.org/docs/systems and https://docs.romm.app/latest/using/in-browser-play/emulatorjs/
PLATFORM_TO_EJS_CORE: dict[str, str] = {
    # Nintendo
    "nes": "nes",
    "famicom": "nes",
    "fds": "nes",
    "snes": "snes",
    "sfc": "snes",
    "super-famicom": "snes",
    "n64": "n64",
    "nintendo-64": "n64",
    "gb": "gb",
    "game-boy": "gb",
    "gbc": "gbc",
    "game-boy-color": "gbc",
    "gba": "gba",
    "game-boy-advance": "gba",
    "nds": "nds",
    "nintendo-ds": "nds",
    "nintendo-dsi": "nds",
    "vb": "vb",
    "virtual-boy": "vb",
    # Sega
    "sms": "segaMS",
    "mastersystem": "segaMS",
    "master-system": "segaMS",
    "genesis": "segaMD",
    "megadrive": "segaMD",
    "mega-drive": "segaMD",
    "sega-mega-drive-slash-genesis": "segaMD",
    "segacd": "segaCD",
    "sega-cd": "segaCD",
    "sega32x": "sega32x",
    "32x": "sega32x",
    "gg": "segaGG",
    "gamegear": "segaGG",
    "game-gear": "segaGG",
    "saturn": "segaSaturn",
    "sega-saturn": "segaSaturn",
    # Sony
    "psx": "psx",
    "ps1": "psx",
    "ps": "psx",
    "playstation": "psx",
    "psp": "psp",
    # Atari
    "atari2600": "atari2600",
    "atari-2600": "atari2600",
    "atari5200": "atari5200",
    "atari-5200": "atari5200",
    "atari7800": "atari7800",
    "atari-7800": "atari7800",
    "lynx": "lynx",
    "atari-lynx": "lynx",
    "jaguar": "jaguar",
    "atari-jaguar": "jaguar",
    # NEC / SNK / Bandai / Arcade / Misc
    "pce": "pce",
    "pcengine": "pce",
    "turbografx-16": "pce",
    "tg16": "pce",
    "ngp": "ngp",
    "ngpc": "ngp",
    "neogeopocket": "ngp",
    "wonderswan": "ws",
    "ws": "ws",
    "wsc": "ws",
    "coleco": "coleco",
    "colecovision": "coleco",
    "arcade": "arcade",
    "mame": "mame2003",
    "fbneo": "fbneo",
    "neogeo": "fbneo",
    "dos": "dos",
    "msdos": "dos",
    "amiga": "amiga",
    "c64": "vice_x64",
    "3do": "3do",
}
