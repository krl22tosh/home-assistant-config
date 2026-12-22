"""Small set of schedule tuning numbers."""
from homeassistant.components.number import NumberEntity, NumberMode
from .const import DOMAIN

class TankSettingNumber(NumberEntity):
    _attr_has_entity_name = False
    _attr_mode = NumberMode.SLIDER
    _attr_native_min_value = -180
    _attr_native_max_value = 180
    _attr_native_step = 5
    _attr_native_unit_of_measurement = "min"

    def __init__(self, controller, key, name, icon, unique_id, minimum, maximum, step, unit, mode):
        self.controller = controller
        self.key = key
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = unique_id
        self._attr_native_min_value = minimum
        self._attr_native_max_value = maximum
        self._attr_native_step = step
        self._attr_native_unit_of_measurement = unit
        self._attr_mode = mode
        if key == "moon_fade": self._attr_suggested_object_id = "tank_lighting_moonlight_fade_duration"
        phase_ids = {"dawn_ramp": "tank_dawn_ramp_duration", "sunrise_to_midday": "tank_sunrise_to_midday_duration", "midday_to_sunset": "tank_midday_to_sunset_duration", "sunset_to_moon": "tank_sunset_to_moon_duration"}
        if key in phase_ids: self._attr_suggested_object_id = phase_ids[key]
        if key == "motion_intensity": self._attr_suggested_object_id = "tank_motion_intensity"
        if key == "motion_speed": self._attr_suggested_object_id = "tank_motion_speed"
        self._attr_device_info = {"identifiers": {(DOMAIN, controller.entry.entry_id)}, "name": "Tank Lighting", "manufacturer": "Tank Lighting"}

    @property
    def native_value(self):
        if self.key == "motion_intensity": return self.controller.motion_intensity
        if self.key == "motion_speed": return self.controller.motion_speed
        if self.key == "global_intensity": return self.controller.global_intensity
        if self.key == "warmth": return self.controller.warmth
        if self.key == "saturation": return self.controller.saturation
        if self.key == "atmosphere_intensity": return self.controller.atmosphere_intensity
        if self.key == "transition": return self.controller.transition_minutes
        if self.key == "sunrise": return self.controller.sunrise_offset
        if self.key == "sunset": return self.controller.sunset_offset
        if self.key == "moon_fade": return self.controller.moon_fade_minutes
        if self.key == "dawn_ramp": return self.controller.dawn_ramp_minutes
        if self.key == "sunrise_to_midday": return self.controller.sunrise_to_midday_minutes
        if self.key == "midday_to_sunset": return self.controller.midday_to_sunset_minutes
        if self.key == "sunset_to_moon": return self.controller.sunset_to_moon_minutes
        return None

    async def async_set_native_value(self, value):
        if self.key in ("motion_intensity", "motion_speed"):
            await self.controller.async_set_motion_number(self.key, value)
        elif self.key in ("global_intensity", "warmth", "saturation", "atmosphere_intensity"):
            await self.controller.async_set_director_value(self.key, value)
        elif self.key == "transition": await self.controller.async_set_transition(value)
        elif self.key in ("dawn_ramp", "sunrise_to_midday", "midday_to_sunset", "sunset_to_moon"):
            setattr(self.controller, {"dawn_ramp":"dawn_ramp_minutes", "sunrise_to_midday":"sunrise_to_midday_minutes", "midday_to_sunset":"midday_to_sunset_minutes", "sunset_to_moon":"sunset_to_moon_minutes"}[self.key], max(10, min(180 if self.key == "dawn_ramp" else 240, int(value))))
            await self.controller._save(); await self.controller.async_update(force=True)
        elif self.key == "moon_fade":
            await self.controller.async_set_offset("moon_fade", value)
        else: await self.controller.async_set_offset(self.key, value)

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        TankSettingNumber(c, "global_intensity", "Tank Global Intensity", "mdi:brightness-6", "aquarium_lighting_v3_global_intensity", 0, 100, 1, "%", NumberMode.SLIDER),
        TankSettingNumber(c, "warmth", "Tank Warmth", "mdi:thermometer", "aquarium_lighting_v3_warmth", -100, 100, 1, "%", NumberMode.SLIDER),
        TankSettingNumber(c, "saturation", "Tank Saturation", "mdi:palette", "aquarium_lighting_v3_saturation", 0, 100, 1, "%", NumberMode.SLIDER),
        TankSettingNumber(c, "atmosphere_intensity", "Tank Atmosphere Intensity", "mdi:weather-hazy", "aquarium_lighting_v3_atmosphere_intensity", 0, 100, 1, "%", NumberMode.SLIDER),
        TankSettingNumber(c, "transition", "Tank Transition", "mdi:timer-sand", "aquarium_lighting_v2_transition_minutes", 1, 180, 1, "min", NumberMode.SLIDER),
        TankSettingNumber(c, "sunrise", "Tank Sunrise Offset", "mdi:weather-sunset-up", "aquarium_lighting_v2_sunrise_offset", -180, 180, 5, "min", NumberMode.SLIDER),
        TankSettingNumber(c, "sunset", "Tank Sunset Offset", "mdi:weather-sunset-down", "aquarium_lighting_v2_sunset_offset", -180, 180, 5, "min", NumberMode.SLIDER),
        TankSettingNumber(c, "moon_fade", "Moonlight to Blackout Fade", "mdi:moon-waning-crescent", "aquarium_lighting_v3_moon_fade", 5, 180, 5, "min", NumberMode.SLIDER),
        TankSettingNumber(c, "dawn_ramp", "Blackout to Sunrise Ramp", "mdi:weather-sunset-up", "aquarium_os_dawn_ramp_v1", 10, 180, 5, "min", NumberMode.SLIDER),
        TankSettingNumber(c, "sunrise_to_midday", "Sunrise to Midday Ramp", "mdi:weather-sunny", "aquarium_os_sunrise_midday_v1", 10, 240, 5, "min", NumberMode.SLIDER),
        TankSettingNumber(c, "midday_to_sunset", "Midday to Sunset Ramp", "mdi:weather-sunset-down", "aquarium_os_midday_sunset_v1", 10, 240, 5, "min", NumberMode.SLIDER),
        TankSettingNumber(c, "sunset_to_moon", "Sunset to Moonlight Ramp", "mdi:moon-waning-crescent", "aquarium_os_sunset_moon_v1", 10, 240, 5, "min", NumberMode.SLIDER),
        TankSettingNumber(c, "motion_intensity", "Motion Intensity", "mdi:motion-play", "aquarium_lighting_v4_motion_intensity", 0, 100, 1, "%", NumberMode.SLIDER),
        TankSettingNumber(c, "motion_speed", "Motion Speed", "mdi:speedometer", "aquarium_lighting_v4_motion_speed", 1, 100, 1, "%", NumberMode.SLIDER),
    ])
