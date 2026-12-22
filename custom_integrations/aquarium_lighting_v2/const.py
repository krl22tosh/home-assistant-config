"""Lighting profiles and location palettes for Tank Lighting."""
DOMAIN = "aquarium_lighting_v2"
PLATFORMS = ["select", "button", "sensor", "switch", "number", "time", "datetime"]

# Latitude is used only by the optional Natural photoperiod calculation.
WORLDS = {
    "Amazon Blackwater": {"latitude": -3.1, "description": "Warm amber tannins beneath a rainforest canopy."},
    "Tropical Reef": {"latitude": 5.0, "description": "Bright tropical ocean blues and cyan."},
    "Yucatan Cenote": {"latitude": 20.7, "description": "Turquoise limestone cavern water."},
    "Jungle Stream": {"latitude": -1.0, "description": "Emerald rainforest stream."},
    "African Rift Lake": {"latitude": -6.0, "description": "Clear cobalt freshwater."},
    "Temperate Creek": {"latitude": 45.0, "description": "Soft woodland greens and daylight."},
    "Norwegian Fjord": {"latitude": 60.5, "description": "Deep arctic blue."},
    "Antarctic Coast": {"latitude": -65.0, "description": "Icy blue polar water."},
    "Caribbean Lagoon": {"latitude": 18.0, "description": "Sunlit aqua and turquoise shallows."},
    "Great Barrier Reef": {"latitude": -18.0, "description": "Vivid coral sea with cyan highlights."},
    "Red Sea": {"latitude": 22.0, "description": "Saturated azure with warm coral accents."},
    "Kelp Forest": {"latitude": 36.0, "description": "Green-gold underwater forest."},
    "Bioluminescent Bay": {"latitude": 18.0, "description": "Electric blue and teal glow."},
    "Cherry Blossom Lake": {"latitude": 35.0, "description": "Soft pink spring reflections."},
    "Autumn Maple Pond": {"latitude": 42.0, "description": "Copper, amber, and russet leaves."},
    "Alpine Glacier Lake": {"latitude": 47.0, "description": "Glacial cyan and silver."},
    "Mediterranean Seagrass": {"latitude": 39.0, "description": "Sea-green shallows and warm sun."},
    "Congo Basin": {"latitude": 1.0, "description": "Deep emerald rainforest water."},
    "Okavango Delta": {"latitude": -19.0, "description": "Golden wetlands at sunset."},
    "Icelandic Geothermal Spring": {"latitude": 65.0, "description": "Aurora teal against volcanic warmth."},
    "Desert Oasis": {"latitude": 24.0, "description": "Golden sand and turquoise water."},
    "Aurora Borealis": {"latitude": 68.0, "description": "Shifting green, cyan, and violet aurora."},
    "Sakura Twilight": {"latitude": 36.0, "description": "Magenta-pink twilight under blossoms."},
    "Volcanic Lava Tube": {"latitude": 0.0, "description": "Crimson and molten orange glow."},
    "Neon City": {"latitude": 0.0, "description": "Electric magenta, cyan, and blue."},
    "Moon Base": {"latitude": 0.0, "description": "Cool lunar silver with blue shadows."},
    "Lunar Surface": {"latitude": 0.0, "description": "Pale silver, violet, and deep blue."},
    "Mars Horizon": {"latitude": 0.0, "description": "Rust red and burnt orange alien dusk."},
    "Saturn Rings": {"latitude": 0.0, "description": "Gold, champagne, and icy ring light."},
    "Orion Nebula": {"latitude": 0.0, "description": "Violet, rose, and nebula blue."},
    "Andromeda Galaxy": {"latitude": 0.0, "description": "Indigo, magenta, and cosmic cyan."},
    "Deep Space": {"latitude": 0.0, "description": "Midnight blue with ultraviolet accents."},
    "Pulsar": {"latitude": 0.0, "description": "Electric blue and sharp violet energy."},
    "Solar Flare": {"latitude": 0.0, "description": "Solar gold, orange, and red."},
    "Cosmic Rainbow": {"latitude": 0.0, "description": "Full-spectrum color showcase."},
    "Crystal Cavern": {"latitude": 0.0, "description": "Icy cyan and sapphire light through a crystal cavern."},
}

# Expanded locations used by the World selector. These are lighting environments, not biotope claims.
WORLDS.update({
    'Misty Jungle': {"latitude": -2.0, "description": "Atmospheric lighting environment."},
    'Flooded Forest': {"latitude": -4.0, "description": "Atmospheric lighting environment."},
    'River Delta': {"latitude": 1.0, "description": "Atmospheric lighting environment."},
    'Lake Malawi': {"latitude": -10.0, "description": "Atmospheric lighting environment."},
    'Asian Rice Terrace': {"latitude": 15.0, "description": "Atmospheric lighting environment."},
    'Mountain Stream': {"latitude": 48.0, "description": "Atmospheric lighting environment."},
    'Woodland Pond': {"latitude": 44.0, "description": "Atmospheric lighting environment."},
    'Blackwater River': {"latitude": -3.0, "description": "Atmospheric lighting environment."},
    'Open Ocean': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Coral Garden': {"latitude": 8.0, "description": "Atmospheric lighting environment."},
    'Lagoon': {"latitude": 18.0, "description": "Atmospheric lighting environment."},
    'Twilight Zone': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Deep Ocean': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Hydrothermal Vents': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Abyssal Trench': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Crystal Cavern': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Lost Atlantis': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Emerald Sanctuary': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Dragon Lagoon': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Mermaid Kingdom': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Ancient Temple': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Alien Ocean': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Ocean of Glass': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Phantom Reef': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Europa': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Enceladus': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Titan': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Exoplanet Ocean': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
    'Nebula Sea': {"latitude": 0.0, "description": "Atmospheric lighting environment."},
})

