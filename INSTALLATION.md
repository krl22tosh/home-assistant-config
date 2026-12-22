# Home Assistant Config repository installation guide

## What this repository is
This repository is a collection of Home Assistant custom integrations, YAML packages and Lovelace dashboards. It is not a complete Home Assistant operating-system image or a safe one-click replacement for an existing configuration. Install only the components you want and review their dependencies and entity IDs first.

The README currently lists integrations for aquarium_lighting_v2, FreshRSS, Glowrium A2, RomM, STARFALL and SUB/WAVE Radio. It describes packages for notifications, lighting, climate, security, weather, media and aquarium features, plus dashboard definitions.

## Before copying files
1. Make a full Home Assistant backup.
2. Check the repository README and each component's own README.
3. Confirm the target Home Assistant version and dependencies.
4. Search YAML for entity IDs, notify targets, LAN URLs, webhook URLs, tokens and device-specific names. Replace examples with your own values; never copy another installation's secrets.
5. Install HACS frontend cards required by the dashboards, such as Mushroom or ApexCharts, where applicable.
6. Test YAML and integration changes before relying on them in the live home.

## Custom integrations
Folders under custom_integrations/ are intended to be copied individually into Home Assistant's config/custom_components/ directory. For example, to install STARFALL, copy custom_integrations/starfall to config/custom_components/starfall, restart Home Assistant, then add STARFALL through Settings → Devices & services → Add integration. Follow the component's README for URL, permissions and security notes.

Do not combine two different copies of the same domain. For example, Aquarium OS standalone currently reports integration version 3.3.18 while this repository's aquarium_lighting_v2 manifest reports 3.3.21. Select one complete source folder.

## YAML packages
Copy only the package YAML files you intend to use into your configured packages directory. If packages are not already enabled, configure the Home Assistant packages include under homeassistant: packages: in configuration.yaml. Merge with existing configuration carefully; do not replace an existing packages block or configuration.yaml wholesale.

After copying, validate configuration in Home Assistant and restart. Review logs and verify every referenced entity, helper, script, automation and service exists.

## Dashboards
Import a dashboard YAML file using Home Assistant's dashboard management tools or merge its views/cards into an existing dashboard. Install its HACS frontend dependencies first. Verify resources and card types after browser refresh. Dashboard YAML may reference entities and custom cards that are not installed on every system.

## Upgrade and rollback
Back up before each change. Keep a copy of the previous integration/package/dashboard files. Update one component at a time, restart or reload as appropriate, check logs and verify behavior. Roll back by restoring the prior files and restarting. Never overwrite the entire live config with this repository.

## Privacy and security
This repository may contain machine-specific settings. Before publishing or sharing a configuration, inspect the current source for private URLs, webhook credentials, precise location data, device identifiers and personal entity names. Store secrets in Home Assistant secrets or environment-specific configuration, not public YAML.

## Important
The repository README currently contains a pre-publication warning about sensitive or installation-specific values. Treat that as a release blocker for broader redistribution until each flagged item has been reviewed and the README is updated to reflect the actual current state.
