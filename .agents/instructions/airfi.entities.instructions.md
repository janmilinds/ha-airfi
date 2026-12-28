---
name: "Airfi Entities"
description: "Which entities may stop the ventilation, which are controls and which settings, how readings and settings are named apart, and the filter reminder's entities"
applyTo: "custom_components/airfi_home/fan/**, custom_components/airfi_home/number/**, custom_components/airfi_home/select/**, custom_components/airfi_home/switch/**, custom_components/airfi_home/button/**, custom_components/airfi_home/sensor/**, custom_components/airfi_home/binary_sensor/**, custom_components/airfi_home/entity_utils/**, custom_components/airfi_home/translations/**"
paths:
  - "custom_components/airfi_home/fan/**"
  - "custom_components/airfi_home/number/**"
  - "custom_components/airfi_home/select/**"
  - "custom_components/airfi_home/switch/**"
  - "custom_components/airfi_home/button/**"
  - "custom_components/airfi_home/sensor/**"
  - "custom_components/airfi_home/binary_sensor/**"
  - "custom_components/airfi_home/entity_utils/**"
  - "custom_components/airfi_home/translations/**"
---

# Airfi Entity Instructions

## The ventilation never stops from a user-facing control

- ❌ The fan entity, any entity enabled by default, and anything reaching voice assistants never write speed 0 to
  4x01, never set the emergency stop 4x02, and never drive a fan below 25 %.
- ✅ The fan's off is away mode (4x12 = 1); on is at-home mode (4x12 = 0); its speeds are 1–5. It also shows off
  while speed 0 holds, with the `mdi:fan-off` icon from its `icon` property, and its turn on then writes speed 3.
- ❌ While speed 0 or the forced stop holds, the fan's turn off writes nothing. Away mode starts fans stopped by
  speed 0 at speed 1 (seen on software 4.3.3) and sets 4x02 to 2, so HomeKit or a voice assistant would end a stop
  made for a hazard warning.
- ✅ The fan keeps `TURN_OFF`, and away mode stays its off rather than a preset: Apple Home always shows an on/off
  control for a fan. Its `operating_mode` attribute (`home`, `away`, `stopped`) shows whether a stop or away mode holds.
- ✅ An entity that can stop the fans is disabled by default and carries a `config` or `diagnostic` category, which
  also keeps it out of HomeKit Bridge.
- ❌ A stop for emergencies is never folded into the fan's off, away mode or a speed step. The controls that stop the
  fans are the **Stop ventilation** button (speed 0) and the **Emergency stop** button (4x02 = 1); another one
  needs the decision revisited.
- ✅ Whoever can turn the emergency stop on can release it: enabling the **Emergency stop** button enables **Release
  emergency stop**, unless the user disabled the release.
- ✅ The button and the binary sensor are both named **Emergency stop**, so text says which one it means.
- ❌ Nothing but the release button and the repair's Fix writes 4x02 = 0, and neither does while the fire risk alarm or
  the freeze protection is the cause of the stop.

Source: docs/development/decisions/20261125-ventilation-never-off.md

## Controls and settings

- ✅ A writable entity is a **control**, with no entity category, when a person changes it in response to the
  moment and its effect ends with the moment: the fan, the boost, the fireplace and sauna functions. These are the
  panel card's keys.
- ✅ Every other writable entity is a **setting** and carries `EntityCategory.CONFIG`: it decides how the unit
  behaves by itself and is set once or a few times a year. In doubt, ask whether a household member who did not set
  up Home Assistant would look for it; if so, it is a control.
- ❌ A setting never gets a key on the panel card.
- ✅ Moving an existing entity between the two keeps its entity ID and state, so it is not a breaking change, but the
  release notes say where it went.

Source: docs/development/decisions/20261220-controls-and-settings.md

## Readings and settings are named apart

The register map reuses one name for a value the unit reports and a value written to it ("Supply fan control" is
both), so map names are not entity names. In every language:

- ❌ A reading — a sensor or binary sensor — never carries "control", "direct control", "setting", "threshold" or
  "limit" in its name or key; those words mark entities that write.
- ✅ A writable entity whose quantity also has a reading says it is set: "setting" in its name and a `_setting` key,
  or "direct control" and a `direct_control` key for the fans' direct control registers. A value the unit compares a
  reading with to start or stop a function says so instead: "threshold" or "limit" in its name and a `_threshold` or
  `_limit` key, such as the bypass extract air threshold and the carbon dioxide boost limit.
- ❌ A read-back register that only repeats a writable register's value gets no entity when the writable entity
  already shows that value. The ventilation speed sensor (3x24, equal to 4x01) stays: the fan shows off in away mode
  and its speed only as an attribute, with no history or statistics.
- ✅ Unqualified "speed" is the ventilation's level 0–5. Fan revolutions are "rotation speed" (rpm); a fan's
  percentage is "output" when read, "at speed _n_" or "direct control" when set.

## Fan readings are primary

- ✅ Readings of what the fans do — the ventilation speed, a fan's output and rotation speed, whether the ventilation runs — carry no entity
  category: moving air is the unit's job, and Home Assistant's own ventilation integrations treat them the same way.

## Entities enabled when the unit can use them

The unit's filter change interval (4x08) is 0 from the factory, and a unit without a carbon dioxide sensor reads 0 in
3x50; the filter reminder and its reset, and the CO2 entities, are of no use then. The same goes for an accessory: a
unit without a cooker hood reads 0 in 3x40, as one with the hood's damper closed does.

- ✅ Such entities are added through `async_add_entities_enabled_when_ready()` — the filter reminder's through
  `async_add_filter_reminder_entities()`, a register entity's through `needs_reading_of`: registered as disabled while
  the check fails, and enabled once it passes. This departs on purpose from `haci.entities`' "not via `disabled_by`":
  the interval, the sensor and the accessory can change at any time, also on the unit's control panel, and a user can
  still enable the entities by hand.
- ✅ Where a missing accessory reads the same as a fitted one, `missing_reads` names that decoded value next to
  `needs_reading_of`, so the first other value enables the entity.
- ❌ It clears only `disabled_by` = integration, never an entity the user disabled, and never disables one again.
- ❌ Only the reset button writes 4x34: every written 0 restarts the unit's count to the next filter change.