# Fluval curves are percentages in white, red, green, blue order.
LIGHTING_PROFILES = {
    "Freshwater": {
        "sunrise": (35, 18, 8, 0), "midday": (65, 35, 18, 0),
        "sunset": (35, 20, 8, 0), "moon": (2, 3, 5, 0),
    },
    "Freshwater Planted": {
        "sunrise": (45, 22, 12, 0), "midday": (85, 55, 28, 0),
        "sunset": (45, 24, 10, 0), "moon": (1, 2, 4, 0),
    },
    "High-Tech Planted": {
        "sunrise": (55, 28, 22, 0), "midday": (95, 68, 48, 0),
        "sunset": (52, 28, 16, 0), "moon": (1, 2, 5, 0),
    },
    "Low-Light Biotope": {
        "sunrise": (24, 16, 12, 0), "midday": (48, 32, 22, 0),
        "sunset": (24, 15, 10, 0), "moon": (1, 2, 3, 0),
    },
    "Blackwater": {
        "sunrise": (22, 20, 8, 0), "midday": (42, 34, 12, 0),
        "sunset": (20, 16, 6, 0), "moon": (1, 1, 2, 0),
    },
    "Reef": {
        "sunrise": (38, 18, 48, 0), "midday": (75, 42, 95, 0),
        "sunset": (38, 18, 55, 0), "moon": (0, 0, 8, 0),
    },
    "Soft Coral Reef": {
        "sunrise": (28, 12, 35, 0), "midday": (58, 26, 72, 0),
        "sunset": (28, 12, 40, 0), "moon": (0, 0, 6, 0),
    },
    "Color Showcase": {
        "sunrise": (42, 32, 30, 8), "midday": (72, 58, 62, 18),
        "sunset": (40, 28, 32, 8), "moon": (1, 2, 6, 0),
    },
    'Low-Tech Planted': {
        "sunrise": (30, 18, 12, 0), "midday": (58, 35, 20, 0),
        "sunset": (30, 18, 10, 0), "moon": (1, 2, 4, 0),
    },
    'Biotope': {
        "sunrise": (28, 18, 12, 0), "midday": (52, 34, 18, 0),
        "sunset": (28, 18, 10, 0), "moon": (1, 2, 3, 0),
    },
    'River Tank': {
        "sunrise": (34, 20, 12, 0), "midday": (62, 38, 22, 0),
        "sunset": (34, 20, 10, 0), "moon": (1, 2, 4, 0),
    },
    'African Cichlid': {
        "sunrise": (40, 24, 14, 0), "midday": (70, 48, 30, 0),
        "sunset": (40, 24, 12, 0), "moon": (1, 2, 5, 0),
    },
    'Goldfish': {
        "sunrise": (30, 18, 10, 0), "midday": (58, 35, 20, 0),
        "sunset": (30, 18, 10, 0), "moon": (1, 2, 3, 0),
    },
    'Discus': {
        "sunrise": (38, 22, 12, 0), "midday": (72, 48, 24, 0),
        "sunset": (38, 22, 10, 0), "moon": (1, 2, 4, 0),
    },
    'Shrimp': {
        "sunrise": (25, 16, 10, 0), "midday": (48, 32, 18, 0),
        "sunset": (25, 16, 8, 0), "moon": (1, 2, 3, 0),
    },
    'Nano Aquarium': {
        "sunrise": (25, 16, 10, 0), "midday": (50, 32, 18, 0),
        "sunset": (25, 16, 8, 0), "moon": (1, 2, 3, 0),
    },
    'Community Tank': {
        "sunrise": (35, 20, 12, 0), "midday": (65, 40, 22, 0),
        "sunset": (35, 20, 10, 0), "moon": (1, 2, 4, 0),
    },
    'Marine': {
        "sunrise": (35, 18, 42, 0), "midday": (70, 38, 82, 0),
        "sunset": (35, 18, 45, 0), "moon": (0, 0, 7, 0),
    },
    'Mixed Reef': {
        "sunrise": (35, 16, 45, 0), "midday": (72, 40, 90, 0),
        "sunset": (35, 16, 48, 0), "moon": (0, 0, 7, 0),
    },
    'Fish-Only Marine': {
        "sunrise": (35, 18, 32, 0), "midday": (65, 35, 65, 0),
        "sunset": (35, 18, 35, 0), "moon": (0, 0, 5, 0),
    },
    'Night Viewing': {
        "sunrise": (1, 2, 4, 0), "midday": (2, 3, 6, 0),
        "sunset": (1, 2, 4, 0), "moon": (0, 0, 2, 0),
    },
    'Maintenance': {
        "sunrise": (0, 0, 0, 0), "midday": (0, 0, 0, 0),
        "sunset": (0, 0, 0, 0), "moon": (0, 0, 0, 0),
    },
    'Acclimation': {
        "sunrise": (8, 4, 3, 0), "midday": (15, 8, 5, 0),
        "sunset": (8, 4, 3, 0), "moon": (0, 0, 1, 0),
    },
    'Observation': {
        "sunrise": (20, 12, 8, 0), "midday": (38, 22, 14, 0),
        "sunset": (20, 12, 8, 0), "moon": (0, 1, 2, 0),
    },
    'Custom': {
        "sunrise": (40, 25, 15, 0), "midday": (65, 45, 25, 0),
        "sunset": (40, 25, 15, 0), "moon": (1, 2, 4, 0),
    },
    'Fluval Only': {
        "sunrise": (40, 24, 16, 0), "midday": (75, 48, 32, 0),
        "sunset": (40, 24, 16, 0), "moon": (1, 2, 5, 0),
    },
    'Glowrium Only': {
        "sunrise": (0, 0, 0, 0), "midday": (0, 0, 0, 0),
        "sunset": (0, 0, 0, 0), "moon": (0, 0, 0, 0),
    },
    'ColorCast Only': {
        "sunrise": (0, 0, 0, 0), "midday": (0, 0, 0, 0),
        "sunset": (0, 0, 0, 0), "moon": (0, 0, 0, 0),
    },
    'Fluval + Glowrium': {
        "sunrise": (38, 22, 16, 0), "midday": (72, 46, 32, 0),
        "sunset": (38, 22, 16, 0), "moon": (1, 2, 5, 0),
    },
    'Fluval + ColorCast': {
        "sunrise": (38, 22, 16, 0), "midday": (72, 46, 32, 0),
        "sunset": (38, 22, 16, 0), "moon": (1, 2, 5, 0),
    },
    'Glowrium + ColorCast': {
        "sunrise": (0, 0, 0, 0), "midday": (0, 0, 0, 0),
        "sunset": (0, 0, 0, 0), "moon": (0, 0, 0, 0),
    },
    'All Three Lights': {
        "sunrise": (40, 24, 18, 0), "midday": (76, 50, 36, 0),
        "sunset": (40, 24, 18, 0), "moon": (1, 2, 5, 0),
    },
    'All Three (Cinema Rim)': {
        "sunrise": (26, 16, 14, 0), "midday": (48, 32, 26, 0),
        "sunset": (26, 16, 14, 0), "moon": (0, 1, 3, 0),
    },
}

WEATHER_OPTIONS = ["Local cycle", "Clear", "Sunny", "Partly cloudy", "Cloudy", "Overcast", "Light Rain", "Rain", "Heavy Rain", "Drizzle", "Rain Shower", "Tropical Rain", "Storm", "Thunderstorm", "Passing Storm", "Fog", "Mist", "Haze", "Wind", "Gusty Wind", "Snow", "Blizzard", "Ice Storm", "Arctic", "Heatwave", "Drought", "Monsoon", "Rainbow", "Clearing Skies", "Weather Transition", "Random Weather"]
PHOTOPERIOD_OPTIONS = ["Natural", "8 hours", "10 hours", "12 hours", "14 hours"]
MOONLIGHT_OPTIONS = [
    "Natural silver", "Blue ice", "Amber cave", "Emerald grotto", "Violet cave",
    "Teal abyss", "Warm moon", "Rose moon", "Red planet", "Indigo night",
    "Cyan glow", "Magenta dream", "Aurora green", "Ultraviolet",
    "New Moon", "Crescent Moon", "Quarter Moon", "Gibbous Moon", "Full Moon",
    "Supermoon", "Blue Moon", "Blood Moon", "Silver Moon", "Arctic Moon",
    "Tropical Moon", "Deep Ocean Moon", "Starlight", "Aurora", "Cosmic Glow", "Abyssal Night",
    "Cave Shaft", "Moonbeam Shaft", "Cenote Beam", "Bioluminescent Tide",
    "Coral Ghost", "Lunar Eclipse", "Volcanic Vent", "Midnight Lagoon", "Off",
]

