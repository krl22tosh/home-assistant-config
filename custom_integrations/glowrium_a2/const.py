"""Constants for the Glowrium A2 integration."""

DOMAIN = "glowrium_a2"

CMD_UUID = "facebd01-7261-6262-6974-696f74626c65"
NOTIFY_UUID = "facebd02-7261-6262-6974-696f74626c65"

# Zone 1 channel keys. Keys 24-29 mirror these on the light, so we ignore them.
CHANNELS = {
    12: "Red",
    13: "Cyan",
    14: "Blue",
    15: "White",
    16: "UVA",
    17: "Violet",
}
KEY_TEMP = 2  # water temperature in tenths of a degree C (249 = 24.9 C)

RECONNECT_DELAY = 15
