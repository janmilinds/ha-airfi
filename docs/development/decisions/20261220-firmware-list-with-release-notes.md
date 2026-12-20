---
id: 20261220-firmware-list-with-release-notes
status: accepted
supersedes: 20261214-firmware-check-on-by-default
rule: .agents/instructions/airfi.network.instructions.md
---

# Check Airfi's firmware list for new firmware, on by default

## Context

The firmware update entity compared the unit with Airfi's firmware index (`/v1/firmwares/index`), one line with the
newest version and nothing about what it changes. The same server, `https://cloud.airfi.fi:16000`, also serves
`/v1/firmwares`: every released firmware with its version, Airfi's description, a `stable` type and the model codes
it supports (`compatible`, which has grown with each new model). It needs no login either, and is as undocumented as
the index.

## Decision

The check requests `/v1/firmwares` instead of the index, when the entry loads and once a day, and takes the newest
stable entry whose model codes include the unit's. A unit with no known model code, or an entry with an empty list,
is not filtered, as the unit's own check does not filter. The update dialog shows Airfi's description of the sections
newer than the installed firmware, above the installation steps.

The request still carries nothing about the unit or its owner; the model and the installed version are matched in
the response. The entity stays enabled by default, and disabling it stops every request. `iot_class` stays
`local_polling`.

## Considered options

**Keep the index for the daily check, and request the list only when the dialog opens.** A smaller daily request,
but two addresses, and the description could be about another version than the one shown.

**Ignore `compatible`.** Every unit would be offered a firmware made only for newer hardware.

## Consequences

- One request a day of about 5 KB, growing by about 400 bytes with each release.
- Airfi's description is free text whose shape has changed over the years. Text without version lines is shown whole
  when it lists a change, and left out when it does not, as with a placeholder; neither is ever an error.
- If Airfi closes or changes the list, the entity keeps the last known version and shows unknown after a restart until
  a release follows the change.