# Weather-to-moonlight palette: changing Weather applies a compatible night palette.
# This is a one-way recipe link; manual Moonlight changes remain independent until
# Weather is changed again.
WEATHER_MOONLIGHT_MAP = {
    "Local cycle": "Natural silver", "Clear": "Silver Moon", "Sunny": "Warm moon",
    "Partly cloudy": "Crescent Moon", "Cloudy": "Quarter Moon", "Overcast": "New Moon",
    "Light Rain": "Teal abyss", "Rain": "Deep Ocean Moon", "Heavy Rain": "Abyssal Night",
    "Drizzle": "Starlight", "Rain Shower": "Cyan glow", "Tropical Rain": "Tropical Moon",
    "Storm": "Blood Moon", "Thunderstorm": "Indigo night", "Passing Storm": "Blue ice",
    "Fog": "Starlight", "Mist": "Crescent Moon", "Haze": "Natural silver",
    "Wind": "Silver Moon", "Gusty Wind": "Blue ice", "Snow": "Arctic Moon",
    "Blizzard": "New Moon", "Ice Storm": "Blue ice", "Arctic": "Arctic Moon",
    "Heatwave": "Warm moon", "Drought": "Amber cave", "Monsoon": "Deep Ocean Moon",
    "Rainbow": "Aurora", "Clearing Skies": "Gibbous Moon",
    "Weather Transition": "Cosmic Glow", "Random Weather": "Natural silver",
}

FLUVAL_EFFECTS = [
    "Thunderstorm", "Lightning", "Sun and lightning", "Colour's cycle",
    "Mostly sunny", "Partly sunny", "Partly cloudy", "Mostly cloudy",
    "Full moon", "Half moon", "Crescent moon", "off",
]
WEATHER_EFFECTS = {"Storm": "Thunderstorm"}

# Relative brightness for named lunar phases and moonlight looks. New Moon is
# intentionally almost dark; these are visual scene levels, not husbandry/PAR targets.
MOONLIGHT_INTENSITY = {
    "New Moon": 0.02, "Abyssal Night": 0.025, "Starlight": 0.035,
    "Crescent Moon": 0.06, "Indigo night": 0.07, "Blue ice": 0.08,
    "Quarter Moon": 0.10, "Deep Ocean Moon": 0.10, "Violet cave": 0.10,
    "Emerald grotto": 0.10, "Teal abyss": 0.10, "Amber cave": 0.10,
    "Warm moon": 0.10, "Rose moon": 0.10, "Red planet": 0.10,
    "Cyan glow": 0.10, "Magenta dream": 0.10, "Aurora green": 0.10,
    "Ultraviolet": 0.08, "Gibbous Moon": 0.16, "Full Moon": 0.22,
    "Silver Moon": 0.18, "Blue Moon": 0.18, "Blood Moon": 0.16,
    "Arctic Moon": 0.16, "Tropical Moon": 0.14, "Aurora": 0.14,
    "Cosmic Glow": 0.12, "Supermoon": 0.26, "Natural silver": 0.10,
    "Cave Shaft": 0.12, "Moonbeam Shaft": 0.13, "Cenote Beam": 0.12,
    "Bioluminescent Tide": 0.14, "Coral Ghost": 0.11, "Lunar Eclipse": 0.08,
    "Volcanic Vent": 0.10, "Midnight Lagoon": 0.11,
}

MOONLIGHT_RGB = {
    "Natural silver": (160, 185, 225), "Blue ice": (55, 105, 255),
    "Amber cave": (255, 125, 35), "Emerald grotto": (35, 210, 105),
    "Violet cave": (145, 55, 235), "Teal abyss": (0, 190, 195),
    "Warm moon": (255, 190, 115), "Rose moon": (255, 85, 155),
    "Red planet": (235, 45, 25), "Indigo night": (55, 35, 160),
    "Cyan glow": (0, 225, 255), "Magenta dream": (235, 0, 190),
    "Aurora green": (45, 255, 105), "Ultraviolet": (105, 0, 255),
    "Off": None,
    "New Moon": (35, 45, 80), "Crescent Moon": (65, 90, 140), "Quarter Moon": (85, 115, 165),
    "Gibbous Moon": (120, 150, 195), "Full Moon": (160, 185, 225), "Supermoon": (180, 205, 245),
    "Blue Moon": (55, 105, 255), "Blood Moon": (190, 35, 30), "Silver Moon": (175, 195, 220),
    "Arctic Moon": (100, 175, 255), "Tropical Moon": (0, 190, 180), "Deep Ocean Moon": (25, 65, 155),
    "Starlight": (95, 110, 165), "Aurora": (45, 255, 105), "Cosmic Glow": (120, 45, 220), "Abyssal Night": (20, 30, 85),
    "Cave Shaft": (115, 195, 225), "Moonbeam Shaft": (155, 205, 255),
    "Cenote Beam": (35, 220, 195), "Bioluminescent Tide": (0, 200, 255),
    "Coral Ghost": (165, 55, 255), "Lunar Eclipse": (155, 35, 45),
    "Volcanic Vent": (255, 75, 20), "Midnight Lagoon": (15, 125, 195),
}

