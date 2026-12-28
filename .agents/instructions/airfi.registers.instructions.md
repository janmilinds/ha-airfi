---
name: "Airfi Registers"
description: "Where the unit's Modbus registers are defined, how they are read and written, and how tests and the simulator use the definitions"
applyTo: "custom_components/airfi_home/**, script/airfi-simulator.py, tests/**"
paths:
  - "custom_components/airfi_home/**"
  - "script/airfi-simulator.py"
  - "tests/**"
---

# Airfi Register Instructions

## Registers are defined once

- ✅ A new register-backed entity or check first adds its register's definition to `api/registers.py` — table,
  address, conversion both ways, the raw values a write may use — and names that definition.
- ❌ No register address or scale outside `api/registers.py` in the integration, nor in the simulator for a register
  the integration reads. The one exception is the version registers 3x00001–3x00003: the lookup that finds the unit's
  map reads them before it is known, so the client, the coordinator and the config flow read them by position.
- ✅ The simulator's write ranges are its own, taken from the unit's software per version, and never `accepts`: a test
  that compares the two finds a wrong range in the integration.
- ✅ A test writes out the address and raw value it expects the unit to receive, such as `(12, 1)` for away mode, so
  it checks the definition instead of repeating it.
- ✅ Every write is `coordinator.async_write(definition, value)`; it encodes the value and refuses one outside
  `accepts`. `tests/api/test_registers.py` checks each address against the register `REGISTER_MAP.md` gives the name
  listed in its `DOCUMENTED_NAMES`, and each write range against the documented one. Write 4x02 only through
  `coordinator.async_set_emergency_stop()`, which also remembers whose stop it is.
- ❌ An entity keeps no written value of its own: `async_write()` puts it into `coordinator.data` for every entity, until
  a poll that started after the write reports the register. Only a value requested but not yet written, as the fan
  shows during a drag, belongs to the entity.
- ✅ Before an entity offers a value, read the register's notes in `REGISTER_MAP.md` for models or software that refuse
  it, and create or limit the entity to match: the unit refuses speed 0 on most models up to software 3.4.0, and low
  temperatures on models with a water coil. Exception: an entity the user already enabled stays and fails with an
  error, because an automation that uses a deleted one fails silently.
- ❌ 4x02 = 1 or 4x01 = 0 alone never means that a command stopped the fans: during every emergency stop, also one by the
  fire risk alarm or the stop circuit, the unit reads 4x02 = 1, 4x01 = 0, 3x17 = 1 and 3x25 = 1. Use `emergency_stop` and
  `stopped_by_speed` of `AirfiDeviceData`.
- ✅ A test that simulates a state of the unit sets every register the state shows in, as the simulator does.
- ✅ A register the unit answers on older maps but fills only from a later one gets `filled_from` on its definition:
  no entity shows a value the unit does not mean, and code that decides on it gets `None` instead of a misleading 0.
