---
name: "Airfi Network Access"
description: "What the integration may contact beyond the unit, and what a failed firmware check may affect"
applyTo: "custom_components/airfi_home/**"
paths:
  - "custom_components/airfi_home/**"
---

# Airfi Network Access Instructions

Readings and commands go to the unit over the local network. The daily firmware check is the one exception:

- ❌ No other request leaves the local network without the developer's decision and a decision record.
- ❌ The check sends nothing about the unit or its owner: no serial number, model, installed version or identifier of
  the installation.
- ✅ Only the firmware update entity listens to `AirfiFirmwareCoordinator`, so disabling that entity stops every
  request. A second listener, or a first refresh in `async_setup_entry()`, would break that.
- ✅ A failed check stays inside that coordinator: it never delays or fails setup, makes no other entity unavailable and
  raises no repair issue.

Source: docs/development/decisions/20261214-firmware-check-on-by-default.md
