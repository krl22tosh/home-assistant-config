# Home Assistant Packages & Custom Integrations

Collection of Home Assistant custom integrations, YAML packages, and Lovelace dashboards.

## Custom Integrations
- `aquarium_lighting_v2` (v3.3.21) — Aquarium lighting schedule and controller (newer than standalone `Aquarium_OS_3.3.18`)
- `freshrss` (v1.1.0) — FreshRSS Google Reader API integration & custom panel
- `glowrium_a2` (v0.1.0) — Glowrium A2 Reef Light Bluetooth integration
- `romm` (v1.0.0) — RomM (ROM Manager) integration & dashboard card/panel
- `starfall` (v1.8.0) — STARFALL Command Bridge integration & custom panels
- `subwave_radio` (v1.0.0) — SUB/WAVE Radio integration

## Structure
- `custom_integrations/` — Copy desired folders into Home Assistant `config/custom_components/`
- `packages/` — 31 YAML automation & helper packages (lighting, climate, notifications, security, weather, media, aquarium)
- `dashboards/` — 43 Lovelace dashboard definitions

## Before Publishing Publicly
Review and scrub personal data before pushing to a public repo:
- Replace the hardcoded webhook token URL in `dashboards/lovelace.dashboard_entertainment`
- Remove or parameterize GPS coordinates in `packages/weather_alerts_package.yaml`
- Generalize private LAN IPs (`192.168.1.x`), person entities (`person.member_1`, `person.member_2`), device notify targets, and any device MAC address
