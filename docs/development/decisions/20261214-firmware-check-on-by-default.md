---
id: 20261214-firmware-check-on-by-default
status: superseded
superseded-by: 20261220-firmware-list-with-release-notes
---

# Check Airfi's server for new firmware, on by default

## Context

Until now the integration has connected only to the unit, and the README promised "local only". Users want to know
when the unit has a firmware update. The unit does not report it over Modbus, and the only source is the index the Airfi app
reads: `https://cloud.airfi.fi:16000/v1/firmwares/index`. It needs no login, has a publicly trusted certificate and
names one version for every model, but it is undocumented and may change or disappear.

## Decision

An update entity, enabled by default, compares the unit's firmware with that index when the entry loads and once a
day. The request carries nothing about the unit or its owner; the server sees the IP address and Home Assistant's
default user agent. Disabling the entity stops every request.

The manifest's `iot_class` stays `local_polling`: it describes how the integration communicates with the device, and every reading
and command still goes over the local network. Home Assistant's own AirGradient integration is classified the same way
and reads its newest firmware version from the manufacturer's server.

## Considered options

**Disabled by default.** Nothing leaves the network unasked, but most users would never find the entity.

**A setting in the options.** The most visible consent, at the cost of an options page for one switch that the
entity already is.

## Consequences

- The README and the configuration reference say what is requested, from where, and how to stop it.
- The check has a coordinator of its own. A failure never affects the unit's entities or setup, raises no repair
  issue, and keeps the last known version.
- If Airfi closes or changes the index, the entity shows unknown until a release follows the change.
