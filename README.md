# Home Assistant Packages & Custom Integrations

Collection of Home Assistant custom integrations, YAML packages, and Lovelace dashboards.

## Custom Integrations
- `aquarium_lighting_v2` (v3.3.21) — Aquarium lighting schedule and controller (newer than standalone `Aquarium_OS_3.3.18`)
- `freshrss` (v1.1.0) — FreshRSS Google Reader API integration & custom panel
- `glowrium_a2` (v0.1.0) — Glowrium A2 Reef Light Bluetooth integration
- `romm` (v1.0.0) — RomM (ROM Manager) integration & dashboard card/panel
- `starfall` (v1.9.0) — STARFALL 12.16.4 Command Bridge with Living Frontier, independent civilization, and economy sensors
- `subwave_radio` (v1.0.0) — SUB/WAVE Radio integration

## Structure
- `custom_integrations/` — Copy desired folders into Home Assistant `config/custom_components/`
- `packages/` — 32 YAML automation & helper packages (lighting, climate, notifications, security, weather, media, aquarium)
- `dashboards/` — 43 Lovelace dashboard definitions

## Restore from GitHub
The packages deploy as-is; site-specific values live in `secrets.yaml`
(gitignored) or are read from `zone.home` at runtime.

1. Copy `packages/` into your Home Assistant config directory and make sure
   `configuration.yaml` loads them, e.g.
   `homeassistant: packages: !include_dir_named packages`.
2. Copy each folder you want from `custom_integrations/` into
   `config/custom_components/` (note the rename), then restart and add the
   integrations under Settings → Devices & services.
3. Copy `secrets.example.yaml` to `secrets.yaml` in the config directory and
   fill in the five real values (`directcast_webhook_id`,
   `notify_phone_1_service`, `notify_phone_2_service`, `jellyfin_server_url`,
   `muse_bridge_webhook_id`).
   The example file says where to read each value from a live install.
   Never commit `secrets.yaml`.
4. Set your home zone location (Settings → Areas, labels & zones → Zones →
   Home). The weather package reads latitude/longitude from `zone.home`
   for NWS alerts, USGS earthquakes, and the ISS pass check — no
   coordinates are stored in the repo.
5. Run a config check (Developer Tools → YAML → Check configuration),
   then reload YAML or restart.

Dashboards are storage-mode JSON and cannot use `!secret`, so these are the
only manual substitutions on restore:
- `dashboards/lovelace.test_2` — replace `person.member_1` / `person.member_2`
  with your person entities.
- `dashboards/lovelace.dashboard_entertainment` — replace `YOUR_HA_HOST` and
  `YOUR_DIRECTCAST_WEBHOOK_ID` in the instructional webhook text.
- `dashboards/lovelace.dashboard_server` — replace `YOUR_NODE_BETA_IP` in the
  Node Beta heading.

## Muse Bridge phone alerts (glasses mirror)
`packages/muse_bridge_phone_alerts.yaml` closes the alert loop to the
phone: Muse Bridge POSTs alert JSON to its configured webhook URL, so
point that URL back at Home Assistant itself and the automation turns
each alert into a phone notification (channel "Muse Bridge"), which
the glasses mirror. The email leg to Muse runs independently.

1. Generate a random 32+ character ID and add it to `secrets.yaml` as
   `muse_bridge_webhook_id` (see `secrets.example.yaml`). It is the only
   credential on the endpoint — treat it like a password.
2. Deploy the package, config check, reload automations or restart.
3. In the Muse Bridge integration options, set the webhook URL to
   `https://<your HA host>/api/webhook/<muse_bridge_webhook_id>`.
4. Test with the `muse_bridge.send_alert` action; the phone (and
   glasses, if they mirror phone notifications) should show the alert.
   High/urgent priorities arrive with high importance; "ask" payloads
   are ignored so questions do not echo as notifications.

## Human–AI Collaboration & Credits

This repository is maintained through a human-directed collaboration between its creator and AI development tools.

The project creator sets the goals and requirements for Home Assistant integrations, automations, packages, and dashboards; supplies system-specific context and feedback; evaluates behavior; and decides which changes are accepted. AI tools assist with configuration and integration development, dashboard and automation design, troubleshooting, and test improvements.

The result is a collaboratively developed configuration: the creator provides the direction, operational requirements, and final judgment, while AI tools support implementation and iteration. Changes intended for a live Home Assistant installation should be reviewed and tested before deployment.

## Full config backup (2026-12-28 export)

This repo is now also a sanitized, restorable backup of the live install:

- `configuration.yaml`, `automations.yaml`, `scripts.yaml`, `scenes.yaml`
- `packages/` (39 live packages), `dashboards/` (41 storage-mode dashboards)
- `automations/`, `shell_commands/`, `docker/`, `themes/`, `blueprints/`
- `esphome/` — Bluetooth proxy device YAMLs (wifi/API/OTA secrets redacted
  or `!secret`; re-enter on restore)
- `backup/custom_components.json` — all 115 installed custom components
  with versions (reinstall via HACS/Marketplace; Karl's own integrations
  live in `custom_integrations/` and their split repos)
- `backup/registries.json` — sanitized areas/labels/categories, device and
  entity registry summary (names/platforms/areas), dashboard registry.
  Reference for rebuilding areas/devices; not a drop-in `.storage` restore.
- Root dashboard YAMLs: `presence_dashboard.yaml`,
  `weather_alerts_dashboard.yaml`, `sports_dashboard.yaml`
  (sports file has a pre-existing indentation error live; kept as-is).

### Intentionally excluded — never commit these
`secrets.yaml` (see `secrets.example.yaml` for key names), config entries
and integration credentials (`.storage/core.config_entries`), auth/users,
long-lived tokens, webhook IDs, API keys, cookies/certs/keys, recorder
database and history, `.storage` runtime state. A full Home Assistant
backup (.tar) contains credentials and history — keep that local/NAS only,
never on GitHub. GitHub here is the config backup.

### Restore
1. Fresh HA install, copy this repo's config files into the config dir
   (`configuration.yaml`, `packages/`, `themes/`, `blueprints/`, etc.).
2. Copy `secrets.example.yaml` to `secrets.yaml`, fill real values.
3. Reinstall custom components per `backup/custom_components.json`
   (HACS/Marketplace), Karl's own from `custom_integrations/`/split repos,
   restart, re-add integrations (credentials re-entered in UI).
4. Restore dashboards by copying `dashboards/lovelace.*` into
   `.storage/` with HA stopped, or paste views via raw editor.
5. Recreate areas/labels from `backup/registries.json`, reassign devices.
6. Config check, restart, verify entities/automations, re-enter helper
   values that held keys (e.g. Jellyfin API key helper).