# World recipes: Fluval multipliers; Glowrium W, B, C, R, V, UVA percentages;
# ColorCast RGB and normal accent intensity. UVA is deliberately conservative.
WORLD_LIGHTING = {
    "Amazon Blackwater": {"fluval": (.68, 1.38, .52, .05), "glowrium": (18, 10, 6, 56, 8, 0), "colorcast": (255, 112, 42), "accent": 65},
    "Tropical Reef": {"fluval": (.88, .55, 1.32, .85), "glowrium": (32, 88, 68, 12, 52, 10), "colorcast": (20, 145, 255), "accent": 82},
    "Yucatan Cenote": {"fluval": (.92, .72, 1.18, .62), "glowrium": (26, 34, 42, 2, 22, 0), "colorcast": (35, 205, 190), "accent": 68},
    "Jungle Stream": {"fluval": (.82, .65, 1.45, .15), "glowrium": (18, 18, 58, 8, 12, 0), "colorcast": (55, 190, 92), "accent": 70},
    "African Rift Lake": {"fluval": (1.12, .88, 1.08, .42), "glowrium": (44, 66, 28, 4, 20, 2), "colorcast": (40, 155, 235), "accent": 72},
    "Temperate Creek": {"fluval": (1.02, 1.08, .92, .26), "glowrium": (38, 32, 16, 8, 10, 0), "colorcast": (150, 205, 125), "accent": 60},
    "Norwegian Fjord": {"fluval": (.72, .40, .88, 1.35), "glowrium": (16, 86, 46, 0, 42, 8), "colorcast": (75, 135, 255), "accent": 76},
    "Antarctic Coast": {"fluval": (.62, .30, .78, 1.48), "glowrium": (10, 92, 38, 0, 54, 10), "colorcast": (125, 190, 255), "accent": 80},
    "Caribbean Lagoon": {"fluval": (1.02, .75, 1.2, .75), "glowrium": (35, 68, 70, 3, 18, 0), "colorcast": (0, 220, 210), "accent": 78},
    "Great Barrier Reef": {"fluval": (1.05, .7, 1.25, .55), "glowrium": (52, 78, 60, 10, 48, 8), "colorcast": (0, 165, 255), "accent": 82},
    "Red Sea": {"fluval": (.85, 1.32, .78, .52), "glowrium": (24, 54, 34, 62, 42, 6), "colorcast": (255, 72, 48), "accent": 80},
    "Kelp Forest": {"fluval": (.9, .82, 1.35, .3), "glowrium": (30, 28, 45, 4, 12, 0), "colorcast": (95, 185, 65), "accent": 68},
    "Bioluminescent Bay": {"fluval": (.65, .6, 1.0, 1.25), "glowrium": (8, 55, 78, 0, 42, 5), "colorcast": (0, 120, 255), "accent": 88},
    "Cherry Blossom Lake": {"fluval": (1.0, 1.12, .92, .35), "glowrium": (42, 28, 18, 35, 20, 0), "colorcast": (255, 125, 185), "accent": 70},
    "Autumn Maple Pond": {"fluval": (1.05, 1.28, .72, .12), "glowrium": (48, 25, 5, 35, 4, 0), "colorcast": (255, 95, 22), "accent": 72},
    "Alpine Glacier Lake": {"fluval": (.9, .72, 1.05, 1.15), "glowrium": (34, 68, 48, 0, 30, 2), "colorcast": (65, 220, 255), "accent": 78},
    "Mediterranean Seagrass": {"fluval": (1.08, .9, 1.12, .3), "glowrium": (48, 38, 28, 5, 12, 0), "colorcast": (75, 190, 145), "accent": 65},
    "Congo Basin": {"fluval": (.78, 1.1, 1.25, .12), "glowrium": (22, 15, 42, 8, 12, 0), "colorcast": (20, 155, 70), "accent": 75},
    "Okavango Delta": {"fluval": (1.15, 1.15, .72, .08), "glowrium": (52, 24, 8, 22, 0, 0), "colorcast": (255, 175, 55), "accent": 70},
    "Icelandic Geothermal Spring": {"fluval": (.9, .7, 1.0, .9), "glowrium": (28, 45, 52, 5, 35, 2), "colorcast": (0, 210, 175), "accent": 80},
    "Desert Oasis": {"fluval": (1.12, 1.18, .82, .12), "glowrium": (55, 32, 8, 24, 0, 0), "colorcast": (255, 195, 75), "accent": 74},
    "Aurora Borealis": {"fluval": (.75, .65, 1.15, 1.0), "glowrium": (8, 38, 60, 0, 62, 0), "colorcast": (35, 255, 105), "accent": 90},
    "Sakura Twilight": {"fluval": (.9, 1.0, .82, .55), "glowrium": (22, 15, 28, 35, 45, 0), "colorcast": (235, 35, 175), "accent": 82},
    "Volcanic Lava Tube": {"fluval": (.6, 1.35, .45, .05), "glowrium": (8, 0, 0, 72, 12, 0), "colorcast": (255, 25, 0), "accent": 88},
    "Neon City": {"fluval": (.65, 1.15, .85, 1.0), "glowrium": (5, 40, 55, 38, 58, 0), "colorcast": (255, 0, 185), "accent": 90},
    "Moon Base": {"fluval": (.85, .72, .92, 1.05), "glowrium": (55, 35, 20, 0, 22, 0), "colorcast": (170, 190, 220), "accent": 72},
    "Lunar Surface": {"fluval": (.78, .65, .85, 1.1), "glowrium": (35, 42, 28, 0, 48, 0), "colorcast": (185, 175, 255), "accent": 75},
    "Mars Horizon": {"fluval": (.68, 1.3, .55, .08), "glowrium": (18, 4, 0, 65, 12, 0), "colorcast": (235, 65, 18), "accent": 86},
    "Saturn Rings": {"fluval": (1.15, 1.05, .78, .45), "glowrium": (65, 35, 8, 18, 20, 0), "colorcast": (255, 205, 105), "accent": 82},
    "Orion Nebula": {"fluval": (.72, .8, .9, 1.1), "glowrium": (12, 38, 35, 18, 72, 0), "colorcast": (145, 45, 235), "accent": 90},
    "Andromeda Galaxy": {"fluval": (.75, .72, 1.05, 1.1), "glowrium": (8, 48, 45, 32, 62, 0), "colorcast": (195, 35, 220), "accent": 92},
    "Deep Space": {"fluval": (.55, .52, .75, 1.3), "glowrium": (0, 35, 22, 0, 75, 8), "colorcast": (35, 35, 145), "accent": 82},
    "Pulsar": {"fluval": (.6, .7, .8, 1.25), "glowrium": (0, 65, 22, 0, 78, 0), "colorcast": (65, 35, 255), "accent": 95},
    "Solar Flare": {"fluval": (1.15, 1.3, .62, .05), "glowrium": (42, 10, 0, 75, 0, 0), "colorcast": (255, 125, 0), "accent": 92},
    "Cosmic Rainbow": {"fluval": (1.0, 1.0, 1.0, 1.0), "glowrium": (42, 48, 42, 42, 48, 2), "colorcast": (255, 0, 255), "accent": 95},
    "Crystal Cavern": {"fluval": (.92, .72, 1.05, 1.08), "glowrium": (24, 58, 42, 2, 38, 0), "colorcast": (120, 210, 255), "accent": 68},

    "Deep Ocean": {"fluval": (.35, .15, .65, 1.45), "glowrium": (4, 88, 72, 0, 58, 8), "colorcast": (10, 65, 220), "accent": 82},
    "Exoplanet Ocean": {"fluval": (.45, .35, 1.25, 1.30), "glowrium": (6, 48, 88, 12, 72, 14), "colorcast": (0, 215, 175), "accent": 86},
    "Woodland Pond": {"fluval": (.85, .95, 1.38, .12), "glowrium": (24, 14, 42, 18, 8, 0), "colorcast": (65, 185, 75), "accent": 68},
    "Mountain Stream": {"fluval": (1.05, .72, 1.15, .92), "glowrium": (32, 62, 68, 4, 22, 0), "colorcast": (70, 200, 255), "accent": 74},
    "Misty Jungle": {"fluval": (.75, .85, 1.42, .18), "glowrium": (18, 22, 54, 10, 14, 0), "colorcast": (45, 205, 105), "accent": 72},
    "Coral Garden": {"fluval": (.95, 1.28, .85, .75), "glowrium": (28, 64, 52, 54, 48, 8), "colorcast": (255, 110, 130), "accent": 82},
    "Lagoon": {"fluval": (.92, .55, 1.25, .95), "glowrium": (22, 68, 84, 0, 26, 2), "colorcast": (0, 230, 215), "accent": 80},
    "Dragon Lagoon": {"fluval": (.55, 1.45, .35, .25), "glowrium": (6, 14, 8, 82, 42, 6), "colorcast": (255, 35, 25), "accent": 88},
    "Mermaid Kingdom": {"fluval": (.82, .65, 1.15, 1.15), "glowrium": (18, 72, 82, 18, 56, 6), "colorcast": (40, 225, 235), "accent": 84},
    "Europa": {"fluval": (.72, .35, .85, 1.42), "glowrium": (16, 84, 68, 0, 48, 10), "colorcast": (125, 215, 255), "accent": 80},
    "Titan": {"fluval": (.78, 1.38, .68, .08), "glowrium": (18, 12, 8, 68, 18, 0), "colorcast": (255, 145, 35), "accent": 82},
    "Nebula Sea": {"fluval": (.52, .85, .55, 1.35), "glowrium": (6, 58, 38, 36, 84, 12), "colorcast": (175, 55, 255), "accent": 90},
    "Emerald Sanctuary": {"fluval": (.78, .55, 1.45, .35), "glowrium": (16, 28, 74, 4, 18, 0), "colorcast": (15, 215, 110), "accent": 78},
    "Flooded Forest": {"fluval": (.80, .92, 1.32, .22), "glowrium": (20, 24, 52, 16, 12, 0), "colorcast": (60, 195, 130), "accent": 72},
    "Abyssal Trench": {"fluval": (.28, .12, .45, 1.48), "glowrium": (2, 86, 48, 0, 68, 12), "colorcast": (15, 35, 195), "accent": 84},
    "Twilight Zone": {"fluval": (.48, .55, .62, 1.32), "glowrium": (6, 68, 44, 14, 76, 10), "colorcast": (110, 55, 235), "accent": 82},
    "Ocean of Glass": {"fluval": (.95, .95, 1.15, 1.15), "glowrium": (24, 68, 68, 34, 62, 6), "colorcast": (185, 130, 255), "accent": 88},

}

