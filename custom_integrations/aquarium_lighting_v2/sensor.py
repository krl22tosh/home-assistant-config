"""Single compact status sensor."""
from datetime import timedelta
import json
from homeassistant.components.sensor import SensorEntity
from homeassistant.util import dt as dt_util
from homeassistant.helpers.event import async_track_state_change_event
from .const import DOMAIN, WORLDS, GLOWRIUM_PROFILE_INTENSITY, MOONLIGHT_INTENSITY, WEATHER_MOONLIGHT_MAP

class TankStatusSensor(SensorEntity):
    _attr_name = "Tank Status"
    _attr_has_entity_name = False
    _attr_unique_id = "aquarium_lighting_v2_status"
    _attr_icon = "mdi:fishbowl"
    def __init__(self, controller):
        self.controller = controller
        self._attr_device_info = {
            "identifiers": {(DOMAIN, controller.entry.entry_id)},
            "name": "Tank Lighting", "manufacturer": "Tank Lighting",
        }
        self._attr_extra_state_attributes = {}
    @property
    def native_value(self): return self.controller.status
    @property
    def extra_state_attributes(self):
        c = self.controller
        glowrium_channels = self._glowrium_channels()
        colorcast_id = c.cfg.get("colorcast", "light.aquarium_atmosphere")
        colorcast_state = c.hass.states.get(colorcast_id)
        colorcast_attrs = colorcast_state.attributes if colorcast_state else {}
        raw_colorcast_brightness = colorcast_attrs.get("brightness")
        try:
            colorcast_brightness_percent = round(float(raw_colorcast_brightness) * 100 / 255) if raw_colorcast_brightness is not None else None
        except (TypeError, ValueError):
            colorcast_brightness_percent = None
        actual_rgb = colorcast_attrs.get("rgb_color")
        actual_hs = colorcast_attrs.get("hs_color")
        intended_rgb = getattr(c, "_colorcast_target_rgb", None)
        intended_brightness = getattr(c, "_colorcast_target_brightness", None)
        def normalized_rgb(rgb):
            if rgb is None or len(rgb) < 3:
                return None
            try:
                values = [max(0, min(255, int(round(float(v))))) for v in rgb[:3]]
            except (TypeError, ValueError):
                return None
            peak = max(values)
            return [round(v * 255 / peak) for v in values] if peak else [0, 0, 0]
        actual_normalized = normalized_rgb(actual_rgb)
        intended_normalized = normalized_rgb(intended_rgb)
        colorcast_rgb_delta = (
            [abs(actual_normalized[i] - intended_normalized[i]) for i in range(3)]
            if actual_normalized is not None and intended_normalized is not None else None
        )
        colorcast_rgb_tolerance = 3
        colorcast_color_matches = (
            all(delta <= colorcast_rgb_tolerance for delta in colorcast_rgb_delta)
            if colorcast_rgb_delta is not None else None
        )
        colorcast_brightness_matches = (
            abs(float(colorcast_brightness_percent) - float(intended_brightness)) <= 2
            if colorcast_brightness_percent is not None and intended_brightness is not None else None
        )
        colorcast = {
            "entity_id": colorcast_id,
            "state": colorcast_state.state if colorcast_state else "unavailable",
            "brightness": raw_colorcast_brightness,
            "brightness_percent": colorcast_brightness_percent,
            "color_mode": colorcast_attrs.get("color_mode"),
            "rgb_color": list(actual_rgb) if actual_rgb is not None else None,
            "hs_color": list(actual_hs) if actual_hs is not None else None,
            "effect": colorcast_attrs.get("effect"),
            "intended_rgb": list(intended_rgb) if intended_rgb is not None else None,
            "intended_brightness_percent": intended_brightness,
            "output_owner": getattr(c, "_colorcast_output_owner", "Unknown"),
            "rgb_channel_delta": colorcast_rgb_delta,
            "normalized_actual_rgb": actual_normalized,
            "normalized_intended_rgb": intended_normalized,
            "rgb_comparison": "normalized chromaticity; brightness checked separately",
            "rgb_tolerance_per_channel": colorcast_rgb_tolerance,
            "matches_intended_color": colorcast_color_matches,
            "matches_intended_brightness": colorcast_brightness_matches,
        }
        rotation_suspended = [k for k in c.rotation_enabled if c.schedule_enabled and k != "events"]
        rotation_eligibility = {
            k: bool(c.schedule_enabled and k == "events" and c.rotation_enabled.get(k, False)
                    and c.phase != "Blackout")
            for k in c.rotation_enabled
        }
        fluval_entities = {"white": "number.aquarium_fluval_white", "red": "number.aquarium_fluval_red", "green": "number.aquarium_fluval_green", "blue": "number.aquarium_fluval_blue"}
        fluval_reported = {}
        for channel, entity_id in fluval_entities.items():
            state = c.hass.states.get(entity_id)
            try:
                fluval_reported[channel] = float(state.state) if state and state.state not in ("unknown", "unavailable") else None
            except (TypeError, ValueError):
                fluval_reported[channel] = None
        fluval_night_phase = c.schedule_enabled and c.phase in ("Early Night", "Late Night", "Blackout")
        fluval_expected_off = bool(fluval_night_phase and c.active_effect == "Off")
        fluval_confirmed_off = all(value is not None and value <= 0 for value in fluval_reported.values())
        fluval_diagnostics = {
            "entity_id": c.cfg.get("fluval_master", "light.aquarium_fluval_light"),
            "effect": c.active_effect, "phase": c.phase,
            "expected_off": fluval_expected_off,
            "reported_channels": fluval_reported,
            "commanded_channels": dict(zip(("white", "red", "green", "blue"), c._last_channel_values)) if c._last_channel_values is not None else None,
            "confirmed_off": fluval_confirmed_off if fluval_expected_off else None,
            "native_effect_write_protection": c.active_effect != "Off",
            "moonlight_fixture_role": "Glowrium + ColorCast; Fluval fades to off",
        }
        return {
            "settings_backup_schema": 1,
            "settings_backup_json": json.dumps(c.export_settings(), separators=(",", ":"), ensure_ascii=False),
            "settings_backup_instructions": "Copy settings_backup_json, then call aquarium_lighting_v2.import_settings with that string to restore controller settings.",
            "fixture_mapping_diagnostics": self._fixture_mapping_diagnostics(),
            "fluval_diagnostics": fluval_diagnostics,
            "scene": c.scene, "world": c.world, "world_description": WORLDS[c.world]["description"],
            "world_lighting": "Applied to Fluval, Glowrium spectrum, and ColorCast accent",
            "glowrium_enabled": GLOWRIUM_PROFILE_INTENSITY.get(c.profile, 0) > 0,
            "glowrium_profile_intensity": GLOWRIUM_PROFILE_INTENSITY.get(c.profile, 0),
            "weather": c._local_weather(dt_util.now()),
            "phase": c.phase, "phase_sequence": ["Sunrise", "Midday", "Sunset", "Early Night", "Late Night", "Blackout"], "photoperiod": c.photoperiod,
            "schedule_mode": c.schedule_mode,
            "sunrise": c._sun_times(dt_util.now())[0].isoformat(),
            "sunset": c._sun_times(dt_util.now())[1].isoformat(),
            "sunrise_offset_minutes": c.sunrise_offset, "sunset_offset_minutes": c.sunset_offset,
            "moonlight_fade_minutes": c.moon_fade_minutes,
            "blackout_time": c.moon_off_time.isoformat(),
            "moonlight": c.moonlight, "moonlight_intensity_percent": round(MOONLIGHT_INTENSITY.get(c.moonlight, 0.10) * 100), "fluval_effect": c.active_effect,
            "lighting_setup": c.profile, "schedule_enabled": c.schedule_enabled,
            "transition_minutes": c.transition_minutes,
            "phase_transition_minutes": {"blackout_to_sunrise": c.dawn_ramp_minutes, "sunrise_to_midday": c.sunrise_to_midday_minutes, "midday_to_sunset": c.midday_to_sunset_minutes, "sunset_to_moonlight": c.sunset_to_moon_minutes, "moonlight_to_blackout": c.moon_fade_minutes},
            "phase_transition": c.phase_transition_status(dt_util.now()),
            "day_program_authority": c.schedule_enabled,
            "effective_glowrium_scale_percent": round(GLOWRIUM_PROFILE_INTENSITY.get(c.profile, 0) * c.global_intensity / 100),
            "weather_source": "local simulation",
            "weather_moonlight_link": {"enabled": True, "mapping": WEATHER_MOONLIGHT_MAP, "behavior": "Weather changes Moonlight one-way; manual Moonlight selection is independent until next Weather change"},
            "control_mode": "Automatic" if c.schedule_enabled else "Manual",
            "moonlight_active": c.schedule_enabled and c.phase in ("Early Night", "Late Night") and not c._in_blackout(dt_util.now(), *c._sun_times(dt_util.now())) and c.moonlight != "Off",
            "storm_active": c.storm_until is not None and dt_util.now() < c.storm_until,
            "random_storms": c.random_storms,
            "storm_effect": c.storm_effect if c.storm_until else "Off",
            "atmosphere": c.atmosphere, "mood": c.mood, "director": c.director,
            "event": c.event, "event_variant": getattr(c, "event_variant", "none"), "time_machine": c.time_machine, "season": c.season,
            "rotation_enabled": dict(c.rotation_enabled),
            "rotation_intervals_minutes": dict(c.rotation_intervals),
            "rotation_history": list(c._event_history),
            "next_rotation": {k: (c.rotation_last.get(k, dt_util.now()) + timedelta(minutes=v)).isoformat() for k, v in c.rotation_intervals.items()},
            "next_cinematic_event": c._next_event_at.isoformat() if c._next_event_at else None,
            "global_intensity": c.global_intensity, "warmth": c.warmth,
            "saturation": c.saturation, "atmosphere_intensity": c.atmosphere_intensity,
            "spectrum_preset": c.spectrum_preset, "custom_rgb": list(c.custom_rgb),
            "motion_mode": c.motion_mode, "animation": c.animation,
            "care_state": {"filter": c.hass.states.get("switch.aquariumfilter").state if c.hass.states.get("switch.aquariumfilter") else "unavailable",
                "feeding_active": c.hass.states.get("input_boolean.aquarium_feeding_active").state if c.hass.states.get("input_boolean.aquarium_feeding_active") else "unavailable",
                "maintenance_active": c.hass.states.get("input_boolean.aquarium_maintenance_active").state if c.hass.states.get("input_boolean.aquarium_maintenance_active") else "unavailable",
                "vacation_mode": c.hass.states.get("input_boolean.aquarium_vacation_mode").state if c.hass.states.get("input_boolean.aquarium_vacation_mode") else "unavailable",
                "water_temperature": c.hass.states.get("sensor.aquarium_glowrium_water_temperature").state if c.hass.states.get("sensor.aquarium_glowrium_water_temperature") else "unavailable"},
            "controller_diagnostics": {"startup_recovery_complete": c._startup_recovery_complete,
                "glowrium_entities_ready": c._glowrium_entities_ready(),
                "active_storm": bool(c.storm_until and dt_util.now() < c.storm_until),
                "event_timer_active": c._event_unsub is not None,
                "motion_loop_active": c._motion_unsub is not None,
                "schedule_active": c.schedule_enabled,
                "blackout_active": c.phase == "Blackout"},
            "rotation_diagnostics": {"enabled": dict(c.rotation_enabled),
                "effective_enabled": rotation_eligibility,
                "suspended_by_day_program": rotation_suspended,
                "last_rotation": {k: v.isoformat() for k, v in c.rotation_last.items()},
                "next_rotation": {k: (c.rotation_last.get(k, dt_util.now()) + timedelta(minutes=v)).isoformat() for k, v in c.rotation_intervals.items()},
                "eligibility": rotation_eligibility,
                "blocked_reason": "Blackout lockout" if c.phase == "Blackout" else ("Creative rotations are suspended: Day Program owns the complete recipe; cinematic events remain phase-limited" if c.schedule_enabled else "Manual mode: all automatic rotations are suspended"),
                "next_event": c._next_event_at.isoformat() if c._next_event_at else None},
            "motion_intensity": c.motion_intensity, "motion_speed": c.motion_speed,
            "environmental_awareness": self._environment(),
            "colorcast": colorcast,
            "glowrium_channels": glowrium_channels,
            "glowrium_channel_levels_percent": {name: data["brightness_percent"] for name, data in glowrium_channels.items()},
            "spectrum_monitor": {"fluval_effect": c.active_effect, "fluval_channels": {
                "white": c.hass.states.get("number.aquarium_fluval_white").state if c.hass.states.get("number.aquarium_fluval_white") else "unavailable",
                "red": c.hass.states.get("number.aquarium_fluval_red").state if c.hass.states.get("number.aquarium_fluval_red") else "unavailable",
                "green": c.hass.states.get("number.aquarium_fluval_green").state if c.hass.states.get("number.aquarium_fluval_green") else "unavailable",
                "blue": c.hass.states.get("number.aquarium_fluval_blue").state if c.hass.states.get("number.aquarium_fluval_blue") else "unavailable"}},
        }
    def _glowrium_channels(self):
        """Return live state and brightness for each independent Glowrium channel."""
        c = self.controller
        entities = {
            "white": c.cfg.get("glowrium_white"),
            "red": c.cfg.get("glowrium_red"),
            "blue": c.cfg.get("glowrium_blue"),
            "cyan": c.cfg.get("glowrium_cyan"),
            "violet": c.cfg.get("glowrium_violet"),
            "uva": c.cfg.get("glowrium_uva"),
        }
        result = {}
        for channel, entity_id in entities.items():
            state = c.hass.states.get(entity_id) if entity_id else None
            attrs = state.attributes if state else {}
            raw_brightness = attrs.get("brightness")
            try:
                brightness_percent = round(float(raw_brightness) * 100 / 255) if raw_brightness is not None else None
            except (TypeError, ValueError):
                brightness_percent = None
            result[channel] = {
                "entity_id": entity_id,
                "state": state.state if state else "unavailable",
                "brightness": raw_brightness,
                "brightness_percent": brightness_percent,
                "color_mode": attrs.get("color_mode"),
                "rgb_color": list(attrs["rgb_color"]) if attrs.get("rgb_color") is not None else None,
                "hs_color": list(attrs["hs_color"]) if attrs.get("hs_color") is not None else None,
                "color_temp_kelvin": attrs.get("color_temp_kelvin"),
                "effect": attrs.get("effect"),
            }
        return result

    def _fixture_mapping_diagnostics(self):
        c = self.controller
        mappings = {"fluval_master": c.cfg.get("fluval_master"), "colorcast": c.cfg.get("colorcast")}
        mappings.update({key: c.cfg.get(key) for key in (
            "glowrium_white", "glowrium_red", "glowrium_blue", "glowrium_cyan", "glowrium_violet", "glowrium_uva"
        )})
        by_entity = {}
        for key, entity_id in mappings.items():
            if entity_id:
                by_entity.setdefault(entity_id, []).append(key)
        duplicates = {entity_id: keys for entity_id, keys in by_entity.items() if len(keys) > 1}
        return {
            "mappings": mappings,
            "unavailable": [entity_id for entity_id in mappings.values()
                            if entity_id and (c.hass.states.get(entity_id) is None
                                              or c.hass.states.get(entity_id).state in ("unknown", "unavailable"))],
            "duplicate_entities": duplicates,
            "valid": not duplicates and mappings["fluval_master"] is not None,
        }

    def _environment(self):
        c = self.controller
        water_id = "sensor.aquarium_glowrium_water_temperature"
        ambient_id = "sensor.living_room_lv_ble_proxy_living_room_temperature"
        water = c.hass.states.get(water_id)
        ambient = c.hass.states.get(ambient_id)
        def numeric(state):
            try:
                return float(state.state) if state and state.state not in ("unknown", "unavailable") else None
            except (ValueError, TypeError):
                return None
        return {
            "aquarium_water_temperature": numeric(water),
            "aquarium_water_unit": water.attributes.get("unit_of_measurement") if water else None,
            "aquarium_water_sensor_state": water.state if water else "unavailable",
            "living_room_ambient_temperature": numeric(ambient),
            "living_room_ambient_unit": ambient.attributes.get("unit_of_measurement") if ambient else None,
            "difference": None,
            "status": "Water sensor available" if numeric(water) is not None else "Water temperature sensor unavailable",
            "influence_enabled": False,
            "note": "Aquarium water temperature is read-only; living-room reading is ambient air and is not compared to water temperature.",
        }
    async def async_added_to_hass(self):
        self.async_on_remove(self.hass.bus.async_listen(f"{DOMAIN}_updated", self._updated))
        glowrium_entities = tuple(
            entity_id for entity_id in (
            "sensor.aquarium_glowrium_water_temperature",
            self.controller.cfg.get("glowrium_white"), self.controller.cfg.get("glowrium_red"),
            self.controller.cfg.get("glowrium_blue"), self.controller.cfg.get("glowrium_cyan"),
            self.controller.cfg.get("glowrium_violet"), self.controller.cfg.get("glowrium_uva"),
            self.controller.cfg.get("colorcast"),
            ) if entity_id
        )
        self.async_on_remove(async_track_state_change_event(
            self.hass, glowrium_entities, self._glowrium_changed
        ))
    def _updated(self, _event): self.hass.add_job(self.async_write_ha_state)
    def _glowrium_changed(self, _event): self.hass.add_job(self.async_write_ha_state)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([TankStatusSensor(hass.data[DOMAIN][entry.entry_id])])
