"""Four short selectors. No tuning controls or duplicate preset catalogs."""
from homeassistant.components.select import SelectEntity
from .const import DOMAIN, WORLDS, WEATHER_OPTIONS, PHOTOPERIOD_OPTIONS, MOONLIGHT_OPTIONS, LIGHTING_PROFILES, ATMOSPHERE_OPTIONS, MOOD_OPTIONS, DIRECTOR_OPTIONS, EVENT_OPTIONS, TIME_MACHINE_OPTIONS, SEASON_OPTIONS, SPECTRUM_PRESETS, SCENE_OPTIONS, MOTION_MODE_OPTIONS, ANIMATION_OPTIONS, DAY_PROGRAM_OPTIONS

class TankSelect(SelectEntity):
    _attr_has_entity_name = False
    def __init__(self, controller, key, name, icon, options, unique_id):
        self.controller = controller
        self.key = key
        self._attr_name = name
        self._attr_icon = icon
        self._attr_options = options
        self._attr_unique_id = unique_id
        if key == "schedule_mode": self._attr_suggested_object_id = "tank_schedule_mode"
        if key == "scene": self._attr_suggested_object_id = "tank_lighting_aquarium_scene"
        if key == "motion_mode": self._attr_suggested_object_id = "tank_motion_mode"
        if key == "animation": self._attr_suggested_object_id = "tank_lighting_animation"
        if key == "operating_mode": self._attr_suggested_object_id = "aquarium_operating_mode"
        if key == "day_program": self._attr_suggested_object_id = "aquarium_day_program"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, controller.entry.entry_id)},
            "name": "Tank Lighting", "manufacturer": "Tank Lighting",
        }
    @property
    def options(self): return self._attr_options
    @property
    def current_option(self):
        if self.key == "operating_mode":
            return "Auto" if self.controller.schedule_enabled else "Manual"
        if self.key == "day_program":
            return self.controller.scene if self.controller.scene in self._attr_options else self._attr_options[0]
        return getattr(self.controller, self.key)
    async def async_select_option(self, option):
        if self.key == "operating_mode":
            if option == "Auto":
                await self.controller.async_set_schedule(True)
            elif option == "Manual":
                await self.controller.async_set_schedule(False)
        elif self.key == "day_program":
            await self.controller.async_set_scene(option)
        elif self.key == "scene":
            await self.controller.async_set_scene(option)
        elif self.key in ("world", "weather", "photoperiod", "moonlight", "profile"):
            await self.controller.async_set(self.key, option)
        elif self.key == "schedule_mode":
            await self.controller.async_set_schedule_mode(option)
        elif self.key == "spectrum_preset":
            await self.controller.async_set_spectrum(option)
        elif self.key in ("motion_mode", "animation"):
            await self.controller.async_set_motion(self.key, option)
        elif self.key == "event":
            await self.controller.async_start_event(option)
        else:
            await self.controller.async_set_creative(self.key, option)
        self.async_write_ha_state()

async def async_setup_entry(hass, entry, async_add_entities):
    c = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        TankSelect(c, "operating_mode", "Aquarium Operating Mode", "mdi:toggle-switch", ["Auto", "Manual"], "aquarium_os_operating_mode_v1"),
        TankSelect(c, "day_program", "Aquarium Day Program", "mdi:fishbowl", DAY_PROGRAM_OPTIONS, "aquarium_os_day_program_v1"),
        TankSelect(c, "schedule_mode", "Daylight Schedule", "mdi:calendar-clock", ["Actual Sun", "Daily Times", "Date & Time Override"], "aquarium_lighting_v3_schedule_mode"),
        TankSelect(c, "scene", "Aquarium Scene", "mdi:movie-open", SCENE_OPTIONS, "aquarium_lighting_v4_scene"),
        TankSelect(c, "world", "World", "mdi:earth", list(WORLDS), "aquarium_lighting_v2_world"),
        TankSelect(c, "weather", "Weather", "mdi:weather-partly-cloudy", WEATHER_OPTIONS, "aquarium_lighting_v2_world_weather"),
        TankSelect(c, "photoperiod", "Tank Daylight", "mdi:weather-sunset", PHOTOPERIOD_OPTIONS, "aquarium_lighting_v2_world_photoperiod"),
        TankSelect(c, "moonlight", "Moonlight", "mdi:moon-waning-crescent", MOONLIGHT_OPTIONS, "aquarium_lighting_v2_world_moonlight"),
        TankSelect(c, "profile", "Tank Profile", "mdi:lightbulb-group", list(LIGHTING_PROFILES), "aquarium_lighting_v2_lighting_profile"),
        TankSelect(c, "atmosphere", "Tank Atmosphere", "mdi:weather-cloudy", ATMOSPHERE_OPTIONS, "aquarium_lighting_v3_atmosphere"),
        TankSelect(c, "mood", "Tank Mood", "mdi:palette-swatch", MOOD_OPTIONS, "aquarium_lighting_v3_mood"),
        TankSelect(c, "director", "Tank Director", "mdi:movie-open", DIRECTOR_OPTIONS, "aquarium_lighting_v3_director"),
        TankSelect(c, "event", "Tank Event", "mdi:movie-roll", EVENT_OPTIONS, "aquarium_lighting_v3_event"),
        TankSelect(c, "time_machine", "Tank Time Machine", "mdi:clock-fast", TIME_MACHINE_OPTIONS, "aquarium_lighting_v3_time_machine"),
        TankSelect(c, "season", "Tank Season", "mdi:calendar-star", SEASON_OPTIONS, "aquarium_lighting_v3_season"),
        TankSelect(c, "spectrum_preset", "Tank Spectrum", "mdi:palette", ["World palette", *SPECTRUM_PRESETS], "aquarium_lighting_v3_spectrum"),
        TankSelect(c, "motion_mode", "Motion Mode", "mdi:animation", MOTION_MODE_OPTIONS, "aquarium_lighting_v4_motion_mode"),
        TankSelect(c, "animation", "Lighting Animation", "mdi:movie-play", ANIMATION_OPTIONS, "aquarium_lighting_v4_animation"),
    ])