# Freshwater deliberately disables Glowrium; planted mode enables it.
# These values are master intensity multipliers for the selected world spectrum.
GLOWRIUM_PROFILE_INTENSITY = {
    "Freshwater": 0,
    "Freshwater Planted": 45,
    "High-Tech Planted": 65,
    "Low-Light Biotope": 20,
    "Blackwater": 18,
    "Reef": 100,
    "Soft Coral Reef": 72,
    "Color Showcase": 85,
    'Low-Tech Planted': 35,
    'Biotope': 20,
    'River Tank': 35,
    'African Cichlid': 50,
    'Goldfish': 25,
    'Discus': 45,
    'Shrimp': 20,
    'Nano Aquarium': 20,
    'Community Tank': 35,
    'Marine': 70,
    'Mixed Reef': 85,
    'Fish-Only Marine': 55,
    'Night Viewing': 0,
    'Maintenance': 0,
    'Acclimation': 0,
    'Observation': 15,
    'Custom': 45,
    'Fluval Only': 0,
    'Glowrium Only': 85,
    'ColorCast Only': 0,
    'Fluval + Glowrium': 70,
    'Fluval + ColorCast': 0,
    'Glowrium + ColorCast': 80,
    'All Three Lights': 75,
    'All Three (Cinema Rim)': 45,
}

# Aquarium Lighting 3.0 creative layer. These controls modify the active world;
# they never replace its underlying fixture palette.
ATMOSPHERE_OPTIONS = ["Natural", "God Rays", "Caustics", "Water Haze", "Depth Shift", "Surface Ripple", "Cloud Shadows", "Sun Breaks", "Foggy Morning", "Golden Hour", "Twilight", "Underwater Particles", "Clear Air", "Mist", "Morning Fog", "Dense Fog", "Haze", "Humid", "Tropical Air", "Dusty Sunlight", "Volumetric Rays", "Soft Diffusion", "Dramatic Contrast", "Dreamlike", "Ethereal", "Deep Shadow", "Celestial", "Arctic Haze", "Jungle Mist", "Underwater Caustics", "Candlelit", "Aurora Atmosphere", "Alien Atmosphere", "Cinematic", "Surreal"]
MOOD_OPTIONS = ["Natural", "Relax", "Dramatic", "Dream", "Nature", "Focus", "Night", "Romantic", "Energetic", "Deep Ocean", "Tropical", "Sci-Fi", "Meditative", "Aquarium Gallery", "Peaceful", "Serene", "Relaxing", "Dreamy", "Meditative Calm", "Warm", "Cozy", "Mysterious", "Melancholy", "Tense", "Epic", "Adventurous", "Wonder", "Nostalgic", "Enchanted", "Haunting", "Alien", "Futuristic", "Playful", "Vibrant", "Minimalist", "Midnight Calm"]
DIRECTOR_OPTIONS = ["Natural", "Cinematic", "Vibrant", "Dream", "Dark", "Alien", "Relaxing", "Focus", "Custom", "Auto Director", "Nature Documentary", "Fantasy", "Science Fiction", "Ambient", "Minimalist", "Dramatic", "Dreamscape", "Explorer", "Wildlife Observer", "Storyteller", "Weather Director", "Space Director", "Color Artist", "Night Director", "Chaos Mode", "Manual Director"]
EVENT_OPTIONS = ["Off", "Thunderstorm", "First Light", "Eclipse", "Aurora", "Meteor Shower", "Supernova", "Solar Flare", "Comet Flyby", "Volcanic Eruption", "Underwater Earthquake", "Fog Rolling In", "Tropical Squall", "Lightning Strike", "Passing Storm", "Shooting Star", "Bioluminescent Bloom", "Deep Ocean Pulse", "Alien Signal", "Firefly Swarm", "Cosmic Drift", "Fog Surge", "Wave of Light", "Prism Burst", "Dragon's Breath", "Energy Field", "Blackout"]
TIME_MACHINE_OPTIONS = ["Off", "Prehistoric Earth", "Ancient Ocean", "Ice Age", "Ancient World", "Future Earth", "Alien Planet", "Orbital Station", "Real Time", "Sunrise", "Early Dawn", "Civil Twilight", "Golden Morning", "Morning", "Solar Noon", "High Noon", "Afternoon", "Golden Hour", "Sunset", "Civil Dusk", "Blue Hour", "Twilight", "Midnight", "Deep Night", "Moonrise", "Moonset", "Polar Day", "Polar Night", "24-Hour Cycle", "Fast Forward Day", "Slow Motion Day"]
SEASON_OPTIONS = ["Off", "Spring", "Summer", "Autumn", "Winter", "Halloween", "Christmas", "Valentine's Day", "New Year", "Fourth of July", "Earth Day"]

