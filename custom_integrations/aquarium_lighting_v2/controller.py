"""Small local aquarium world controller.

Only the Fluval native effect is used on the Fluval fixture. RGB moonlight is
sent to the separate ColorCast/Glowrium fixtures, never to Fluval.
"""
from __future__ import annotations
from datetime import timedelta, time as dt_time, datetime
import math
import asyncio
import logging
import random
import json

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_interval, async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN, WORLDS, WEATHER_OPTIONS, PHOTOPERIOD_OPTIONS, MOONLIGHT_OPTIONS, WEATHER_MOONLIGHT_MAP,
    LIGHTING_PROFILES, WEATHER_EFFECTS, FLUVAL_EFFECTS, MOONLIGHT_RGB,
    WORLD_LIGHTING, GLOWRIUM_PROFILE_INTENSITY, MOONLIGHT_INTENSITY, ATMOSPHERE_OPTIONS, MOOD_OPTIONS, DIRECTOR_OPTIONS,
    EVENT_OPTIONS, TIME_MACHINE_OPTIONS, SEASON_OPTIONS, SPECTRUM_PRESETS,
    MOOD_INTENSITY, DIRECTOR_INTENSITY, SCENE_OPTIONS, SCENE_PRESETS,
    MOTION_MODE_OPTIONS, ANIMATION_OPTIONS,
)

_LOGGER = logging.getLogger(__name__)

DEFAULTS = {
    "fluval_master": "light.aquarium_fluval_light",
    "colorcast": "light.aquarium_atmosphere",
    "glowrium_white": "light.aquarium_glowrium_white",
    "glowrium_blue": "light.aquarium_glowrium_blue",
    "glowrium_cyan": "light.aquarium_glowrium_cyan",
    "glowrium_red": "light.aquarium_glowrium_red",
    "glowrium_violet": "light.aquarium_glowrium_violet",
    "glowrium_uva": "light.aquarium_glowrium_uva",
}

