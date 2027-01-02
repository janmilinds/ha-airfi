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
  the installation. The unit's model and version are matched in the response.
- ✅ Only the firmware update entity listens to `AirfiFirmwareCoordinator`, so disabling that entity stops every
  request. A second listener, or a first refresh in `async_setup_entry()`, would break that.
- ✅ A failed check stays inside that coordinator: it never delays or fails setup, makes no other entity unavailable and
  raises no repair issue.

Source: docs/development/decisions/20261220-firmware-list-with-release-notes.md

## Modbus connection to the unit

The unit serves one Modbus client at a time, so a connection can be lost to another client's at any moment.

- ✅ `AirfiApiClient` sends a lost write once more. This departs from `haci.coordinator`'s "do not implement retry logic
  in the client" on purpose: that rule leaves retries to the coordinator, which never repeats a write.
- ✅ Before a register can be written, check what the unit does with a second write of the same value: a lost or late
  response repeats it, and pymodbus resends on its own too. Where that is not harmless, as for `AWAY_MODE`, add the
  register to `WRITTEN_ONLY_TO_CHANGE` in `api/client.py`.
- ❌ Do not retry a poll, the version lookup or the connection checks in the client. The coordinator's next poll, Home
  Assistant's setup retry or the user repeats those.
- ✅ Polls that lose their connection in a row alternate between `UpdateFailed(retry_after=POLL_RETRY_SECONDS)` and the
  usual interval. Keep the delay free of common factors with `UPDATE_INTERVAL`, and keep alternating: with either one
  alone, the polls can stay in step with the other client's and fail every time.
