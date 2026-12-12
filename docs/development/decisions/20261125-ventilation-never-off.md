---
id: 20261125-ventilation-never-off
status: accepted
rule:
  - .agents/instructions/airfi.entities.instructions.md
  - .agents/instructions/airfi.frontend.instructions.md
---

# Never stop the ventilation from a user-facing control

## Context

A home's ventilation must run all the time: the unit's installation and user manual (document 60 800 377, rev D2,
p. 6) says the unit must always be on and is switched off only for maintenance. Writing speed 0 to holding register
4x01 really stops both fans, which was verified on a unit; the manual (p. 24) flags such a stop as error E1, external
stop. Home Assistant, Apple Home, Google Assistant and Alexa all read a fan's "off" as stop, so a plain fan entity
would let a voice command or a tap stop the ventilation.

## Decision

Two scopes:

- **User-facing controls** — the fan entity, every entity enabled by default, the control panel card, and the voice
  assistants that reach them — never stop the fans. The fan's off is away mode (4x12 = 1, the unit keeps running at
  its lowest speed); on is at-home mode (4x12 = 0). There is no speed 0, no emergency stop and no direct fan control
  below 25 %.
- **Advanced entities** — disabled by default, with a `config` or `diagnostic` category, which keeps them out of
  HomeKit Bridge — may offer every value the published register map allows, 4x01 = 0 included. Enabling one is the
  user's informed choice.

Stopping the unit is for emergencies only, such as a public hazard warning that tells residents to switch ventilation
off. If the integration ever offers it, it gets a separate, explicitly named control, never the fan's off, away mode
or a step of the speed control.

## Considered options

**A real off (speed 0).** What the fan model suggests, but "turn off the fan" from a voice assistant would stop the
ventilation, and a stop may outlast a power cut.

**Home and away as fan presets, beside a real off.** Keeps away mode reachable, but leaves the stop one tap or one
voice command away.

**No fan entity at all.** Removes the risk and also HomeKit and voice control of the speed.

## Consequences

- The fan shows off while air still moves at speed 1; the user guide says so.
- Every new control that writes the speed or a stop register is checked against the two scopes before it is enabled
  by default.
