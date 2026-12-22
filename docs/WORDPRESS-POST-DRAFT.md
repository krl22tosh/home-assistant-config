# A Home Assistant Setup Built One Integration at a Time

This repository is my collection of Home Assistant custom integrations, automations, YAML packages, and Lovelace dashboards. It has grown around a practical goal: make a complex smart home easier to monitor, automate, and use from everyday dashboards.

The repository includes integrations for aquarium lighting, FreshRSS, Glowrium A2, RomM, STARFALL, and SUB/WAVE Radio. Its packages cover areas such as notifications, climate, lighting, security, weather, media, and aquarium care. Dashboard definitions bring selected controls and information together.

## How to install it

This is not a complete Home Assistant image and should not be copied wholesale over an existing installation. Start with a full Home Assistant backup. Choose one integration or package at a time. Copy a selected integration folder from custom_integrations into config/custom_components, restart Home Assistant, and follow that integration's own setup instructions. Copy selected YAML packages into a configured packages directory, verify their entity IDs and dependencies, validate the configuration, and restart. Import dashboards only after installing their required custom cards through HACS.

The repository's installation guide explains the process and calls out version alignment, dependencies, backups, and rollback: https://github.com/krl22tosh/home-assistant-config

## Built through experimentation and AI collaboration

This is a human-directed project that grew through experimentation, troubleshooting, and iterative development. I used Claude, ChatGPT, and Google AI tools, all on their free tiers. Rather than relying on one answer, I would bounce ideas and code approaches between the different assistants, ask one to review another's suggestion, compare the reasoning, and use the disagreements to find weak spots or better options.

The AI tools helped me research integrations, write and refine YAML and Python, design dashboards and automations, debug errors, and document the results. I supplied the actual home-system goals and context, chose the features, tested behavior, and decided what to keep. The result is not an autonomous AI project; it is my configuration and direction, developed with several AI assistants as tools and collaborators.

Because Home Assistant controls real devices, each change still needs review and testing on the target installation. A configuration that works in one home may need different entities, hardware mappings, and dependencies elsewhere.

Source: https://github.com/krl22tosh/home-assistant-config