# Original custom palette presets for Spectrum Explorer.
SPECTRUM_PRESETS = {
    "Arctic Glow": (70, 165, 255), "Tropical Turquoise": (0, 220, 195),
    "Amber Tannin": (255, 132, 45), "Aurora": (55, 255, 130),
    "Nebula": (165, 55, 235), "Rose Twilight": (255, 75, 165),
    "Deep Ocean": (15, 65, 190), "Solar Gold": (255, 185, 55),
    "Natural Daylight": (235, 220, 190), "Warm Sun": (255, 185, 110), "Cool Sun": (180, 220, 255),
    "Golden Hour": (255, 155, 55), "Sunset": (255, 70, 30), "Sunrise": (255, 110, 95),
    "Twilight": (105, 70, 175), "Moonlight": (100, 140, 210), "Forest Green": (30, 150, 55),
    "Amazon Green": (15, 110, 40), "River Blue": (30, 120, 210), "Tropical Reef": (0, 170, 255),
    "Coral": (255, 95, 70), "Full Spectrum": (210, 180, 255), "Rainbow": (255, 0, 150),
    "Red": (255, 0, 0), "Orange": (255, 85, 0), "Yellow": (255, 220, 0), "Green": (0, 255, 0),
    "Cyan": (0, 255, 255), "Blue": (0, 80, 255), "Indigo": (75, 0, 180), "Violet": (145, 0, 255),
    "Magenta": (255, 0, 220), "Pink": (255, 100, 180), "Turquoise": (0, 210, 180), "Teal": (0, 145, 145),
    "Ice Blue": (120, 210, 255), "Emerald": (0, 190, 85), "Amber": (255, 165, 35), "Crimson": (185, 0, 30),
    "Lavender": (180, 145, 255), "Cyberpunk": (255, 0, 185), "Synthwave": (235, 40, 145), "Neon": (0, 255, 210),
    "Electric": (30, 100, 255), "Ultraviolet": (105, 0, 255), "Plasma": (255, 35, 100), "Cosmic": (120, 40, 200),
    "Alien": (45, 230, 115), "Bioluminescence": (0, 145, 255), "Chromatic": (255, 60, 180),
    "Blacklight": (95, 0, 220), "Prism": (220, 130, 255), "Iridescent": (80, 220, 220),
    "Monochrome": (170, 170, 170), "Silver": (190, 205, 220), "White": (255, 255, 255),
    "Warm White": (255, 210, 160), "Cool White": (190, 225, 255), "Candlelight": (255, 125, 40),
    "Firelight": (255, 65, 10), "Storm": (55, 85, 155), "Lightning": (205, 225, 255), "Deep Shadow": (25, 35, 65),
}

# Mood multipliers affect overall output intensity only; world hue remains intact.
MOOD_INTENSITY = {"Natural": 1.0, "Relax": .55, "Dramatic": .9, "Dream": .72, "Nature": .9, "Focus": .8, "Night": .22, "Romantic": .48, "Energetic": 1.0, "Deep Ocean": .42, "Tropical": .95, "Sci-Fi": .85, "Meditative": .35, "Aquarium Gallery": .8}
DIRECTOR_INTENSITY = {"Natural": 1.0, "Cinematic": .82, "Vibrant": 1.0, "Dream": .72, "Dark": .35, "Alien": .8, "Relaxing": .48, "Focus": .72, "Custom": 1.0}

SCENE_OPTIONS = ['Amazon Blackwater', 'Abyssal Dream', 'Alien Horizon', 'Tropical Paradise', 'Frozen Planet', 'Woodland Dawn', 'Mossy Creek', 'Rainforest Canopy', 'Coral Sunrise', 'Blue Lagoon', 'Midnight Reef', 'Crystal Waters', 'Dragon Lair', 'Mermaid Garden', 'Europa Ice', 'Titan Haze', 'Nebula Drift', 'Starfield', 'Rainbow Ocean', 'Electric Blue', 'Ultraviolet Garden', 'Neon Lagoon', 'Golden Water', 'Emerald Dream', 'Pink Nebula', 'Cave Shaft', 'Bioluminescent Tide', 'Volcanic Vent']
DAY_PROGRAM_OPTIONS = [
    "Amazon Blackwater", "Abyssal Dream", "Alien Horizon", "Tropical Paradise",
    "Frozen Planet", "Woodland Dawn", "Mossy Creek", "Rainforest Canopy",
    "Coral Sunrise", "Blue Lagoon", "Midnight Reef", "Crystal Waters",
    "Dragon Lair", "Mermaid Garden", "Europa Ice", "Titan Haze",
    "Nebula Drift", "Starfield", "Rainbow Ocean", "Electric Blue",
    "Cave Shaft", "Bioluminescent Tide", "Volcanic Vent",
]