class TankController:
    def __init__(self, hass: HomeAssistant, entry):
        self.hass = hass
        self.entry = entry
        self.cfg = {**DEFAULTS, **entry.data, **entry.options}
        self.store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_simple")
        self.world = "Amazon Blackwater"
        self.scene = "Amazon Blackwater"
        self.weather = "Local cycle"
        self.photoperiod = "Natural"
        self.moonlight = "Natural silver"
        self.profile = "Freshwater"
        self.schedule_enabled = True
        self.transition_minutes = 30  # legacy compatibility
        self.dawn_ramp_minutes = 45
        self.sunrise_to_midday_minutes = 90
        self.midday_to_sunset_minutes = 90
        self.sunset_to_moon_minutes = 100
        self.sunrise_offset = 0
        self.sunset_offset = 0
        self.moon_off_time = dt_time(0, 0)
        self.moon_fade_minutes = 60
        self.schedule_mode = "Daily Times"
        self.sunrise_time = dt_time(9, 0)
        self.sunset_time = dt_time(19, 0)
        self.schedule_datetime = dt_util.now().replace(hour=9, minute=0, second=0, microsecond=0)
        self.rotation_enabled = {"world": True, "weather": True, "atmosphere": True, "mood": True, "director": True, "spectrum": True, "moonlight": True, "events": True}
        self.rotation_last = {}
        self.rotation_intervals = {"world": 240, "weather": 90, "atmosphere": 90, "mood": 60, "director": 180, "spectrum": 180, "moonlight": 120}
        self._last_event_rotation = None
        self._next_event_at = None
        self._event_history = []
        self._event_previous_intensity = None
        self.phase = "Night"
        self.status = "Starting"
        self.active_effect = "Off"
        self.storm_until = None
        self.storm_effect = "Thunderstorm"
        self.storm_is_random = False
        self.random_storms = False
        self._storm_start_unsub = None
        self._storm_end_unsub = None
        self._flash_unsubs = []
        self._last_output = None
        self._last_channel_values = None
        self._last_world_lighting = None
        self._last_colorcast_signature = None
        self._colorcast_target_rgb = None
        self._colorcast_target_brightness = None
        self._colorcast_output_owner = "Day Program"
        self._pending_world_apply = False
        self._last_health_snapshot = None
        self._last_notified_phase = None
        self._unsub = None
        # 3.0 creative controls
        self.atmosphere = "Natural"
        self.mood = "Natural"
        self.director = "Natural"
        self.event = "Off"
        self.event_variant = "none"
        self.time_machine = "Off"
        self._time_machine_previous_world = None
        self.season = "Off"
        self.global_intensity = 100
        self.warmth = 0
        self.saturation = 100
        self.atmosphere_intensity = 45
        self.spectrum_preset = "World palette"
        self.custom_rgb = (35, 145, 220)
        self._event_started = None
        self._event_unsub = None
        self._last_event_phase = None
        self.motion_mode = "Off"
        self.animation = "Scene Motion"
        self.motion_intensity = 65
        self.motion_speed = 50
        self._motion_unsub = None
        self._motion_tick = 0
        self._colorcast_base_brightness = None
        self._last_motion_sent_brightness = None
        self._last_motion_sent_at = None
        self._last_glowrium_motion_at = None
        self._last_glowrium_motion_levels = {}
        self._cloud_dip_until = None
        self._last_presence_shimmer_at = None
        self._post_storm_glow_until = None
        self._startup_task = None
        self._startup_recovery_complete = False

    async def async_start(self):
        saved = await self.store.async_load() or {}
        self.world = saved.get("world", self.world) if saved.get("world") in WORLDS else self.world
        self.scene = saved.get("scene", self.scene) if saved.get("scene") in SCENE_OPTIONS else self.scene
        self.weather = saved.get("weather", self.weather) if saved.get("weather") in WEATHER_OPTIONS else self.weather
        self.photoperiod = "10 hours"
        self.moonlight = saved.get("moonlight", self.moonlight) if saved.get("moonlight") in MOONLIGHT_OPTIONS else self.moonlight
        # Every HA restart returns to the requested planted-tank baseline.
        # Runtime profile/mode changes remain available until the next reboot.
        self.profile = "Freshwater Planted"
        self.schedule_enabled = True
        self.random_storms = bool(saved.get("random_storms", False))
        self.atmosphere = saved.get("atmosphere", self.atmosphere) if saved.get("atmosphere") in ATMOSPHERE_OPTIONS else self.atmosphere
        self.mood = saved.get("mood", self.mood) if saved.get("mood") in MOOD_OPTIONS else self.mood
        self.director = saved.get("director", self.director) if saved.get("director") in DIRECTOR_OPTIONS else self.director
        self.time_machine = saved.get("time_machine", self.time_machine) if saved.get("time_machine") in TIME_MACHINE_OPTIONS else self.time_machine
        self._time_machine_previous_world = saved.get("time_machine_previous_world") if saved.get("time_machine_previous_world") in WORLDS else None
        self.season = saved.get("season", self.season) if saved.get("season") in SEASON_OPTIONS else self.season
        self.global_intensity = max(0, min(100, int(saved.get("global_intensity", 100))))
        self.warmth = max(-100, min(100, int(saved.get("warmth", 0))))
        self.saturation = max(0, min(100, int(saved.get("saturation", 100))))
        self.atmosphere_intensity = max(0, min(100, int(saved.get("atmosphere_intensity", 45))))
        self.spectrum_preset = saved.get("spectrum_preset", "World palette")
        self.custom_rgb = tuple(saved.get("custom_rgb", (35, 145, 220)))
        self.motion_mode = saved.get("motion_mode", "Off") if saved.get("motion_mode", "Off") in MOTION_MODE_OPTIONS else "Off"
        self.animation = saved.get("animation", "Scene Motion") if saved.get("animation", "Scene Motion") in ANIMATION_OPTIONS else "Scene Motion"
        self.motion_intensity = max(0, min(100, int(saved.get("motion_intensity", 65))))
        self.motion_speed = max(1, min(100, int(saved.get("motion_speed", 50))))
        self.transition_minutes = int(saved.get("transition_minutes", 30))
        self.dawn_ramp_minutes = max(10, min(180, int(saved.get("dawn_ramp_minutes", 45))))
        self.sunrise_to_midday_minutes = max(10, min(240, int(saved.get("sunrise_to_midday_minutes", 90))))
        self.midday_to_sunset_minutes = max(10, min(240, int(saved.get("midday_to_sunset_minutes", 90))))
        self.sunset_to_moon_minutes = max(10, min(240, int(saved.get("sunset_to_moon_minutes", 100))))
        self.sunrise_offset = max(-180, min(180, int(saved.get("sunrise_offset", 0))))
        self.sunset_offset = max(-180, min(180, int(saved.get("sunset_offset", 0))))
        # Hard blackout is the default boot state after midnight.
        self.moon_off_time = self._parse_time(saved.get("moon_off_time"), dt_time(0, 0))
        self.moon_fade_minutes = max(5, min(180, int(saved.get("moon_fade_minutes", 60))))
        self.schedule_mode = saved.get("schedule_mode", "Daily Times")
        if self.schedule_mode not in ("Actual Sun", "Daily Times", "Date & Time Override"):
            self.schedule_mode = "Daily Times"
        self.sunrise_time = self._parse_time(saved.get("sunrise_time"), dt_time(9, 0))
        self.sunset_time = self._parse_time(saved.get("sunset_time"), dt_time(19, 0))
        try:
            self.schedule_datetime = dt_util.as_local(datetime.fromisoformat(saved.get("schedule_datetime"))) if saved.get("schedule_datetime") else self.schedule_datetime
        except (TypeError, ValueError):
            pass
        saved_rotation = saved.get("rotation_enabled", {})
        self.rotation_enabled.update({k: bool(v) for k, v in saved_rotation.items() if k in self.rotation_enabled})
        self.rotation_last = {k: dt_util.now() for k in self.rotation_intervals}
        self._last_event_rotation = dt_util.now()
        self._event_history = list(saved.get("rotation_history", []))[-30:]
        try:
            self._next_event_at = dt_util.as_local(datetime.fromisoformat(saved.get("next_event_at"))) if saved.get("next_event_at") else dt_util.now() + timedelta(seconds=random.randint(2*60*60, 6*60*60))
        except (TypeError, ValueError):
            self._next_event_at = dt_util.now() + timedelta(seconds=random.randint(2*60*60, 6*60*60))
        # Start the clocks immediately, but do not issue the first fixture writes
        # until the independent light integrations have had time to publish states.
        # Startup recovery runs in the background so this config entry never blocks
        # Home Assistant while BLE/Wi-Fi fixtures are connecting.
        self._unsub = async_track_time_interval(self.hass, self._tick, timedelta(minutes=1))
        self._motion_unsub = async_track_time_interval(self.hass, self._motion_update, timedelta(seconds=10))
        self._startup_task = self.hass.async_create_task(self._async_startup_recovery())
        await self._notify_central("Aquarium Lighting Online", f"Tank lighting controller started. Waiting for lighting fixtures. Profile: {self.profile}. World: {self.world}.", "normal")
        if self.random_storms and self.schedule_enabled:
            self._schedule_random_storm()

    def _glowrium_entities_ready(self):
        """True only when every configured Glowrium channel is published and usable."""
        keys = ("glowrium_white", "glowrium_blue", "glowrium_cyan", "glowrium_red", "glowrium_violet", "glowrium_uva")
        for key in keys:
            entity_id = self.cfg.get(key)
            state = self.hass.states.get(entity_id) if entity_id else None
            if state is None or state.state in ("unknown", "unavailable"):
                return False
        return True

    async def _async_startup_recovery(self):
        """Wait up to five minutes for Glowrium, then apply the current live state."""
        delays = (5, 5, 10, 10, 15, 15, 20, 20, 30, 30, 30, 30, 30, 30)
        ready = self._glowrium_entities_ready()
        for delay in delays:
            if ready:
                break
            await asyncio.sleep(delay)
            ready = self._glowrium_entities_ready()
        if not ready:
            missing = []
            for key in ("glowrium_white", "glowrium_blue", "glowrium_cyan", "glowrium_red", "glowrium_violet", "glowrium_uva"):
                entity_id = self.cfg.get(key)
                state = self.hass.states.get(entity_id) if entity_id else None
                if state is None or state.state in ("unknown", "unavailable"):
                    missing.append(entity_id or key)
            _LOGGER.warning("Startup recovery: Glowrium is still not fully ready after waiting; unavailable channels: %s. Minute scheduler will continue retrying.", ", ".join(missing))
        else:
            _LOGGER.info("Startup recovery: all Glowrium channels are available; applying the current scene and photoperiod.")
        try:
            # Force a full pass so cached signatures from before the restart cannot
            # suppress the initial fixture restoration. Fluval failures are isolated.
            self._last_output = None
            self._last_channel_values = None
            self._last_world_lighting = None
            self._last_colorcast_signature = None
            await self.async_update(force=True)
            self._startup_recovery_complete = True
            _LOGGER.info("Startup recovery pass completed (Glowrium ready=%s).", ready)
        except Exception:
            _LOGGER.exception("Startup recovery pass failed; the regular scheduler will retry on its next tick.")

    async def async_stop(self):
        if self._unsub:
            self._unsub()
            self._unsub = None
        if self._motion_unsub:
            self._motion_unsub()
            self._motion_unsub = None
        self._cancel_timer("_storm_start_unsub")
        self._cancel_timer("_storm_end_unsub")
        self._cancel_flash_timers()
        if self._event_unsub:
            self._event_unsub(); self._event_unsub = None
        if self._startup_task and not self._startup_task.done():
            self._startup_task.cancel()
        self._startup_task = None

    async def _tick(self, _now):
        await self._run_daily_rotations()
        await self.async_update()

    @staticmethod
    def _parse_time(value, fallback):
        try:
            return dt_time.fromisoformat(value) if isinstance(value, str) else fallback
        except ValueError:
            return fallback

    def _next_choice(self, options, current):
        choices = [x for x in options if x != current]
        return random.choice(choices or list(options))

    async def _run_daily_rotations(self):
        """Keep the Day Program authoritative; run only the separate event layer in Auto."""
        if not self.schedule_enabled:
            return
        maintenance = self.hass.states.get("input_boolean.aquarium_maintenance_active")
        if maintenance and maintenance.state == "on":
            return
        now = dt_util.now()
        sunrise, sunset = self._sun_times(now)
        if self._in_blackout(now, sunrise, sunset):
            return
        changed = False
        # Auto Day Program is the sole owner of creative recipe fields. Rotation
        # preferences are retained, but every timed creative rotation is suspended.
        # Cinematic events are a separate, phase-limited accent layer only.
        option_map = {
            "world": list(WORLDS),
            "weather": [x for x in WEATHER_OPTIONS if x != "Local cycle"],
            "atmosphere": ATMOSPHERE_OPTIONS,
            "mood": MOOD_OPTIONS,
            "director": DIRECTOR_OPTIONS,
            "spectrum": ["World palette", *SPECTRUM_PRESETS],
            "moonlight": MOONLIGHT_OPTIONS[:-1],
        }
        attr_map = {"spectrum": "spectrum_preset"}
        auto_director = self.director == "Auto Director"
        for key, options in option_map.items():
            # Master Day Program owns all creative recipe fields in Auto.
            if self.schedule_enabled:
                continue
            # Auto Director moves as a single scene; independent rotations would fight it.
            if auto_director and key in ("world", "weather", "atmosphere", "mood", "spectrum"):
                continue
            if not self.rotation_enabled.get(key, False):
                continue
            if key == "moonlight" and self.phase not in ("Early Night", "Late Night"):
                continue
            last = self.rotation_last.get(key, now)
            interval = self.rotation_intervals[key]
            if (now - last).total_seconds() < interval * 60:
                continue
            attr = attr_map.get(key, key)
            chosen = self._next_choice(options, getattr(self, attr))
            if key == "director" and chosen == "Auto Director":
                self.director = "Auto Director"
                scene = self._next_choice(SCENE_OPTIONS, self.scene)
                await self.async_set_scene(scene)
                self.rotation_last[key] = now
                self._record_event(f"Auto Director scene: {scene}")
                changed = True
                continue
            if key == "spectrum":
                await self.async_set_spectrum(chosen)
            elif key in ("world", "weather", "moonlight"):
                await self.async_set(key, chosen)
            else:
                await self.async_set_creative(key, chosen)
            self.rotation_last[key] = now
            self._record_event(f"{key.title()} rotated to {chosen}")
            changed = True
        # Events use a separate randomized 2–6 hour cadence. Blackout is a hard stop;
        # nighttime events are rendered through their subdued moonlight variant.
        if self.rotation_enabled.get("events", False) and self.phase != "Blackout":
            if self.storm_until and now < self.storm_until:
                self._next_event_at = self.storm_until + timedelta(minutes=5)
            if self._next_event_at is None or now >= self._next_event_at:
                candidates = [x for x in EVENT_OPTIONS if x not in ("Off", "Thunderstorm", "Blackout")]
                event = random.choice(candidates)
                self._last_event_rotation = now
                self._next_event_at = now + timedelta(seconds=random.randint(2*60*60, 6*60*60))
                await self.async_start_event(event)
                self._record_event(f"Cinematic event: {event}")
                changed = True
        if changed:
            await self._save()

    def _record_event(self, message):
        self._event_history.append({"time": dt_util.now().isoformat(), "message": message})
        self._event_history = self._event_history[-30:]

    def export_settings(self):
        """Return a portable snapshot of user-adjustable controller settings."""
        settings = {
            "world": self.world, "scene": self.scene, "weather": self.weather,
            "moonlight": self.moonlight,
            "random_storms": self.random_storms, "transition_minutes": self.transition_minutes,
            "dawn_ramp_minutes": self.dawn_ramp_minutes,
            "sunrise_to_midday_minutes": self.sunrise_to_midday_minutes,
            "midday_to_sunset_minutes": self.midday_to_sunset_minutes,
            "sunset_to_moon_minutes": self.sunset_to_moon_minutes,
            "sunrise_offset": self.sunrise_offset, "sunset_offset": self.sunset_offset,
            "moon_off_time": self.moon_off_time.isoformat(), "moon_fade_minutes": self.moon_fade_minutes,
            "schedule_mode": self.schedule_mode, "sunrise_time": self.sunrise_time.isoformat(),
            "sunset_time": self.sunset_time.isoformat(), "schedule_datetime": self.schedule_datetime.isoformat(),
            "atmosphere": self.atmosphere, "mood": self.mood, "director": self.director,
            "time_machine": self.time_machine, "season": self.season,
            "global_intensity": self.global_intensity, "warmth": self.warmth,
            "saturation": self.saturation, "atmosphere_intensity": self.atmosphere_intensity,
            "spectrum_preset": self.spectrum_preset, "custom_rgb": list(self.custom_rgb),
            "motion_mode": self.motion_mode, "animation": self.animation,
            "motion_intensity": self.motion_intensity, "motion_speed": self.motion_speed,
            "rotation_enabled": dict(self.rotation_enabled),
        }
        fixture_keys = ("fluval_master", "colorcast", "glowrium_white", "glowrium_blue",
                        "glowrium_cyan", "glowrium_red", "glowrium_violet", "glowrium_uva")
        fixture_entities = {key: self.cfg.get(key) for key in fixture_keys}
        return {"schema": 1, "settings": settings, "fixture_entities": fixture_entities}

    async def async_import_settings(self, raw_settings):
        """Validate and apply a previously exported settings JSON document."""
        try:
            payload = json.loads(raw_settings)
        except (TypeError, json.JSONDecodeError) as err:
            raise ValueError("Settings must be a valid JSON backup") from err
        if (not isinstance(payload, dict) or payload.get("schema") != 1
                or not isinstance(payload.get("settings"), dict)
                or not set(payload).issubset({"schema", "settings", "fixture_entities"})):
            raise ValueError("Unsupported settings backup format")
        incoming = payload["settings"]
        fixture_entities = payload.get("fixture_entities")
        if fixture_entities is not None:
            fixture_keys = {"fluval_master", "colorcast", "glowrium_white", "glowrium_blue",
                            "glowrium_cyan", "glowrium_red", "glowrium_violet", "glowrium_uva"}
            if (not isinstance(fixture_entities, dict) or not set(fixture_entities).issubset(fixture_keys)
                    or not fixture_entities.get("fluval_master")
                    or any(value is not None and (not isinstance(value, str) or not value.startswith("light."))
                           for value in fixture_entities.values())):
                raise ValueError("Invalid fixture entity mappings in backup")
            configured = [value for value in fixture_entities.values() if value]
            if len(configured) != len(set(configured)):
                raise ValueError("Backup maps one light to multiple fixture roles")
        current = self.export_settings()["settings"]
        if not set(incoming).issubset(current):
            raise ValueError("Backup contains unknown settings")
        choices = {
            "world": WORLDS, "scene": SCENE_OPTIONS, "weather": WEATHER_OPTIONS,
            "moonlight": MOONLIGHT_OPTIONS, "atmosphere": ATMOSPHERE_OPTIONS,
            "mood": MOOD_OPTIONS, "director": DIRECTOR_OPTIONS,
            "time_machine": TIME_MACHINE_OPTIONS, "season": SEASON_OPTIONS,
            "motion_mode": MOTION_MODE_OPTIONS, "animation": ANIMATION_OPTIONS,
            "spectrum_preset": SPECTRUM_PRESETS,
            "schedule_mode": ("Actual Sun", "Daily Times", "Date & Time Override"),
        }
        staged = {}
        for key, value in incoming.items():
            if key in choices:
                if not isinstance(value, str) or value not in choices[key]:
                    raise ValueError(f"Invalid value for {key}")
                staged[key] = value
            elif key in ("schedule_enabled", "random_storms"):
                if not isinstance(value, bool):
                    raise ValueError(f"{key} must be true or false")
                staged[key] = value
            elif key in ("moon_off_time", "sunrise_time", "sunset_time"):
                try:
                    staged[key] = dt_time.fromisoformat(value)
                except (TypeError, ValueError) as err:
                    raise ValueError(f"Invalid time for {key}") from err
            elif key == "schedule_datetime":
                try:
                    staged[key] = datetime.fromisoformat(value)
                except (TypeError, ValueError) as err:
                    raise ValueError("Invalid schedule_datetime") from err
            elif key == "custom_rgb":
                if not isinstance(value, list) or len(value) != 3 or any(type(channel) is not int or not 0 <= channel <= 255 for channel in value):
                    raise ValueError("custom_rgb must contain three integers from 0 to 255")
                staged[key] = tuple(value)
            elif key == "rotation_enabled":
                if not isinstance(value, dict) or any(name not in self.rotation_enabled or not isinstance(enabled, bool) for name, enabled in value.items()):
                    raise ValueError("Invalid rotation_enabled mapping")
                staged[key] = {**self.rotation_enabled, **value}
            else:
                bounds = {
                    "transition_minutes": (1, 180), "dawn_ramp_minutes": (10, 180),
                    "sunrise_to_midday_minutes": (10, 240), "midday_to_sunset_minutes": (10, 240),
                    "sunset_to_moon_minutes": (10, 240), "sunrise_offset": (-180, 180),
                    "sunset_offset": (-180, 180), "moon_fade_minutes": (5, 180),
                    "global_intensity": (0, 100), "warmth": (-100, 100),
                    "saturation": (0, 100), "atmosphere_intensity": (0, 100),
                    "motion_intensity": (0, 100), "motion_speed": (1, 100),
                }
                low, high = bounds[key]
                if type(value) is not int or not low <= value <= high:
                    raise ValueError(f"Invalid numeric value for {key}")
                staged[key] = value
        for key, value in staged.items():
            if key == "schedule_datetime":
                value = dt_util.as_local(value)
            setattr(self, key, value)
        await self._save()
        await self.async_update(force=True)
        if fixture_entities is not None:
            self.hass.config_entries.async_update_entry(
                self.entry, options={**self.entry.options, **fixture_entities}
            )

    async def _save(self):
        await self.store.async_save({
            "scene": self.scene, "world": self.world, "weather": self.weather,
            "photoperiod": self.photoperiod, "moonlight": self.moonlight,
            "profile": self.profile, "schedule_enabled": self.schedule_enabled,
            "transition_minutes": self.transition_minutes,
            "dawn_ramp_minutes": self.dawn_ramp_minutes,
            "sunrise_to_midday_minutes": self.sunrise_to_midday_minutes,
            "midday_to_sunset_minutes": self.midday_to_sunset_minutes,
            "sunset_to_moon_minutes": self.sunset_to_moon_minutes,
            "sunrise_offset": self.sunrise_offset, "sunset_offset": self.sunset_offset,
            "moon_off_time": self.moon_off_time.isoformat(),
            "moon_fade_minutes": self.moon_fade_minutes,
            "schedule_mode": self.schedule_mode,
            "sunrise_time": self.sunrise_time.isoformat(), "sunset_time": self.sunset_time.isoformat(),
            "schedule_datetime": self.schedule_datetime.isoformat(),
            "random_storms": self.random_storms,
            "atmosphere": self.atmosphere, "mood": self.mood, "director": self.director,
            "time_machine": self.time_machine, "time_machine_previous_world": self._time_machine_previous_world, "season": self.season,
            "global_intensity": self.global_intensity, "warmth": self.warmth,
            "saturation": self.saturation, "atmosphere_intensity": self.atmosphere_intensity,
            "spectrum_preset": self.spectrum_preset, "custom_rgb": list(self.custom_rgb),
            "motion_mode": self.motion_mode, "animation": self.animation,
            "motion_intensity": self.motion_intensity, "motion_speed": self.motion_speed,
            "rotation_enabled": dict(self.rotation_enabled), "rotation_intervals_minutes": dict(self.rotation_intervals),
            "rotation_history": list(self._event_history), "schedule_mode": self.schedule_mode,
            "next_event_at": self._next_event_at.isoformat() if self._next_event_at else None,
            "sunrise_time": self.sunrise_time.isoformat(), "sunset_time": self.sunset_time.isoformat(),
            "sunrise_offset": self.sunrise_offset, "sunset_offset": self.sunset_offset,
            "moon_off_time": self.moon_off_time.isoformat(), "moon_fade_minutes": self.moon_fade_minutes,
            "next_rotation": {k: (self.rotation_last.get(k, dt_util.now()) + timedelta(minutes=v)).isoformat() for k, v in self.rotation_intervals.items()},
        })

    def _cancel_timer(self, name):
        cancel = getattr(self, name, None)
        if cancel:
            cancel()
            setattr(self, name, None)

    def _cancel_flash_timers(self):
        for cancel in self._flash_unsubs:
            cancel()
        self._flash_unsubs.clear()

    def _schedule_random_storm(self):
        self._cancel_timer("_storm_start_unsub")
        if not (self.random_storms and self.schedule_enabled) or self.storm_until:
            return
        delay = random.randint(2 * 60 * 60, 6 * 60 * 60)
        self._storm_start_unsub = async_call_later(
            self.hass, delay,
            lambda _now: self.hass.async_create_task(self._start_random_storm()),
        )

    async def async_set_random_storms(self, enabled):
        self.random_storms = bool(enabled)
        await self._save()
        if self.random_storms and self.schedule_enabled:
            self._schedule_random_storm()
        else:
            self._cancel_timer("_storm_start_unsub")
            if self.storm_is_random:
                await self._finish_storm()
        self._notify()

    async def _start_random_storm(self):
        self._storm_start_unsub = None
        maintenance = self.hass.states.get("input_boolean.aquarium_maintenance_active")
        if maintenance and maintenance.state == "on":
            return
        if not (self.random_storms and self.schedule_enabled):
            return
        await self._begin_storm(random.choice(("Thunderstorm", "Lightning")), is_random=True)

    async def _begin_storm(self, effect, is_random=False):
        maintenance = self.hass.states.get("input_boolean.aquarium_maintenance_active")
        if maintenance and maintenance.state == "on":
            self.status = "Maintenance mode · storm suppressed"
            self._notify()
            return
        now = dt_util.now()
        sunrise, _sunset = self._sun_times(now)
        if self._in_blackout(now, sunrise, _sunset):
            self.status = "Blackout active · storm suppressed"
            self._notify()
            if is_random and self.random_storms and self.schedule_enabled:
                self._schedule_random_storm()
            return
        self._cancel_timer("_storm_end_unsub")
        self._cancel_flash_timers()
        self.storm_until = dt_util.now() + timedelta(minutes=4)
        self.storm_effect = effect
        self.storm_is_random = is_random
        self._last_output = None
        await self.async_update(force=True)
        await self._notify_central("Aquarium Storm Started", f"{'Random' if is_random else 'Manual'} aquarium storm started. Fluval effect: {effect}. Duration: 4 minutes.", "normal")
        self._schedule_colorcast_flash()
        self._storm_end_unsub = async_call_later(
            self.hass, 4 * 60,
            lambda _now: self.hass.async_create_task(self._finish_storm()),
        )

    def _schedule_colorcast_flash(self):
        if not self.storm_until or not self._entity_exists(self.cfg.get("colorcast")):
            return
        delay = random.uniform(0.65, 3.1)
        self._flash_unsubs.append(async_call_later(
            self.hass, delay,
            lambda _now: self.hass.async_create_task(self._colorcast_flash()),
        ))

    async def _colorcast_flash(self):
        maintenance = self.hass.states.get("input_boolean.aquarium_maintenance_active")
        if maintenance and maintenance.state == "on":
            return
        if not self.storm_until or dt_util.now() >= self.storm_until:
            return
        entity_id = self.cfg.get("colorcast")
        if self._entity_exists(entity_id):
            color = random.choice(([235, 245, 255], [175, 205, 255], [210, 225, 255]))
            brightness = random.randint(78, 100)
            await self.hass.services.async_call("light", "turn_on", {
                "entity_id": entity_id, "rgb_color": list(color),
                "brightness_pct": brightness,
            }, blocking=True)
            off_delay = random.uniform(0.10, 0.32)
            self._flash_unsubs.append(async_call_later(
                self.hass, off_delay,
                lambda _now: self.hass.async_create_task(self._colorcast_flash_off()),
            ))
        self._schedule_colorcast_flash()

    async def _colorcast_flash_off(self):
        entity_id = self.cfg.get("colorcast")
        if self.storm_until and self._entity_exists(entity_id):
            await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)

    async def _finish_storm(self):
        self._cancel_timer("_storm_end_unsub")
        self._cancel_flash_timers()
        self.storm_until = None
        self.storm_is_random = False
        self._post_storm_glow_until = dt_util.now() + timedelta(seconds=35)
        colorcast = self.cfg.get("colorcast")
        if self._entity_exists(colorcast):
            await self.hass.services.async_call("light", "turn_off", {"entity_id": colorcast}, blocking=True)
        self._last_output = None
        self._last_world_lighting = None
        await self.async_update(force=True)
        await self._notify_central("Aquarium Storm Ended", "Storm effects have ended. Aquarium lighting has returned to the selected world and schedule.", "info")
        if self.random_storms and self.schedule_enabled:
            self._schedule_random_storm()

    async def async_set(self, key, value):
        choices = {
            "world": WORLDS, "weather": WEATHER_OPTIONS,
            "photoperiod": PHOTOPERIOD_OPTIONS, "moonlight": MOONLIGHT_OPTIONS,
            "profile": list(LIGHTING_PROFILES),
        }
        if value not in choices[key]:
            return
        # Selecting a new weather value explicitly cancels any temporary/manual storm.
        # This is essential: changing away from Storm must immediately replace the
        # Thunderstorm effect on the Fluval, not leave it latched indefinitely.
        if key == "weather":
            self._cancel_timer("_storm_end_unsub")
            self._cancel_flash_timers()
            self.storm_until = None
            self.storm_is_random = False
            self._last_output = None
        if key == "profile":
            self._last_channel_values = None
            self._last_world_lighting = None
        if key == "world":
            self._last_channel_values = None
            self._last_world_lighting = None
            self._last_colorcast_signature = None
            self._pending_world_apply = True
        old_value = getattr(self, key)
        setattr(self, key, value)
        linked_moonlight = None
        if key == "weather":
            linked_moonlight = WEATHER_MOONLIGHT_MAP.get(value)
            if linked_moonlight in MOONLIGHT_OPTIONS:
                self.moonlight = linked_moonlight
        await self._save()
        await self.async_update(force=True)
        if key == "weather" and old_value != value and linked_moonlight in MOONLIGHT_OPTIONS:
            self._record_event(f"Weather linked moonlight: {value} → {linked_moonlight}")
        if key in ("world", "profile") and old_value != value:
            label = "World" if key == "world" else "Lighting profile"
            await self._notify_central(f"Aquarium {label} Changed", f"{label} changed from {old_value} to {value}.", "info")

    def _day_hours(self, now):
        if self.photoperiod != "Natural":
            return float(self.photoperiod.split()[0])
        latitude = WORLDS[self.world]["latitude"]
        day = now.timetuple().tm_yday
        declination = math.radians(23.44) * math.sin(2 * math.pi * (284 + day) / 365.0)
        lat = math.radians(latitude)
        cosine = -math.tan(lat) * math.tan(declination)
        if cosine >= 1:
            return 0.0
        if cosine <= -1:
            return 24.0
        return 24.0 * math.acos(cosine) / math.pi

    def _local_weather(self, now):
        if self.weather != "Local cycle":
            return self.weather
        # Repeatable local weather cycle; it never reads Home Assistant weather entities.
        slot = now.hour // 4
        day = now.timetuple().tm_yday
        cycle = ["Clear", "Partly cloudy", "Cloudy", "Rain", "Partly cloudy", "Clear"]
        if day % 6 == 0 and slot == 3:
            return "Storm"
        return cycle[(day + slot) % len(cycle)]

    def _sun_times(self, now):
        """Resolve today's sunrise/sunset from HA sun data or configured local times."""
        base = now.replace(hour=0, minute=0, second=0, microsecond=0)
        if self.schedule_mode == "Actual Sun":
            state = self.hass.states.get("sun.sun")
            attrs = state.attributes if state else {}
            try:
                rising = dt_util.as_local(datetime.fromisoformat(attrs["next_rising"]))
                setting = dt_util.as_local(datetime.fromisoformat(attrs["next_setting"]))
                # HA exposes the next event. Reconstruct the event already passed today.
                if rising.date() == now.date() and setting.date() == now.date():
                    sunrise, sunset = rising, setting
                elif rising.date() == now.date() and setting.date() > now.date():
                    sunrise, sunset = rising, setting - timedelta(days=1)
                elif setting.date() == now.date() and rising.date() > now.date():
                    sunrise, sunset = rising - timedelta(days=1), setting
                else:
                    sunrise = rising if rising.date() == now.date() else rising - timedelta(days=1)
                    sunset = setting if setting.date() == now.date() else setting - timedelta(days=1)
            except (KeyError, TypeError, ValueError):
                sunrise = base.replace(hour=9)
                sunset = base.replace(hour=19)
        elif self.schedule_mode == "Date & Time Override" and self.schedule_datetime.date() == now.date():
            sunrise = self.schedule_datetime
            sunset = sunrise + timedelta(hours=10)
        else:
            sunrise = base.replace(hour=self.sunrise_time.hour, minute=self.sunrise_time.minute)
            sunset = base.replace(hour=self.sunset_time.hour, minute=self.sunset_time.minute)
        return sunrise + timedelta(minutes=self.sunrise_offset), sunset + timedelta(minutes=self.sunset_offset)

    async def async_set_schedule_mode(self, mode):
        if mode not in ("Actual Sun", "Daily Times", "Date & Time Override"):
            return
        self.schedule_mode = mode
        await self._save()
        await self.async_update(force=True)

    async def async_set_schedule_time(self, key, value):
        if key == "sunrise": self.sunrise_time = value
        elif key == "sunset": self.sunset_time = value
        await self._save(); await self.async_update(force=True)

    async def async_set_schedule_datetime(self, value):
        self.schedule_datetime = dt_util.as_local(value)
        await self._save(); await self.async_update(force=True)

    async def async_set_rotation(self, key, enabled):
        if key not in self.rotation_enabled: return
        self.rotation_enabled[key] = bool(enabled)
        await self._save(); self._notify()

    def phase_transition_status(self, now=None):
        """Expose the active phase segment and its progress for Tank Status."""
        now = now or dt_util.now()
        sunrise, sunset = self._sun_times(now)
        dawn_start = sunrise - timedelta(minutes=self.dawn_ramp_minutes)
        midday_start = sunrise + timedelta(minutes=self.sunrise_to_midday_minutes)
        sunset_start = sunset - timedelta(minutes=self.midday_to_sunset_minutes)
        moon_start = sunset + timedelta(minutes=self.sunset_to_moon_minutes)
        if self.phase == "Sunrise" and now < sunrise:
            start, end, label = dawn_start, sunrise, "Blackout → Sunrise"
        elif self.phase == "Sunrise":
            start, end, label = sunrise, midday_start, "Sunrise → Midday"
        elif self.phase == "Midday":
            start, end, label = midday_start, sunset_start, "Midday → Sunset"
        elif self.phase == "Sunset":
            start, end, label = sunset_start, moon_start, "Sunset → Moonlight"
        elif self.phase == "Early Night":
            start, end, label = moon_start, self._blackout_fade_start(now), "Early Night moonlight hold"
        elif self.phase == "Late Night":
            start = self._blackout_fade_start(now)
            end = self._blackout_cutoff(now)
            label = "Late Night → Blackout fade"
        elif self.phase == "Blackout":
            start = self._blackout_cutoff(now)
            if start > now:
                start -= timedelta(days=1)
            end = sunrise - timedelta(minutes=self.dawn_ramp_minutes)
            if end <= start:
                end += timedelta(days=1)
            label = "Blackout → Sunrise"
        else:
            return {"phase": self.phase, "label": "Manual control", "progress_percent": None, "ends_at": None}
        duration = max(1.0, (end - start).total_seconds())
        progress = max(0.0, min(100.0, (now - start).total_seconds() / duration * 100.0))
        is_hold = label == "Early Night moonlight hold"
        transition_active = not is_hold and self.phase != "Blackout" and start <= now < end
        remaining_minutes = max(0, math.ceil((end - now).total_seconds() / 60.0))
        return {"phase": self.phase, "label": label, "started_at": start.isoformat(),
                "ends_at": end.isoformat(), "progress_percent": round(progress, 1),
                "transition_active": transition_active, "phase_hold_active": is_hold,
                "transition_remaining_minutes": remaining_minutes if transition_active else 0,
                "hold_remaining_minutes": remaining_minutes if is_hold else 0}

    def _schedule_phase(self, now, sunrise, sunset):
        """Resolve the six phases using independent cinematic transition durations."""
        if not self.schedule_enabled:
            return "Manual"
        dawn_start = sunrise - timedelta(minutes=self.dawn_ramp_minutes)
        midday_start = sunrise + timedelta(minutes=self.sunrise_to_midday_minutes)
        sunset_start = sunset - timedelta(minutes=self.midday_to_sunset_minutes)
        moon_start = sunset + timedelta(minutes=self.sunset_to_moon_minutes)
        if self._in_blackout(now, sunrise, sunset):
            return "Blackout"
        if now < midday_start:
            return "Sunrise"
        if now < sunset_start:
            return "Midday"
        if now < moon_start:
            return "Sunset"
        blackout_fade_start = self._blackout_fade_start(now)
        # Early Night holds the selected moonlight color. Late Night is the
        # configured moonlight-to-blackout fade, ending exactly at blackout.
        if now < blackout_fade_start:
            return "Early Night"
        return "Late Night"

    def _blackout_cutoff(self, now):
        cutoff = now.replace(hour=self.moon_off_time.hour, minute=self.moon_off_time.minute, second=0, microsecond=0)
        sunrise, _sunset = self._sun_times(now)
        dawn_start = sunrise - timedelta(minutes=self.dawn_ramp_minutes)
        # Before dawn, the current blackout began at today's cutoff; after dawn,
        # the next blackout cutoff is tomorrow.
        if now.time() < dawn_start.time():
            return cutoff if cutoff.time() <= dawn_start.time() else cutoff - timedelta(days=1)
        return cutoff + timedelta(days=1) if cutoff.time() <= dawn_start.time() else cutoff

    def _blackout_fade_start(self, now):
        return self._blackout_cutoff(now) - timedelta(minutes=self.moon_fade_minutes)

    def _in_blackout(self, now, sunrise, sunset):
        """Hard blackout from configured cutoff until the next dawn ramp begins."""
        dawn_start = sunrise - timedelta(minutes=self.dawn_ramp_minutes)
        current = now.time()
        cutoff = self.moon_off_time
        if cutoff <= dawn_start.time():
            return cutoff <= current < dawn_start.time()
        return current >= cutoff or current < dawn_start.time()

    def _scheduled_levels(self, now, sunrise, sunset):
        """Interpolate fixture levels through the full cinematic six-phase cycle."""
        profile = LIGHTING_PROFILES[self.profile]
        dawn, day, dusk_base, moon = profile["sunrise"], profile["midday"], profile["sunset"], profile["moon"]
        # Fluval is a daytime/sunset fixture, not a moonlight fixture. Its
        # sunset curve ends at true zero; moonlight is supplied by Glowrium
        # and ColorCast. Keeping Fluval's moon tuple non-zero caused residual
        # green output during Early/Late Night.
        moon = (0, 0, 0, 0)
        sunset_levels = (max(0, round(dusk_base[0] * .30)), min(100, round(dusk_base[1] * 1.65)),
                         max(0, round(dusk_base[2] * .55)), max(0, round(dusk_base[3] * .20)))
        dawn_start = sunrise - timedelta(minutes=self.dawn_ramp_minutes)
        midday_start = sunrise + timedelta(minutes=self.sunrise_to_midday_minutes)
        sunset_start = sunset - timedelta(minutes=self.midday_to_sunset_minutes)
        moon_start = sunset + timedelta(minutes=self.sunset_to_moon_minutes)
        blackout_cutoff = self._blackout_cutoff(now)
        blackout_fade_start = blackout_cutoff - timedelta(minutes=self.moon_fade_minutes)

        def blend(a, b, fraction):
            f = max(0.0, min(1.0, fraction))
            return tuple(round(x + (y-x)*f) for x, y in zip(a, b))
        def progress(start, end):
            return (now-start).total_seconds()/max(1.0,(end-start).total_seconds())

        if self._in_blackout(now, sunrise, sunset):
            return (0, 0, 0, 0)
        if now < sunrise:
            return blend((0,0,0,0), dawn, progress(dawn_start, sunrise))
        if now < midday_start:
            return blend(dawn, day, progress(sunrise, midday_start))
        if now < sunset_start:
            return day
        if now < sunset:
            return blend(day, sunset_levels, progress(sunset_start, sunset))
        if now < moon_start:
            return blend(sunset_levels, moon, progress(sunset, moon_start))
        if now < blackout_fade_start:
            return moon
        return blend(moon, (0,0,0,0), progress(blackout_fade_start, blackout_cutoff))

    async def _apply_profile_channels(self, values):
        # Never write RGBW channels while a native Fluval effect is active.
        if self.active_effect != "Off":
            return
        world_factors = WORLD_LIGHTING.get(self.world, WORLD_LIGHTING["Caribbean Lagoon"])["fluval"]
        scale = (self.global_intensity / 100.0) * MOOD_INTENSITY.get(self.mood, 1.0) * DIRECTOR_INTENSITY.get(self.director, 1.0)
        values = tuple(max(0, min(100, round(value * factor * scale))) for value, factor in zip(values, world_factors))
        if self._last_channel_values is not None:
            # Avoid needless BLE writes for tiny rounding changes, but never
            # suppress an explicit transition to zero (notably green 1 -> 0).
            close_enough = all(abs(a-b) < 2 for a,b in zip(values, self._last_channel_values))
            zeroing_channel = any(target == 0 and previous != 0 for target, previous in zip(values, self._last_channel_values))
            if close_enough and not zeroing_channel:
                return
        for channel, value in zip(("white", "red", "green", "blue"), values):
            entity_id = f"number.aquarium_fluval_{channel}"
            if self._entity_exists(entity_id):
                try:
                    await self.hass.services.async_call("number", "set_value", {
                        "entity_id": entity_id, "value": value,
                    }, blocking=True)
                except Exception as err:
                    # BLE availability is owned by the Fluval integration. Keep the
                    # aquarium controller alive and retry on a later scheduled tick.
                    _LOGGER.warning("Fluval channel update deferred; device is unavailable (%s)", err)
                    self._last_channel_values = None
                    return
        self._last_channel_values = values

    async def async_set_schedule(self, enabled):
        self.schedule_enabled = bool(enabled)
        await self._save()
        if self.schedule_enabled and self.random_storms:
            self._schedule_random_storm()
        else:
            self._cancel_timer("_storm_start_unsub")
            if self.storm_is_random:
                await self._finish_storm()
        await self.async_update(force=True)

    async def async_set_transition(self, minutes):
        self.transition_minutes = max(1, min(180, int(minutes)))
        await self._save()
        await self.async_update(force=True)

    async def async_set_offset(self, key, minutes):
        value = max(-180, min(180, int(minutes)))
        if key == "sunrise":
            self.sunrise_offset = value
        elif key == "sunset":
            self.sunset_offset = value
        elif key == "moon_fade":
            self.moon_fade_minutes = max(5, min(180, int(minutes)))
        await self._save()
        await self.async_update(force=True)

    async def async_set_moon_off_time(self, value):
        self.moon_off_time = value
        await self._save()
        await self.async_update(force=True)

    def _moon_fade_factor(self, now):
        cutoff = self._blackout_cutoff(now)
        start = cutoff - timedelta(minutes=self.moon_fade_minutes)
        if now <= start: return 1.0
        return max(0.0, min(1.0, (cutoff - now).total_seconds() / max(1, self.moon_fade_minutes * 60)))

    def _entity_exists(self, entity_id):
        return bool(entity_id and self.hass.states.get(entity_id))

    async def _fluval_effect(self, effect):
        entity_id = self.cfg.get("fluval_master")
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in ("unknown", "unavailable"):
            self.status = "Fluval waiting for device"
            _LOGGER.debug("Fluval effect %s deferred; master light is not ready", effect)
            return
        attrs = state.attributes
        supported = attrs.get("effect_list") or []
        # Fluval integrations may expose different capitalization. Resolve to the
        # exact label reported by the device (the user's fixture reports "off").
        requested = "Lightning" if effect == "Lighting" else effect
        actual = next((item for item in supported if str(item).casefold() == requested.casefold()), None)
        if actual is None:
            self.status = f"Fluval effect unavailable: {requested}"
            _LOGGER.warning("Tank Lighting: Fluval does not report effect %s (available: %s)", requested, supported)
            return
        # Important: effect-only call. Never include RGB, brightness, or color.
        try:
            await self.hass.services.async_call("light", "turn_on", {
                "entity_id": entity_id, "effect": actual,
            }, blocking=True)
            self.active_effect = "Off" if requested.casefold() == "off" else actual
        except Exception as err:
            self.status = "Fluval device not ready; retrying"
            _LOGGER.warning("Fluval effect %s deferred; device call failed (%s)", requested, err)

    async def _set_light_level(self, entity_id, brightness):
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in ("unknown", "unavailable"):
            _LOGGER.debug("Glowrium channel %s is not ready; output will be retried", entity_id)
            return False
        tr = 4 if getattr(self, "_pending_world_apply", False) else 60
        try:
            if brightness <= 0:
                await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id, "transition": tr}, blocking=True)
            else:
                await self.hass.services.async_call("light", "turn_on", {
                    "entity_id": entity_id, "brightness_pct": brightness, "transition": tr,
                }, blocking=True)
            return True
        except Exception as err:
            _LOGGER.warning("Glowrium channel %s update deferred; will retry on next controller tick (%s)", entity_id, err)
            return False

    async def _glowrium_world_output(self, phase_level=1.0):
        """Apply the selected world's six-channel spectrum at profile intensity."""
        profile_intensity = GLOWRIUM_PROFILE_INTENSITY.get(self.profile, 0)
        if profile_intensity <= 0:
            await self._glowrium_output_off()
            return
        channels = ("glowrium_white", "glowrium_blue", "glowrium_cyan", "glowrium_red", "glowrium_violet", "glowrium_uva")
        world_levels = WORLD_LIGHTING.get(self.world, WORLD_LIGHTING["Caribbean Lagoon"])["glowrium"]
        scale = (profile_intensity / 100.0) * max(0.0, min(1.0, phase_level)) * (self.global_intensity / 100.0) * MOOD_INTENSITY.get(self.mood, 1.0) * DIRECTOR_INTENSITY.get(self.director, 1.0)
        phase_shape = {
            "Sunrise": (0.58, 1.28, 0.88, 0.62, 0.72, 0.18),
            "Midday": (1.00, 1.00, 1.00, 1.00, 1.00, 0.35),
            "Sunset": (0.28, 1.55, 0.72, 0.30, 0.62, 0.08),
        }.get(self.phase, (1.0, 1.0, 1.0, 1.0, 1.0, 0.0))
        # Dynamic 6-channel spectral shaping driven by Atmosphere and Mood.
        ch_bias = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0]  # white, blue, cyan, red, violet, uva
        if self.atmosphere in ("Golden Hour", "Candlelit") or self.mood in ("Warm", "Cozy", "Romantic"):
            ch_bias = [1.05, 0.78, 0.82, 1.38, 0.85, 0.75]
        elif self.atmosphere in ("Aurora Atmosphere", "Alien Atmosphere", "Celestial") or self.mood in ("Alien", "Sci-Fi", "Futuristic"):
            ch_bias = [0.72, 1.15, 1.38, 0.80, 1.42, 1.25]
        elif self.atmosphere in ("Deep Shadow", "Depth Shift", "Twilight") or self.mood in ("Deep Ocean", "Midnight Calm", "Dark", "Mysterious"):
            ch_bias = [0.68, 1.32, 1.12, 0.65, 1.24, 1.10]
        elif self.atmosphere in ("God Rays", "Sun Breaks", "Volumetric Rays", "Caustics"):
            ch_bias = [1.18, 1.05, 1.22, 0.95, 1.00, 1.00]
        elif self.mood in ("Vibrant", "Playful", "Energetic") or self.director in ("Vibrant", "Color Artist"):
            ch_bias = [0.95, 1.12, 1.24, 1.24, 1.22, 1.10]
        base_levels = {}
        for key, level, tint, bias in zip(channels, world_levels, phase_shape, ch_bias):
            pct = max(0, min(100, round(level * scale * tint * bias)))
            base_levels[key] = pct
            await self._set_light_level(self.cfg.get(key), pct)
        self._glowrium_base_levels = base_levels

    async def _glowrium_day_output(self, now, sunrise, sunset):
        """Apply a phase-specific world spectrum with independent dawn/dusk timing."""
        dawn_start = sunrise - timedelta(minutes=self.dawn_ramp_minutes)
        midday_start = sunrise + timedelta(minutes=self.sunrise_to_midday_minutes)
        sunset_start = sunset - timedelta(minutes=self.midday_to_sunset_minutes)
        moon_start = sunset + timedelta(minutes=self.sunset_to_moon_minutes)
        if self._in_blackout(now, sunrise, sunset) or now < dawn_start:
            await self._glowrium_output_off(); return
        if now < sunrise:
            level = .45 * max(0.0, min(1.0, (now-dawn_start).total_seconds()/max(1.0,(sunrise-dawn_start).total_seconds())))
        elif now < midday_start:
            level = .50 + .50 * max(0.0, min(1.0, (now-sunrise).total_seconds()/max(1.0,(midday_start-sunrise).total_seconds())))
        elif now < sunset_start:
            level = 1.0
        elif now < sunset:
            level = 1.0 - .35 * max(0.0, min(1.0, (now-sunset_start).total_seconds()/max(1.0,(sunset-sunset_start).total_seconds())))
        elif now < moon_start:
            level = .65 - .50 * max(0.0, min(1.0, (now-sunset).total_seconds()/max(1.0,(moon_start-sunset).total_seconds())))
        else:
            level = .15 * self._moon_fade_factor(now)
        await self._glowrium_world_output(level)

    async def _world_colorcast_output(self, now, sunrise, sunset, storm=False):
        """Keep ColorCast visibly tied to the world, including at night."""
        entity_id = self.cfg.get("colorcast")
        if not self._entity_exists(entity_id) or storm:
            return
        if self.profile in ("Fluval Only", "Glowrium Only", "Fluval + Glowrium"):
            signature = (self.profile, "colorcast-disabled")
            self._colorcast_target_rgb = None
            self._colorcast_base_brightness = 0
            self._colorcast_target_brightness = 0
            self._colorcast_output_owner = f"{self.profile} (ColorCast off)"
            if signature != self._last_colorcast_signature:
                await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)
                self._last_colorcast_signature = signature
            return
        if self._in_blackout(now, sunrise, sunset):
            signature = (self.world, "blackout")
            self._colorcast_target_rgb = None
            self._colorcast_target_brightness = 0
            self._colorcast_output_owner = "Blackout"
            if signature != self._last_colorcast_signature:
                await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)
                self._last_colorcast_signature = signature
            return
        if self.event != "Off":
            return
        if self.phase in ("Early Night", "Late Night") and self.moonlight != "Off":
            color = MOONLIGHT_RGB.get(self.moonlight) or WORLD_LIGHTING.get(self.world, WORLD_LIGHTING["Caribbean Lagoon"])["colorcast"]
            brightness = round(14 * MOONLIGHT_INTENSITY.get(self.moonlight, 0.10) * self._moon_fade_factor(now))
        elif self.phase in ("Early Night", "Late Night"):
            color = WORLD_LIGHTING.get(self.world, WORLD_LIGHTING["Caribbean Lagoon"])["colorcast"]
            brightness = round(8 * MOONLIGHT_INTENSITY.get(self.moonlight, 0.10) * self._moon_fade_factor(now))
        else:
            dawn_start = sunrise - timedelta(minutes=self.dawn_ramp_minutes)
            midday_start = sunrise + timedelta(minutes=self.sunrise_to_midday_minutes)
            sunset_start = sunset - timedelta(minutes=self.midday_to_sunset_minutes)
            moon_start = sunset + timedelta(minutes=self.sunset_to_moon_minutes)
            if now < midday_start:
                phase_level = .90 * max(0.0, min(1.0, (now-dawn_start).total_seconds()/max(1.0,(midday_start-dawn_start).total_seconds())))
            elif now < sunset_start:
                phase_level = .90
            else:
                f = max(0.0, min(1.0, (now-sunset_start).total_seconds()/max(1.0,(moon_start-sunset_start).total_seconds())))
                phase_level = .90 - .65 * f
            world = WORLD_LIGHTING.get(self.world, WORLD_LIGHTING["Caribbean Lagoon"])
            season_colors = {"Spring": (115, 225, 145), "Summer": (255, 190, 75),
                "Autumn": (220, 95, 35), "Winter": (115, 185, 255),
                "Halloween": (255, 75, 0), "Christmas": (30, 190, 85),
                "Valentine's Day": (245, 65, 145), "New Year": (175, 190, 255),
                "Fourth of July": (215, 45, 55), "Earth Day": (45, 175, 90)}
            color = (season_colors.get(self.season) if self.season != "Off" else None) or (self.custom_rgb if self.spectrum_preset != "World palette" else world["colorcast"])
            atmosphere_scale = {"Natural": 1.0, "God Rays": 1.0, "Caustics": 1.0,
                "Water Haze": .72, "Depth Shift": .62, "Surface Ripple": .92,
                "Cloud Shadows": .68, "Sun Breaks": 1.0, "Foggy Morning": .55,
                "Golden Hour": .9, "Twilight": .62, "Underwater Particles": .82}.get(self.atmosphere, 1.0)
            # Warmth nudges red/blue; saturation blends toward neutral.
            r, g, b = color
            warmth = self.warmth / 100.0
            r = max(0, min(255, round(r + 45 * warmth)))
            b = max(0, min(255, round(b - 45 * warmth)))
            gray = round((r + g + b) / 3)
            sat = self.saturation / 100.0
            color = tuple(max(0, min(255, round(gray + (v - gray) * sat))) for v in (r, g, b))
            if self.phase == "Sunset":
                color = (min(255, round(color[0] * 1.18)), round(color[1] * .72), round(color[2] * .42))
            # Palette-locked micro-hue drift for color/aurora animations (RGB-only safe for Tuya ColorCast).
            if self.motion_mode != "Off" and self.animation in (
                "Color Drift", "Rolling Gradient", "Color Morph", "Prism Rotation",
                "Spectrum Sweep", "Aurora Flow", "Bioluminescent Wave"
            ):
                drift = (math.sin(now.timestamp() / 90.0) + 1.0) / 2.0
                cr, cg, cb = color
                # Shift gently toward a harmonious reef/horizon secondary tone without leaving the palette.
                alt = (max(0, min(255, round(cr * 0.85 + cb * 0.22))),
                       max(0, min(255, round(cg * 0.90 + cr * 0.14))),
                       max(0, min(255, round(cb * 0.88 + cg * 0.20))))
                mix = 0.28 * drift
                color = (round(cr + (alt[0] - cr) * mix), round(cg + (alt[1] - cg) * mix), round(cb + (alt[2] - cb) * mix))
            if self._post_storm_glow_until and now < self._post_storm_glow_until:
                # Brief warm post-storm clearing glow before settling back into the World palette.
                color = (min(255, round(color[0] * 0.65 + 255 * 0.35)),
                         min(255, round(color[1] * 0.65 + 185 * 0.35)),
                         min(255, round(color[2] * 0.65 + 95 * 0.35)))
            brightness = 0 if phase_level <= 0 else max(1, min(100, round(world["accent"] * phase_level * self.global_intensity / 100 * MOOD_INTENSITY.get(self.mood, 1.0) * DIRECTOR_INTENSITY.get(self.director, 1.0) * atmosphere_scale * self.atmosphere_intensity / 100)))
        if brightness <= 0:
            self._colorcast_target_rgb = None
            self._colorcast_base_brightness = 0
            self._colorcast_target_brightness = 0
            self._colorcast_output_owner = "Day Program fade to blackout"
            await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)
            self._last_colorcast_signature = (self.world, "moon-fade-complete")
            return
        signature = (self.world, tuple(color), brightness, self.phase, self.moonlight)
        self._colorcast_target_rgb = tuple(color)
        self._colorcast_base_brightness = brightness
        self._colorcast_target_brightness = brightness
        self._colorcast_output_owner = "Day Program"
        if signature == self._last_colorcast_signature:
            live = self.hass.states.get(entity_id)
            live_attrs = live.attributes if live else {}
            live_rgb = live_attrs.get("rgb_color")
            live_brightness = live_attrs.get("brightness")
            expected_brightness = round(brightness * 255 / 100)
            # HS-mode lights commonly report RGB with value normalized to 255,
            # while the requested RGB tuple may have a lower maximum. Compare
            # chromaticity, not absolute channel magnitude (brightness is checked
            # independently below).
            def normalized_rgb(rgb):
                if rgb is None or len(rgb) < 3:
                    return None
                values = [max(0, min(255, int(round(float(v))))) for v in rgb[:3]]
                peak = max(values)
                return [round(v * 255 / peak) for v in values] if peak else [0, 0, 0]
            live_normalized = normalized_rgb(live_rgb)
            target_normalized = normalized_rgb(color)
            color_matches = (live_normalized is not None and target_normalized is not None
                             and all(abs(live_normalized[i] - target_normalized[i]) <= 3 for i in range(3)))
            brightness_matches = live_brightness is not None and abs(int(live_brightness) - expected_brightness) <= 8
            if color_matches and brightness_matches:
                return
        await self.hass.services.async_call("light", "turn_on", {
            "entity_id": entity_id, "rgb_color": list(color), "brightness_pct": brightness,
        }, blocking=True)
        self._last_colorcast_signature = signature

    async def _glowrium_output_off(self):
        for key in ("glowrium_white", "glowrium_blue", "glowrium_cyan", "glowrium_red", "glowrium_violet", "glowrium_uva"):
            entity_id = self.cfg.get(key)
            if self._entity_exists(entity_id):
                await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)

    async def _moonlight_output(self):
        """Low-level selected-color moonlight on Glowrium; ColorCast uses same RGB."""
        profile_intensity = GLOWRIUM_PROFILE_INTENSITY.get(self.profile, 0)
        if profile_intensity <= 0 or self.moonlight == "Off":
            await self._glowrium_output_off()
            return
        rgb = MOONLIGHT_RGB.get(self.moonlight)
        if not rgb:
            await self._glowrium_output_off()
            return
        red, green, blue = rgb
        custom_moon_recipes = {
            "Cave Shaft": {"glowrium_white": 12, "glowrium_blue": 8, "glowrium_cyan": 16, "glowrium_red": 0, "glowrium_violet": 6, "glowrium_uva": 0},
            "Moonbeam Shaft": {"glowrium_white": 14, "glowrium_blue": 14, "glowrium_cyan": 12, "glowrium_red": 0, "glowrium_violet": 4, "glowrium_uva": 0},
            "Cenote Beam": {"glowrium_white": 6, "glowrium_blue": 12, "glowrium_cyan": 22, "glowrium_red": 0, "glowrium_violet": 4, "glowrium_uva": 0},
            "Bioluminescent Tide": {"glowrium_white": 2, "glowrium_blue": 18, "glowrium_cyan": 24, "glowrium_red": 0, "glowrium_violet": 10, "glowrium_uva": 2},
            "Coral Ghost": {"glowrium_white": 1, "glowrium_blue": 12, "glowrium_cyan": 6, "glowrium_red": 0, "glowrium_violet": 20, "glowrium_uva": 8},
            "Lunar Eclipse": {"glowrium_white": 1, "glowrium_blue": 4, "glowrium_cyan": 2, "glowrium_red": 16, "glowrium_violet": 8, "glowrium_uva": 0},
            "Volcanic Vent": {"glowrium_white": 0, "glowrium_blue": 2, "glowrium_cyan": 0, "glowrium_red": 18, "glowrium_violet": 6, "glowrium_uva": 0},
            "Midnight Lagoon": {"glowrium_white": 3, "glowrium_blue": 16, "glowrium_cyan": 18, "glowrium_red": 0, "glowrium_violet": 5, "glowrium_uva": 0},
        }
        if self.moonlight in custom_moon_recipes:
            channel_levels = custom_moon_recipes[self.moonlight]
        else:
            # Convert the chosen hue into conservative per-emitter levels. UVA stays off.
            channel_levels = {
                "glowrium_white": round(min(red, green, blue) / 255 * 8),
                "glowrium_blue": round(blue / 255 * 22),
                "glowrium_cyan": round(min(green, blue) / 255 * 18),
                "glowrium_red": round(red / 255 * 18),
                "glowrium_violet": round(min(red, blue) / 255 * 18),
                "glowrium_uva": 0,
            }
        lunar_scale = MOONLIGHT_INTENSITY.get(self.moonlight, 0.10)
        moon_state = self.hass.states.get("sensor.moon_astro_calendar_event")
        if moon_state and moon_state.state not in ("unknown", "unavailable", "none", ""):
            ms = moon_state.state.lower()
            if "full" in ms:
                lunar_scale *= 1.25
            elif "new" in ms:
                lunar_scale *= 0.65
            elif "gibbous" in ms:
                lunar_scale *= 1.10
        now = dt_util.now()
        _sunrise, sunset = self._sun_times(now)
        rise_start = sunset
        rise_end = sunset + timedelta(minutes=self.sunset_to_moon_minutes)
        rise_fraction = max(0.0, min(1.0, (now - rise_start).total_seconds() / max(1.0, (rise_end - rise_start).total_seconds())))
        # Moonlight eases in after the distinct sunset look, then eases out again
        # using the configured moon-off fade before the hard blackout cutoff.
        scale = min(1.0, profile_intensity / 45.0) * 0.65 * lunar_scale * rise_fraction * self._moon_fade_factor(now)
        for key, level in channel_levels.items():
            await self._set_light_level(self.cfg.get(key), round(level * scale))

    async def async_set_scene(self, scene):
        """Apply a coordinated scene preset while leaving its component selectors editable."""
        if scene not in SCENE_PRESETS:
            return
        preset = SCENE_PRESETS[scene]
        self.scene = scene
        self.world = preset["world"] if preset["world"] in WORLDS else self.world
        self.weather = preset["weather"] if preset["weather"] in WEATHER_OPTIONS else self.weather
        linked_moonlight = WEATHER_MOONLIGHT_MAP.get(self.weather)
        if linked_moonlight in MOONLIGHT_OPTIONS:
            self.moonlight = linked_moonlight
        self.atmosphere = preset["atmosphere"] if preset["atmosphere"] in ATMOSPHERE_OPTIONS else self.atmosphere
        self.mood = preset["mood"] if preset["mood"] in MOOD_OPTIONS else self.mood
        motion_mode = preset.get("motion_mode")
        animation = preset.get("animation")
        if motion_mode in MOTION_MODE_OPTIONS: self.motion_mode = motion_mode
        if animation in ANIMATION_OPTIONS: self.animation = animation
        spectrum = preset.get("spectrum_preset")
        if spectrum in SPECTRUM_PRESETS:
            self.spectrum_preset = spectrum
            self.custom_rgb = SPECTRUM_PRESETS[spectrum]
        self._pending_world_apply = True
        self._last_output = self._last_channel_values = self._last_world_lighting = self._last_colorcast_signature = None
        # When a Day Program is selected in Auto, keep its scene as the master recipe.
        # Advanced selectors remain editable, but timed rotations cannot replace it.
        self._record_event(f"Day Program applied: {scene}" if self.schedule_enabled else f"Manual scene recipe applied: {scene}")
        await self._save()
        await self.async_update(force=True)

    async def async_set_motion(self, key, value):
        if key == "motion_mode" and value in MOTION_MODE_OPTIONS:
            self.motion_mode = value
        elif key == "animation" and value in ANIMATION_OPTIONS:
            self.animation = value
        else:
            return
        await self._save()
        self._notify()

    async def async_set_motion_number(self, key, value):
        if key not in ("motion_intensity", "motion_speed"):
            return
        minimum = 1 if key == "motion_speed" else 0
        setattr(self, key, max(minimum, min(100, int(value))))
        await self._save()
        self._notify()

    async def _motion_update(self, _now):
        """Animate the Tuya RGB-only ColorCast smoothly and add gentle Glowrium overhead
        caustic breathing on a safe cadence. Bluetooth fixtures (Fluval Aquasky 2, Govee,
        Flux) are never polled here to prevent BLE queue congestion."""
        maintenance = self.hass.states.get("input_boolean.aquarium_maintenance_active")
        if maintenance and maintenance.state == "on":
            return
        if not self.schedule_enabled:
            return
        if self.motion_mode == "Off" or self.motion_intensity <= 0 or self.atmosphere_intensity <= 0:
            return
        if self.profile in ("Fluval Only", "Glowrium Only", "Fluval + Glowrium"):
            return
        now = dt_util.now()
        sunrise, sunset = self._sun_times(now)
        if self._in_blackout(now, sunrise, sunset) or self.storm_until or self.event != "Off":
            return
        if self.phase in ("Early Night", "Late Night") and self.moonlight == "Off":
            return
        self._motion_tick += 1
        mode_scale = {"Subtle": .22, "Natural": .45, "Cinematic": .72, "Dynamic": 1.0, "Custom": 1.0}.get(self.motion_mode, 0)
        intensity = (self.motion_intensity / 100.0) * mode_scale
        phase_speed_cap = 35 if self.phase == "Sunrise" else (25 if self.phase == "Sunset" else (12 if self.phase in ("Early Night", "Late Night") else 60))
        effective_speed = min(self.motion_speed, phase_speed_cap)
        speed = .08 + (effective_speed / 100.0) * .22
        phase = self._motion_tick * speed
        wave = (math.sin(phase) + 1) / 2
        secondary = (math.sin(phase * .63 + 1.7) + 1) / 2
        tertiary = (math.sin(phase * 1.47 + 0.8) + 1) / 2

        style = self.animation
        if style == "Scene Motion":
            style = SCENE_PRESETS.get(self.scene, {}).get("animation", "Water Shimmer")

        if style in ("Water Shimmer", "Caustic Ripple", "Wave Sweep", "Current Drift", "Sunlight Breakthrough", "Cave Shimmer", "Tidal Surge", "Scene Motion"):
            # Dual-frequency water-surface interference with soft specular crests
            caustic = (0.62 * wave + 0.38 * secondary) ** 0.85
            brightness_factor = 1.0 - .26 * intensity + (.38 * intensity * caustic)
        elif style in ("Color Drift", "Rolling Gradient", "Color Morph", "Prism Rotation", "Spectrum Sweep"):
            # Smooth rolling swell paired with _world_colorcast_output micro-hue drift
            roll = 0.55 * wave + 0.45 * secondary
            brightness_factor = .80 + .28 * intensity * roll
        elif style in ("Breathing Glow", "Soft Pulse", "Deep Glow", "Mist Drift"):
            # Asymmetric inhale/exhale organic breathing curve
            breath = wave ** 1.5
            brightness_factor = .70 + .46 * intensity * breath
        elif style in ("Starlight Twinkle", "Firefly Glow", "Bioluminescent Wave", "Aurora Flow", "Cosmic Drift"):
            # Calm baseline with occasional organic bioluminescent swells
            twinkle = 0.35 * wave + 0.65 * (tertiary ** 2)
            brightness_factor = .74 + .44 * intensity * twinkle
        else:
            brightness_factor = 1.0

        # Subtle presence shimmer when someone enters the bonus room (5-minute cooldown)
        presence = self.hass.states.get("binary_sensor.bonus_room_motion")
        if (
            presence and presence.state == "on"
            and self.phase not in ("Early Night", "Late Night")
            and (self._last_presence_shimmer_at is None or (now - self._last_presence_shimmer_at).total_seconds() >= 300)
        ):
            self._last_presence_shimmer_at = now
        if self._last_presence_shimmer_at and (now - self._last_presence_shimmer_at).total_seconds() <= 15:
            brightness_factor *= 1.08

        # Use immutable Day Program baseline so repeated motion ticks never ratchet/drift brightness
        baseline = self._colorcast_base_brightness if self._colorcast_base_brightness is not None else getattr(self, "_colorcast_target_brightness", None)
        if baseline is None:
            return
        phase_cap = (5 if self.phase == "Late Night" else 8) if self.phase in ("Early Night", "Late Night") else (45 if self.phase == "Sunrise" else (55 if self.phase == "Sunset" else 100))
        brightness = max(1, min(phase_cap, round(baseline * brightness_factor)))

        # Tuya RGB-only rate-limit guard: only send when brightness shifts >= 2% or 25s elapsed
        entity = self.cfg.get("colorcast")
        should_send_cc = (
            self._last_motion_sent_brightness is None
            or abs(brightness - self._last_motion_sent_brightness) >= 2
            or self._last_motion_sent_at is None
            or (now - self._last_motion_sent_at).total_seconds() >= 25
        )
        if self._entity_exists(entity) and should_send_cc:
            self._colorcast_target_brightness = brightness
            self._colorcast_output_owner = "Day Program animation (brightness only)"
            self._last_motion_sent_brightness = brightness
            self._last_motion_sent_at = now
            await self.hass.services.async_call(
                "light", "turn_on",
                {"entity_id": entity, "brightness_pct": brightness, "transition": 6},
                blocking=True,
            )

        # Gentle Glowrium overhead caustic breathing (every 30s, Wi-Fi safe, never touches BLE Fluval)
        if (
            self.phase not in ("Early Night", "Late Night")
            and self._glowrium_entities_ready()
            and (self._last_glowrium_motion_at is None or (now - self._last_glowrium_motion_at).total_seconds() >= 28)
        ):
            self._last_glowrium_motion_at = now
            weather = self._local_weather(now)
            cloud_weather = weather in ("Partly cloudy", "Cloudy", "Wind", "Gusty Wind", "Drizzle", "Passing Storm") or self.atmosphere == "Cloud Shadows"
            if cloud_weather and (self._cloud_dip_until is None or now >= self._cloud_dip_until) and random.random() < 0.18:
                self._cloud_dip_until = now + timedelta(seconds=random.randint(25, 45))
            cloud_dip = 0.85 if (self._cloud_dip_until and now < self._cloud_dip_until) else 1.0

            base_levels = getattr(self, "_glowrium_base_levels", None)
            if base_levels:
                # Modulate cyan/blue out-of-phase with ColorCast; keep Fluval untouched
                sway = (secondary - 0.5) * 0.16 * intensity
                mod_map = {
                    "glowrium_white": max(0, min(100, round(base_levels.get("glowrium_white", 0) * cloud_dip))),
                    "glowrium_blue": max(0, min(100, round(base_levels.get("glowrium_blue", 0) * (1.0 + sway)))),
                    "glowrium_cyan": max(0, min(100, round(base_levels.get("glowrium_cyan", 0) * (1.0 - sway * 1.1)))),
                }
                if style in ("Aurora Flow", "Bioluminescent Wave", "Water Shimmer", "Caustic Ripple"):
                    mod_map["glowrium_violet"] = max(0, min(100, round(base_levels.get("glowrium_violet", 0) * (1.0 + 0.12 * intensity * (tertiary - 0.5)))))
                for key, pct in mod_map.items():
                    ent = self.cfg.get(key)
                    prev = self._last_glowrium_motion_levels.get(key)
                    if self._entity_exists(ent) and pct > 0 and (prev is None or abs(pct - prev) >= 2):
                        self._last_glowrium_motion_levels[key] = pct
                        await self.hass.services.async_call(
                            "light", "turn_on",
                            {"entity_id": ent, "brightness_pct": pct, "transition": 12},
                            blocking=True,
                        )

    async def async_set_creative(self, key, value):
        allowed = {"atmosphere": ATMOSPHERE_OPTIONS, "mood": MOOD_OPTIONS,
                   "director": DIRECTOR_OPTIONS, "time_machine": TIME_MACHINE_OPTIONS,
                   "season": SEASON_OPTIONS}
        if key not in allowed or value not in allowed[key]:
            return
        if key == "time_machine" and value == "Off" and self._time_machine_previous_world in WORLDS:
            self.world = self._time_machine_previous_world
            self._time_machine_previous_world = None
        setattr(self, key, value)
        if key == "director" and value == "Auto Director":
            self._record_event("Auto Director enabled")
            await self.async_set_scene(self._next_choice(SCENE_OPTIONS, self.scene))
            return
        if key == "time_machine" and value != "Off":
            # Time Machine selects an original world analogue without overwriting user world choice.
            mapping = {"Prehistoric Earth": "Temperate Creek", "Ancient Ocean": "Tropical Reef",
                       "Ice Age": "Antarctic Coast", "Ancient World": "Desert Oasis",
                       "Future Earth": "Neon City", "Alien Planet": "Mars Horizon",
                       "Orbital Station": "Moon Base"}
            if value in mapping:
                if self._time_machine_previous_world is None:
                    self._time_machine_previous_world = self.world
                self.world = mapping[value]
        await self._save()
        self._last_output = self._last_channel_values = self._last_world_lighting = self._last_colorcast_signature = None
        await self.async_update(force=True)

    async def async_set_director_value(self, key, value):
        limits = {"global_intensity": (0, 100), "warmth": (-100, 100),
                  "saturation": (0, 100), "atmosphere_intensity": (0, 100)}
        if key not in limits:
            return
        lo, hi = limits[key]
        setattr(self, key, max(lo, min(hi, int(value))))
        await self._save()
        self._last_output = self._last_channel_values = self._last_colorcast_signature = None
        await self.async_update(force=True)

    async def async_set_spectrum(self, preset):
        if preset == "World palette":
            self.spectrum_preset = preset
        elif preset in SPECTRUM_PRESETS:
            self.spectrum_preset = preset
            self.custom_rgb = SPECTRUM_PRESETS[preset]
        else:
            return
        await self._save()
        self._last_colorcast_signature = None
        await self.async_update(force=True)

    async def async_start_event(self, event):
        if event not in EVENT_OPTIONS:
            return
        maintenance = self.hass.states.get("input_boolean.aquarium_maintenance_active")
        if maintenance and maintenance.state == "on" and event != "Off":
            self.status = "Maintenance mode · event suppressed"
            self._notify()
            return
        if event == "Off":
            if self.storm_until and not self.storm_is_random:
                await self._finish_storm()
            if self._event_unsub:
                self._event_unsub(); self._event_unsub = None
            self.event = "Off"
            self.event_variant = "none"
            self._last_event_phase = None
            self._colorcast_target_rgb = None
            self._colorcast_target_brightness = None
            self._colorcast_output_owner = "Day Program"
            if self._event_previous_intensity is not None:
                self.atmosphere_intensity = self._event_previous_intensity
                self._event_previous_intensity = None
            self._last_colorcast_signature = None
            self._last_output = None
            await self.async_update(force=True)
            return
        self.event = event
        self._event_started = dt_util.now()
        self.event_variant = "night" if self.phase in ("Early Night", "Late Night") else "day"
        self._last_event_phase = self.phase
        if self._event_previous_intensity is None:
            self._event_previous_intensity = self.atmosphere_intensity
        self.atmosphere_intensity = 85 if event in ("Thunderstorm", "Tropical Squall", "Supernova", "Solar Flare") else 65
        await self._save()
        if event in ("Thunderstorm", "Tropical Squall") and self.phase not in ("Early Night", "Late Night"):
            await self._begin_storm(random.choice(("Thunderstorm", "Lightning")), is_random=False)
        elif event in ("Thunderstorm", "Tropical Squall"):
            await self._apply_cinematic_event(event)
        else:
            await self._apply_cinematic_event(event)
        durations = {"First Light": 12, "Eclipse": 8, "Aurora": 15, "Meteor Shower": 10,
                     "Supernova": 6, "Solar Flare": 7, "Comet Flyby": 8,
                     "Volcanic Eruption": 9, "Underwater Earthquake": 7, "Fog Rolling In": 10}
        duration = durations.get(event, 8)
        if self._event_unsub:
            self._event_unsub()
        self._event_unsub = async_call_later(self.hass, duration * 60,
            lambda _now: self.hass.async_create_task(self.async_start_event("Off")))
        await self._notify_central(f"Aquarium Event: {event}", f"The {event} lighting event has started.", "info")

    async def _apply_cinematic_event(self, event):
        # Midnight blackout is a hard safety boundary, including manual cinematic events.
        now = dt_util.now()
        sunrise, sunset = self._sun_times(now)
        if self._in_blackout(now, sunrise, sunset):
            self.status = "Blackout active · event suppressed"
            self._notify()
            return
        # Effects are built from the existing fixtures; no Fluval RGB writes during native effects.
        palettes = {
            "First Light": (255, 145, 65), "Eclipse": (35, 35, 85),
            "Aurora": (35, 245, 125), "Meteor Shower": (100, 145, 255),
            "Supernova": (255, 100, 210), "Solar Flare": (255, 110, 20),
            "Comet Flyby": (100, 210, 255), "Volcanic Eruption": (255, 35, 0),
            "Underwater Earthquake": (0, 95, 155), "Fog Rolling In": (145, 165, 180),
        }
        color = palettes.get(event, WORLD_LIGHTING.get(self.world, WORLD_LIGHTING["Caribbean Lagoon"])["colorcast"])
        night = self.phase in ("Early Night", "Late Night")
        # A cinematic event may temporarily tint ColorCast, but cannot change
        # Glowrium, Fluval, the Day Program, or exceed the active phase envelope.
        if night:
            r, g, b = color
            color = (round(r * .12), round(g * .18), min(110, round(max(b, 70) * .42)))
            phase_cap = 5 if self.phase == "Late Night" else 8
        else:
            if self.phase == "Sunrise":
                phase_cap = 45
            elif self.phase == "Sunset":
                phase_cap = 55
            else:
                phase_cap = 65
        brightness = max(1, min(phase_cap, round(self.atmosphere_intensity * (.12 if night else .65))))
        entity = self.cfg.get("colorcast")
        if self._entity_exists(entity):
            self._colorcast_target_rgb = tuple(color)
            self._colorcast_target_brightness = brightness
            self._colorcast_output_owner = f"Temporary cinematic event: {event}"
            await self.hass.services.async_call("light", "turn_on", {
                "entity_id": entity, "rgb_color": list(color), "brightness_pct": brightness,
            }, blocking=True)

    async def async_update(self, force=False):
        now = dt_util.now()
        sunrise, sunset = self._sun_times(now)
        previous_phase = self.phase
        self.phase = self._schedule_phase(now, sunrise, sunset)
        # Events are temporary ColorCast accents. Re-evaluate their variant and
        # phase brightness cap whenever the day clock changes phase; never let a
        # daytime event remain bright or blue-white into moonlight.
        if self.phase == "Blackout" and self.event != "Off":
            if self._event_unsub:
                self._event_unsub()
                self._event_unsub = None
            self.event = "Off"
            self.event_variant = "none"
            self._last_event_phase = None
            if self._event_previous_intensity is not None:
                self.atmosphere_intensity = self._event_previous_intensity
                self._event_previous_intensity = None
            self._colorcast_target_rgb = None
            self._colorcast_target_brightness = 0
            self._colorcast_output_owner = "Blackout"
            self._last_colorcast_signature = None
        elif self.schedule_enabled and self.event != "Off" and previous_phase != self.phase:
            self.event_variant = "night" if self.phase in ("Early Night", "Late Night") else "day"
            self._last_event_phase = self.phase
            await self._apply_cinematic_event(self.event)
        # Maintenance is an explicit equipment-safe override. Keep a neutral white
        # viewing light, suppress every decorative channel, and leave filtration to
        # the care script's deliberate OFF/restore sequence.
        maintenance_state = self.hass.states.get("input_boolean.aquarium_maintenance_active")
        if maintenance_state and maintenance_state.state == "on":
            self._cancel_timer("_storm_start_unsub")
            self._cancel_timer("_storm_end_unsub")
            self._cancel_flash_timers()
            self.storm_until = None
            self.storm_is_random = False
            if self._event_unsub:
                self._event_unsub()
                self._event_unsub = None
            self.event = "Off"
            for key in ("glowrium_red", "glowrium_blue", "glowrium_cyan", "glowrium_violet", "glowrium_uva"):
                entity_id = self.cfg.get(key)
                if self._entity_exists(entity_id):
                    try:
                        await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)
                    except Exception as err:
                        _LOGGER.warning("Maintenance channel-off deferred for %s (%s)", key, err)
            white = self.cfg.get("glowrium_white")
            if self._entity_exists(white):
                try:
                    await self.hass.services.async_call("light", "turn_on", {"entity_id": white, "brightness_pct": 45, "transition": 2}, blocking=True)
                except Exception as err:
                    _LOGGER.warning("Maintenance white viewing light deferred (%s)", err)
            for entity_id in (self.cfg.get("colorcast"), self.cfg.get("fluval_master")):
                if self._entity_exists(entity_id):
                    try:
                        await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)
                    except Exception as err:
                        _LOGGER.warning("Maintenance fixture-off deferred for %s (%s)", entity_id, err)
            self.status = "Maintenance mode · neutral white viewing light · filter paused by care script"
            await self._save()
            self._notify()
            return
        # Manual is a true hand-off: no scheduler, rotation, event, motion,
        # ColorCast or fixture-profile writes may overwrite direct user channel edits.
        if not self.schedule_enabled:
            self._cancel_timer("_storm_start_unsub")
            self._cancel_timer("_storm_end_unsub")
            self._cancel_flash_timers()
            self.storm_until = None
            self.storm_is_random = False
            if self._event_unsub:
                self._event_unsub()
                self._event_unsub = None
            self.event = "Off"
            self.phase = "Manual"
            self.status = "Manual control · direct fixture channels have priority"
            await self._monitor_fixture_health()
            self._notify()
            return
        weather = self._local_weather(now)
        storm = self.storm_until is not None and now < self.storm_until
        # Enforce the midnight blackout even if a storm was already running.
        if storm and self._in_blackout(now, sunrise, sunset):
            self._cancel_timer("_storm_end_unsub")
            self._cancel_flash_timers()
            colorcast = self.cfg.get("colorcast")
            if self._entity_exists(colorcast):
                try:
                    await self.hass.services.async_call("light", "turn_off", {"entity_id": colorcast}, blocking=True)
                except Exception as err:
                    _LOGGER.warning("ColorCast blackout command deferred (%s)", err)
            self.storm_until = None
            self.storm_is_random = False
            storm = False
        if self.storm_until is not None and not storm:
            self.storm_until = None
            self.storm_is_random = False
            self._last_world_lighting = None
        try:
            await self._world_colorcast_output(now, sunrise, sunset, storm=storm)
        except Exception as err:
            # A rear accent device must never prevent the primary Glowrium/Fluval
            # schedule from being restored during startup or a normal controller tick.
            _LOGGER.warning("ColorCast update deferred; primary aquarium lighting will continue (%s)", err)
        if storm:
            effect = self.storm_effect
            self.status = "Random storm" if self.storm_is_random else "Storm now"
        elif weather == "Storm":
            effect = "Thunderstorm"
            self.status = f"{weather} · {self.phase}"
        else:
            # Cloud/rain are status ambience only. Native Fluval effects would
            # lock out RGBW channel writes and prevent the selected world palette.
            effect = "Off"
            self.status = f"{weather} · {self.phase}"

        signature = (self.phase, weather, effect, self.moonlight, self.profile, self.schedule_enabled, storm)
        if effect != "Off":
            # Native Fluval effect only. Never send RGB/brightness with it.
            if force or signature != self._last_output:
                await self._fluval_effect(effect)
                # Fluval weather effects do not control Glowrium. Cinematic
                # events own ColorCast only; they must never suspend the
                # independent Glowrium Day Program. Only an actual storm blanks it.
                if storm or weather == "Storm":
                    await self._glowrium_output_off()
                elif self.phase in ("Early Night", "Late Night") and not self._in_blackout(now, sunrise, sunset):
                    await self._moonlight_output()
                else:
                    await self._glowrium_day_output(now, sunrise, sunset)
                self._last_channel_values = None
        else:
            # Turn the native effect off before returning to channel control.
            if force or signature != self._last_output or self.active_effect != "Off":
                await self._fluval_effect("Off")
            # A non-storm cinematic event is a ColorCast-only overlay. Keep
            # recalculating Glowrium on every normal controller pass while an
            # event is active; otherwise a single event can freeze it dark.
            if self.phase in ("Early Night", "Late Night") and not self._in_blackout(now, sunrise, sunset):
                await self._moonlight_output()
            else:
                await self._glowrium_day_output(now, sunrise, sunset)
            if self.schedule_enabled:
                await self._apply_profile_channels(self._scheduled_levels(now, sunrise, sunset))
            self._pending_world_apply = False
            self._last_output = signature
        await self._monitor_fixture_health()
        if self.phase != self._last_notified_phase:
            if self._last_notified_phase is not None:
                await self._notify_central(f"Aquarium {self.phase}", f"Aquarium lighting entered {self.phase} phase.", "info")
            self._last_notified_phase = self.phase
        self._notify()

    async def _notify_central(self, title, message, severity="normal"):
        """Use the existing Central Notification System without blocking control."""
        if not self.hass.services.has_service("script", "central_notify"):
            _LOGGER.debug("Central Notify script not loaded; aquarium notification skipped")
            return
        try:
            await self.hass.services.async_call("script", "central_notify", {
                "title": title, "message": message, "category": "aquarium",
                "severity": severity, "voice_message": message,
            }, blocking=True)
        except Exception as err:
            _LOGGER.warning("Aquarium notification failed: %s", err)



    async def _monitor_fixture_health(self):
        """Alert on fixture availability transitions, not every minute."""
        monitored = {
            self.cfg.get("fluval_master"): "Fluval master light",
            self.cfg.get("colorcast"): "ColorCast accent light",
            self.cfg.get("glowrium_white"): "Glowrium white channel",
            self.cfg.get("glowrium_blue"): "Glowrium blue channel",
            self.cfg.get("glowrium_cyan"): "Glowrium cyan channel",
            self.cfg.get("glowrium_red"): "Glowrium red channel",
            self.cfg.get("glowrium_violet"): "Glowrium violet channel",
            self.cfg.get("glowrium_uva"): "Glowrium UVA channel",
            "number.aquarium_fluval_white": "Fluval white channel",
            "number.aquarium_fluval_red": "Fluval red channel",
            "number.aquarium_fluval_green": "Fluval green channel",
            "number.aquarium_fluval_blue": "Fluval blue channel",
        }
        unavailable = []
        for entity_id, label in monitored.items():
            state = self.hass.states.get(entity_id) if entity_id else None
            if state is None or state.state in ("unavailable", "unknown"):
                unavailable.append(label)
        snapshot = tuple(sorted(unavailable))
        if snapshot == self._last_health_snapshot:
            return
        previous = self._last_health_snapshot
        self._last_health_snapshot = snapshot
        if snapshot:
            await self._notify_central("Aquarium Fixture Warning", "Unavailable aquarium controls: " + ", ".join(snapshot) + ". Check device connectivity and Home Assistant entities.", "warning")
        elif previous:
            await self._notify_central("Aquarium Fixtures Recovered", "All monitored aquarium lighting entities are available again.", "normal")

    async def _moonlight_output_off(self):
        for key in ("glowrium_white", "glowrium_blue", "glowrium_cyan", "glowrium_red", "glowrium_violet", "glowrium_uva"):
            entity_id = self.cfg.get(key)
            if self._entity_exists(entity_id):
                await self.hass.services.async_call("light", "turn_off", {"entity_id": entity_id}, blocking=True)

    async def async_storm_now(self):
        await self._begin_storm(random.choice(("Thunderstorm", "Lightning")), is_random=False)

    def _notify(self):
        self.hass.bus.async_fire(f"{DOMAIN}_updated", {
            "world": self.world, "world_description": WORLDS[self.world]["description"],
            "world": self.world, "weather": self._local_weather(dt_util.now()),
            "phase": self.phase, "status": self.status, "effect": self.active_effect,
            "photoperiod": self.photoperiod, "moonlight": self.moonlight,
            "profile": self.profile, "schedule_enabled": self.schedule_enabled,
            "transition_minutes": self.transition_minutes,
            "dawn_ramp_minutes": self.dawn_ramp_minutes,
            "sunrise_to_midday_minutes": self.sunrise_to_midday_minutes,
            "midday_to_sunset_minutes": self.midday_to_sunset_minutes,
            "sunset_to_moon_minutes": self.sunset_to_moon_minutes,
            "sunrise_offset": self.sunrise_offset, "sunset_offset": self.sunset_offset,
            "moon_off_time": self.moon_off_time.isoformat(timespec="minutes"),
            "control_mode": "Automatic" if self.schedule_enabled else "Manual",
            "moonlight_active": self.schedule_enabled and self.phase in ("Early Night", "Late Night") and not self._in_blackout(dt_util.now(), *self._sun_times(dt_util.now())) and self.moonlight != "Off",
            "storm_active": self.storm_until is not None and dt_util.now() < self.storm_until,
            "random_storms": self.random_storms,
            "storm_effect": self.storm_effect if self.storm_until else "Off",
            "atmosphere": self.atmosphere, "mood": self.mood, "director": self.director,
            "event": self.event, "event_variant": self.event_variant, "time_machine": self.time_machine, "season": self.season,
            "global_intensity": self.global_intensity, "warmth": self.warmth,
            "saturation": self.saturation, "atmosphere_intensity": self.atmosphere_intensity,
            "spectrum_preset": self.spectrum_preset, "custom_rgb": list(self.custom_rgb),
            "motion_mode": self.motion_mode, "animation": self.animation,
            "motion_intensity": self.motion_intensity, "motion_speed": self.motion_speed,
            "rotation_enabled": dict(self.rotation_enabled), "rotation_intervals_minutes": dict(self.rotation_intervals),
            "rotation_history": list(self._event_history), "schedule_mode": self.schedule_mode,
            "next_event_at": self._next_event_at.isoformat() if self._next_event_at else None,
            "sunrise_time": self.sunrise_time.isoformat(), "sunset_time": self.sunset_time.isoformat(),
            "sunrise_offset": self.sunrise_offset, "sunset_offset": self.sunset_offset,
            "moon_off_time": self.moon_off_time.isoformat(), "moon_fade_minutes": self.moon_fade_minutes,
            "next_rotation": {k: (self.rotation_last.get(k, dt_util.now()) + timedelta(minutes=v)).isoformat() for k, v in self.rotation_intervals.items()},
        })
