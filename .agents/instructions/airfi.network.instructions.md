---
name: "Airfi Network Access"
description: "What the integration may contact beyond the unit, what a failed firmware check may affect, and the Modbus retry"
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

## Modbus connection to the unit

- ✅ `AirfiApiClient` tries a poll and a write a second time. This departs from `haci.coordinator`'s "do not implement
  retry logic in the client" on purpose: the unit serves one Modbus client at a time, and the coordinator's next poll
  would meet another client's at the same moment again.
- ❌ Do not move the retry into the coordinator, which would leave writes out, or shorten `RETRY_DELAY_SECONDS` below 1.
- ❌ Do not retry the version lookup or the connection checks; Home Assistant or the user repeats those.