SCENE_PRESETS = {'Amazon Blackwater': {'world': 'Amazon Blackwater', 'weather': 'Rain', 'atmosphere': 'Jungle Mist', 'mood': 'Mysterious', 'spectrum_preset': 'Amber Tannin'}, 'Abyssal Dream': {'world': 'Deep Ocean', 'weather': 'Clear', 'atmosphere': 'Ethereal', 'mood': 'Dream', 'spectrum_preset': 'Deep Ocean'}, 'Alien Horizon': {'world': 'Exoplanet Ocean', 'weather': 'Clear', 'atmosphere': 'Alien Atmosphere', 'mood': 'Sci-Fi', 'spectrum_preset': 'Alien'}, 'Tropical Paradise': {'world': 'Tropical Reef', 'weather': 'Clear', 'atmosphere': 'Clear Air', 'mood': 'Relax', 'spectrum_preset': 'Tropical Turquoise'}, 'Frozen Planet': {'world': 'Antarctic Coast', 'weather': 'Cloudy', 'atmosphere': 'Arctic Haze', 'mood': 'Serene', 'spectrum_preset': 'Arctic Glow'}, 'Woodland Dawn': {'world': 'Woodland Pond', 'weather': 'Clear', 'atmosphere': 'God Rays', 'mood': 'Wonder', 'spectrum_preset': 'Forest Green'}, 'Mossy Creek': {'world': 'Mountain Stream', 'weather': 'Clear', 'atmosphere': 'Soft Diffusion', 'mood': 'Peaceful', 'spectrum_preset': 'Emerald'}, 'Rainforest Canopy': {'world': 'Misty Jungle', 'weather': 'Rain', 'atmosphere': 'Jungle Mist', 'mood': 'Nature', 'spectrum_preset': 'Amazon Green'}, 'Coral Sunrise': {'world': 'Coral Garden', 'weather': 'Clear', 'atmosphere': 'Golden Hour', 'mood': 'Wonder', 'spectrum_preset': 'Sunrise'}, 'Blue Lagoon': {'world': 'Lagoon', 'weather': 'Clear', 'atmosphere': 'Volumetric Rays', 'mood': 'Relaxing', 'spectrum_preset': 'Tropical Turquoise'}, 'Midnight Reef': {'world': 'Tropical Reef', 'weather': 'Cloudy', 'atmosphere': 'Twilight', 'mood': 'Midnight Calm', 'spectrum_preset': 'Deep Ocean'}, 'Crystal Waters': {'world': 'Crystal Cavern', 'weather': 'Clear', 'atmosphere': 'Ethereal', 'mood': 'Enchanted', 'spectrum_preset': 'Ice Blue'}, 'Dragon Lair': {'world': 'Dragon Lagoon', 'weather': 'Clear', 'atmosphere': 'Dramatic Contrast', 'mood': 'Epic', 'spectrum_preset': 'Crimson'}, 'Mermaid Garden': {'world': 'Mermaid Kingdom', 'weather': 'Clear', 'atmosphere': 'Underwater Caustics', 'mood': 'Dreamy', 'spectrum_preset': 'Turquoise'}, 'Europa Ice': {'world': 'Europa', 'weather': 'Clear', 'atmosphere': 'Arctic Haze', 'mood': 'Sci-Fi', 'spectrum_preset': 'Ice Blue'}, 'Titan Haze': {'world': 'Titan', 'weather': 'Cloudy', 'atmosphere': 'Alien Atmosphere', 'mood': 'Alien', 'spectrum_preset': 'Amber Tannin'}, 'Nebula Drift': {'world': 'Nebula Sea', 'weather': 'Clear', 'atmosphere': 'Celestial', 'mood': 'Dream', 'spectrum_preset': 'Nebula'}, 'Starfield': {'world': 'Deep Space', 'weather': 'Clear', 'atmosphere': 'Deep Shadow', 'mood': 'Midnight Calm', 'spectrum_preset': 'Cosmic'}, 'Rainbow Ocean': {'world': 'Cosmic Rainbow', 'weather': 'Clear', 'atmosphere': 'Cinematic', 'mood': 'Vibrant', 'spectrum_preset': 'Rainbow'}, 'Electric Blue': {'world': 'Pulsar', 'weather': 'Clear', 'atmosphere': 'Alien Atmosphere', 'mood': 'Futuristic', 'spectrum_preset': 'Electric'}, 'Ultraviolet Garden': {'world': 'Bioluminescent Bay', 'weather': 'Clear', 'atmosphere': 'Celestial', 'mood': 'Mysterious', 'spectrum_preset': 'Ultraviolet'}, 'Neon Lagoon': {'world': 'Neon City', 'weather': 'Clear', 'atmosphere': 'Cinematic', 'mood': 'Futuristic', 'spectrum_preset': 'Neon'}, 'Golden Water': {'world': 'Desert Oasis', 'weather': 'Clear', 'atmosphere': 'Golden Hour', 'mood': 'Warm', 'spectrum_preset': 'Solar Gold'}, 'Emerald Dream': {'world': 'Emerald Sanctuary', 'weather': 'Clear', 'atmosphere': 'Dreamlike', 'mood': 'Enchanted', 'spectrum_preset': 'Emerald'}, 'Pink Nebula': {'world': 'Orion Nebula', 'weather': 'Clear', 'atmosphere': 'Celestial', 'mood': 'Dreamy', 'spectrum_preset': 'Rose Twilight'}}

# Keep scene presets and runtime world recipes in sync, including future additions.
for _scene_data in SCENE_PRESETS.values():
    _scene_world = _scene_data.get("world")
    if _scene_world:
        WORLDS.setdefault(_scene_world, {"latitude": 0.0, "description": "Atmospheric lighting environment."})
        WORLD_LIGHTING.setdefault(_scene_world, {"fluval": (1.0, 1.0, 1.0, 1.0), "glowrium": (28, 42, 36, 4, 24, 0), "colorcast": (120, 190, 225), "accent": 65})
for _world_name in WORLDS:
    WORLD_LIGHTING.setdefault(_world_name, {"fluval": (1.0, 1.0, 1.0, 1.0), "glowrium": (28, 42, 36, 4, 24, 0), "colorcast": (120, 190, 225), "accent": 65})


# Motion Engine: coordinated, time-based accent motion. Fluval remains governed by
# its daily schedule/native effects; animation writes are restricted to ColorCast
# and Glowrium, and are suppressed during blackout/storm/cinematic events.
MOTION_MODE_OPTIONS = ["Off", "Subtle", "Natural", "Cinematic", "Dynamic", "Custom"]
ANIMATION_OPTIONS = [
    "Scene Motion", "Water Shimmer", "Caustic Ripple", "Wave Sweep", "Current Drift",
    "Color Drift", "Spectrum Sweep", "Rolling Gradient", "Color Morph", "Prism Rotation",
    "Breathing Glow", "Soft Pulse", "Deep Glow", "Aurora Flow", "Bioluminescent Wave",
    "Starlight Twinkle", "Cosmic Drift", "Firefly Glow", "Mist Drift", "Sunlight Breakthrough",
    "Cave Shimmer", "Tidal Surge",
]

