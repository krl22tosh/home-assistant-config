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
- `packages/` — 31 YAML automation & helper packages (lighting, climate, notifications, security, weather, media, aquarium)
- `dashboards/` — 43 Lovelace dashboard definitions

## Before Publishing Publicly
Review and scrub personal data before pushing to a public repo:
- Replace the hardcoded webhook token URL in `dashboards/lovelace.dashboard_entertainment`
- Remove or parameterize GPS coordinates in `packages/weather_alerts_package.yaml`
- Generalize private LAN IPs (`192.168.1.x`), person entities (`person.member_1`, `person.member_2`), device notify targets, and any device MAC address

## Human–AI Collaboration & Credits

This repository is maintained through a human-directed collaboration between its creator and AI development tools.

The project creator sets the goals and requirements for Home Assistant integrations, automations, packages, and dashboards; supplies system-specific context and feedback; evaluates behavior; and decides which changes are accepted. AI tools assist with configuration and integration development, dashboard and automation design, troubleshooting, and test improvements.

The result is a collaboratively developed configuration: the creator provides the direction, operational requirements, and final judgment, while AI tools support implementation and iteration. Changes intended for a live Home Assistant installation should be reviewed and tested before deployment.
