# Backup manifest — exported 2026-12-28 from live HA (read-only)

| Item | Live | In this backup |
|---|---|---|
| Packages | 39 YAML (+2 .bak excluded) | 39 |
| Dashboards | 41 storage-mode | 41 JSON |
| Custom components | 115 installed | inventory + versions in custom_components.json |
| Areas / devices / entities | 21 / 640 / 4,898 registry | sanitized summary in registries.json |
| Blueprints / themes | 58 / 23 files | text files (3 binary theme assets excluded) |
| ESPHome proxies | 2 | YAML, secrets redacted/!secret |

Excluded: secrets.yaml values, config entries/credentials, auth, tokens,
webhook IDs, API keys, cookies, certs/keys, recorder DB/history,
.storage runtime state, .bak files, binary theme images/zips.

Sanitization: sensitive key values, webhook paths, bearer/JWT/long-hex,
DuckDNS host, emails, MACs, coordinates redacted; template lines
({{ }}, !input, !secret) preserved. YAML parse: 128/129 files parse
(sports_dashboard.yaml indentation error pre-exists live). JSON: all parse.

Proposed (not implemented, Karl decision): scheduled sync in the daily
5 AM homelab job — re-export sanitized, diff, open a PR when changed.
No cron created by this backup.