# Additional coordinated experiences. Scene presets set creative layers and motion;
# component selectors remain editable after the scene is applied.
SCENE_PRESETS.update({
    "Woodland Rain": {"world": "Woodland Pond", "weather": "Rain", "atmosphere": "Foggy Morning", "mood": "Nature", "spectrum_preset": "Forest Green", "animation": "Water Shimmer", "motion_mode": "Natural"},
    "Hidden Waterfall": {"world": "Mountain Stream", "weather": "Rain Shower", "atmosphere": "Surface Ripple", "mood": "Peaceful", "spectrum_preset": "River Blue", "animation": "Wave Sweep", "motion_mode": "Natural"},
    "Misty Morning": {"world": "Flooded Forest", "weather": "Fog", "atmosphere": "Water Haze", "mood": "Dream", "spectrum_preset": "Emerald", "animation": "Mist Drift", "motion_mode": "Subtle"},
    "Golden Delta": {"world": "Okavango Delta", "weather": "Sunny", "atmosphere": "Golden Hour", "mood": "Warm", "spectrum_preset": "Solar Gold", "animation": "Color Drift", "motion_mode": "Natural"},
    "Jungle Rain": {"world": "Misty Jungle", "weather": "Tropical Rain", "atmosphere": "Jungle Mist", "mood": "Mysterious", "spectrum_preset": "Amazon Green", "animation": "Water Shimmer", "motion_mode": "Cinematic"},
    "Congo Emerald": {"world": "Congo Basin", "weather": "Cloudy", "atmosphere": "Deep Shadow", "mood": "Enchanted", "spectrum_preset": "Emerald", "animation": "Breathing Glow", "motion_mode": "Subtle"},
    "Coral Reef Dream": {"world": "Great Barrier Reef", "weather": "Sunny", "atmosphere": "Underwater Caustics", "mood": "Dreamy", "spectrum_preset": "Coral", "animation": "Caustic Ripple", "motion_mode": "Natural"},
    "Lagoon Breeze": {"world": "Caribbean Lagoon", "weather": "Partly cloudy", "atmosphere": "Soft Diffusion", "mood": "Relaxing", "spectrum_preset": "Tropical Turquoise", "animation": "Current Drift", "motion_mode": "Subtle"},
    "Kelp Garden": {"world": "Kelp Forest", "weather": "Clearing Skies", "atmosphere": "Volumetric Rays", "mood": "Wonder", "spectrum_preset": "Forest Green", "animation": "Wave Sweep", "motion_mode": "Natural"},
    "Blue Abyss": {"world": "Deep Ocean", "weather": "Clear", "atmosphere": "Deep Shadow", "mood": "Deep Ocean", "spectrum_preset": "Deep Ocean", "animation": "Bioluminescent Wave", "motion_mode": "Cinematic"},
    "Whale Fall": {"world": "Abyssal Trench", "weather": "Clear", "atmosphere": "Deep Shadow", "mood": "Meditative", "spectrum_preset": "Bioluminescence", "animation": "Deep Glow", "motion_mode": "Subtle"},
    "Jellyfish Drift": {"world": "Twilight Zone", "weather": "Clear", "atmosphere": "Ethereal", "mood": "Dream", "spectrum_preset": "Violet", "animation": "Breathing Glow", "motion_mode": "Cinematic"},
    "Aurora Lagoon": {"world": "Aurora Borealis", "weather": "Clear", "atmosphere": "Aurora Atmosphere", "mood": "Wonder", "spectrum_preset": "Aurora", "animation": "Aurora Flow", "motion_mode": "Cinematic"},
    "Firefly Forest": {"world": "Emerald Sanctuary", "weather": "Mist", "atmosphere": "Jungle Mist", "mood": "Enchanted", "spectrum_preset": "Emerald", "animation": "Firefly Glow", "motion_mode": "Natural"},
    "Prismatic Tide": {"world": "Ocean of Glass", "weather": "Clear", "atmosphere": "Cinematic", "mood": "Vibrant", "spectrum_preset": "Prism", "animation": "Prism Rotation", "motion_mode": "Dynamic"},
    "Solar Winds": {"world": "Solar Flare", "weather": "Clearing Skies", "atmosphere": "Celestial", "mood": "Epic", "spectrum_preset": "Solar Gold", "animation": "Spectrum Sweep", "motion_mode": "Dynamic"},
    "Cosmic Bloom": {"world": "Andromeda Galaxy", "weather": "Clear", "atmosphere": "Dreamlike", "mood": "Dream", "spectrum_preset": "Nebula", "animation": "Color Morph", "motion_mode": "Cinematic"},
    "Neon Pulse": {"world": "Neon City", "weather": "Clear", "atmosphere": "Alien Atmosphere", "mood": "Futuristic", "spectrum_preset": "Neon", "animation": "Soft Pulse", "motion_mode": "Dynamic"},
    "Lava & Ice": {"world": "Volcanic Lava Tube", "weather": "Clear", "atmosphere": "Dramatic Contrast", "mood": "Epic", "spectrum_preset": "Crimson", "animation": "Color Drift", "motion_mode": "Cinematic"},
    "Moonlit Ice": {"world": "Europa", "weather": "Clear", "atmosphere": "Arctic Haze", "mood": "Midnight Calm", "spectrum_preset": "Ice Blue", "animation": "Starlight Twinkle", "motion_mode": "Subtle"},
    "Titan Sunset": {"world": "Titan", "weather": "Haze", "atmosphere": "Alien Atmosphere", "mood": "Mysterious", "spectrum_preset": "Amber Tannin", "animation": "Rolling Gradient", "motion_mode": "Natural"},
    "Cave Shaft": {"world": "Crystal Cavern", "weather": "Clear", "atmosphere": "Deep Shadow", "mood": "Mysterious", "spectrum_preset": "Ice Blue", "animation": "Cave Shimmer", "motion_mode": "Natural"},
    "Bioluminescent Tide": {"world": "Bioluminescent Bay", "weather": "Clear", "atmosphere": "Aurora Atmosphere", "mood": "Deep Ocean", "spectrum_preset": "Bioluminescence", "animation": "Bioluminescent Wave", "motion_mode": "Cinematic"},
    "Volcanic Vent": {"world": "Red Sea", "weather": "Heatwave", "atmosphere": "Dramatic Contrast", "mood": "Epic", "spectrum_preset": "Firelight", "animation": "Deep Glow", "motion_mode": "Cinematic"},
})
SCENE_OPTIONS.extend([name for name in SCENE_PRESETS if name not in SCENE_OPTIONS])

# Give the original scenes a coordinated motion recipe as well.
_SCENE_MOTION_DEFAULTS = {
    "Amazon Blackwater": ("Water Shimmer", "Natural"), "Abyssal Dream": ("Deep Glow", "Subtle"),
    "Alien Horizon": ("Color Morph", "Cinematic"), "Tropical Paradise": ("Caustic Ripple", "Natural"),
    "Frozen Planet": ("Mist Drift", "Subtle"), "Woodland Dawn": ("Sunlight Breakthrough", "Natural"),
    "Mossy Creek": ("Current Drift", "Natural"), "Rainforest Canopy": ("Water Shimmer", "Natural"),
    "Coral Sunrise": ("Color Drift", "Natural"), "Blue Lagoon": ("Wave Sweep", "Natural"),
    "Midnight Reef": ("Deep Glow", "Subtle"), "Crystal Waters": ("Prism Rotation", "Cinematic"),
    "Dragon Lair": ("Soft Pulse", "Cinematic"), "Mermaid Garden": ("Breathing Glow", "Natural"),
    "Europa Ice": ("Starlight Twinkle", "Subtle"), "Titan Haze": ("Rolling Gradient", "Natural"),
    "Nebula Drift": ("Cosmic Drift", "Cinematic"), "Starfield": ("Starlight Twinkle", "Subtle"),
    "Rainbow Ocean": ("Spectrum Sweep", "Dynamic"), "Electric Blue": ("Soft Pulse", "Dynamic"),
    "Ultraviolet Garden": ("Bioluminescent Wave", "Cinematic"), "Neon Lagoon": ("Color Morph", "Dynamic"),
    "Golden Water": ("Color Drift", "Natural"), "Emerald Dream": ("Breathing Glow", "Natural"),
    "Pink Nebula": ("Rolling Gradient", "Cinematic"),
    "Cave Shaft": ("Cave Shimmer", "Natural"), "Bioluminescent Tide": ("Bioluminescent Wave", "Cinematic"), "Volcanic Vent": ("Deep Glow", "Cinematic"),
}
for _scene, (_animation, _mode) in _SCENE_MOTION_DEFAULTS.items():
    SCENE_PRESETS[_scene].setdefault("animation", _animation)
    SCENE_PRESETS[_scene].setdefault("motion_mode", _mode)
