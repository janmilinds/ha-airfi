# Architecture Overview

This document describes the technical architecture of the Airfi custom component for Home Assistant.

## Directory Structure

```text
custom_components/airfi_home/
├── __init__.py              # Integration setup and unload
├── config_flow.py           # Config flow entry point (delegates to handler)
├── const.py                 # Constants and configuration keys
├── data.py                  # Runtime data classes (AirfiConfigEntry)
├── diagnostics.py           # Diagnostic data (with automatic redaction)
├── icons.json               # Entity icon definitions and translations
├── manifest.json            # Integration metadata
├── quality_scale.yaml       # Quality Scale rules and their status
├── repairs.py               # Repair flows (device_unreachable, ventilation_stopped, ventilation_fault)
├── api/                     # Modbus TCP communication, and the firmware list request
│   ├── __init__.py          # Exports AirfiApiClient, exceptions
│   ├── client.py            # Modbus TCP client (pymodbus)
│   ├── firmware_list.py     # Newest firmware and Airfi's description of it, from Airfi's server (HTTPS)
│   ├── register_map.py      # Register counts per map version
│   ├── registers.py         # One definition per register the integration reads or writes
│   └── version.py           # Decodes the version numbers in the version registers
├── binary_sensor/           # Binary sensor platform
│   ├── __init__.py          # Platform setup
│   ├── alarms.py            # Faults, alarms and error codes
│   ├── filter.py            # Filter change reminder
│   ├── register.py          # Register-backed binary sensor entity
│   ├── running.py           # Whether both fans turn, and why not
│   └── status.py            # Heat recovery bypass, defrost and cooker hood damper
├── button/                  # Button platform
│   ├── __init__.py          # Platform setup
│   ├── emergency_stop.py    # Turns the unit's emergency stop on
│   ├── filter.py            # Filter reminder reset
│   ├── release.py           # Releases the emergency stop
│   └── stop.py              # Stops both fans until something sets a speed again
├── config_flow_handler/     # Config flow implementation
│   ├── __init__.py          # Package exports
│   ├── config_flow.py       # Main flow (user, discovery, reconfigure)
│   ├── schemas/             # Probatio schemas
│   │   ├── __init__.py      # Schema exports
│   │   └── config.py        # Config flow schemas
│   └── validators/          # Input validation
│       ├── __init__.py      # Validator exports
│       ├── connection.py    # Connection validation (Modbus TCP)
│       └── identity.py      # Which unit is at an address, from its announcements
├── coordinator/             # Data update coordinator package
│   ├── __init__.py          # Exports AirfiDataUpdateCoordinator, AirfiFirmwareCoordinator
│   ├── base.py              # Main coordinator class
│   ├── data_processing.py   # What a poll read from the unit
│   ├── feature_manager.py   # Which software is supported, and how many registers it has
│   ├── firmware.py          # Daily check of the newest firmware
│   ├── issues.py            # The repair issues about a unit
│   └── ventilation.py       # Whether both fans turn, and why and how long they have been stopped
├── entity/                  # Base entity package
│   ├── __init__.py          # Exports AirfiEntity
│   └── base.py              # Base entity class (device info, unique ID)
├── entity_utils/            # Entity helpers
│   ├── __init__.py
│   ├── enabling.py          # Enables entities registered disabled once the unit reports what they need
│   ├── firmware_notes.py    # Airfi's description of a firmware as Markdown for the update dialog
│   └── registers.py         # Register description mixin and value conversions
├── fan/                     # Fan platform
│   ├── __init__.py          # Platform setup
│   └── fan.py               # Ventilation fan entity (5-speed)
├── frontend/                # Dashboard card, built from frontend/src/ by the build hook (not in git)
│   └── airfi-home-panel-card.js
├── number/                  # Number platform
│   ├── __init__.py          # Platform setup
│   ├── boost.py             # Boost increase setting
│   ├── bypass.py            # Bypass settings
│   ├── register.py          # Register-backed number entity, CO2 boost limit
│   └── temperature.py       # Temperature settings: supply air, away and minimum
├── select/                  # Select platform
│   ├── __init__.py          # Platform setup
│   ├── boost.py             # Boost timer
│   ├── filter.py            # Filter change interval
│   └── register.py          # Register-backed select entity
├── sensor/                  # Sensor platform
│   ├── __init__.py          # Platform setup
│   ├── boost.py             # Boost end time entity
│   ├── diagnostics.py       # Firmware and register map version entities
│   └── register.py          # Register-backed sensors (temperatures, humidity)
├── switch/                  # Switch platform
│   ├── __init__.py          # Platform setup (functions the register map provides)
│   └── functions.py         # Special function switches (fireplace, sauna, boosted cooling)
├── translations/            # Localization files
│   ├── en.json              # English
│   ├── fi.json              # Finnish
│   ├── pl.json              # Polish
│   └── sv.json              # Swedish
├── update/                  # Update platform
│   ├── __init__.py          # Platform setup
│   └── firmware.py          # Firmware update entity (shows, does not install)
└── utils/                   # Integration-wide utilities
    ├── __init__.py
    ├── discovery.py         # UDP multicast scan and long-lived listener
    ├── fan.py               # Fan speeds
    └── frontend.py          # Serves the card and loads it on every dashboard page
```

Every register the integration reads or writes is defined once in `api/registers.py`: its table, address, how its raw
value becomes the value it stands for and back, the raw values the unit accepts in a write, and, for a register that
older maps have but leave at 0, the first map that fills it. Entities, the coordinator and the simulator all name these
definitions, and no other module of the integration holds a register address, except for the version registers
3x00001–3x00003: the lookup that finds the unit's map reads them before it is known, so they are read by position. Tests write out the addresses and raw
values they expect the unit to receive, so they check the definitions instead of repeating them. `AirfiDeviceData.value()` reads a register through its
definition, and returns None when the poll did not reach it or the unit's map is older than the one that fills it, so
neither an entity nor coordinator logic sees that 0. Every write goes through `AirfiDataUpdateCoordinator.async_write()`,
which encodes the value and refuses one the unit does not accept before anything reaches the unit.
Once the unit has accepted a write, the coordinator puts the value into its data, so every entity shows it at once. It
stays there until a poll that started after the write has read the unit: an earlier poll can still hold the old value.
Only polls feed the ventilation monitor and the repair issues, with the values as the unit reported them.
`tests/api/test_registers.py` checks each definition against [REGISTER_MAP.md](REGISTER_MAP.md): the address of the
register its table's section gives the name the test lists for the definition, the same scale, and a write range within
the documented one.

An entity backed by one register names its definition in its `EntityDescription` through the
`AirfiRegisterDescription` mixin in `entity_utils/registers.py`, with a `value_fn` only where the entity shows
something other than the register's value, such as one bit of it. A platform adds these entities with
`async_add_register_entities()`, which creates one only when the unit reports its register, so adding one is a
description entry. A description with `needs_reading_of` names the register of a sensor, accessory or setting the unit may
lack: the entity starts disabled while that register's decoded value is None, as a missing sensor's is (0 from the
carbon dioxide sensor, below −55 °C from a temperature input), and is enabled once it has a value. Where a
missing accessory reads the same as a fitted one, `missing_reads` names that value, which then does not enable the
entity: a closed cooker hood damper and no hood both read 0, and so does a filter change interval of none. The fan, the boost
end sensor and the supply air setpoint's write keep their own logic and read registers through
`AirfiDeviceData.value()`.

Every register's address, range, scale and the map version that introduced it: [REGISTER_MAP.md](REGISTER_MAP.md).

## Core Components

### Data Update Coordinator

**Directory:** `coordinator/`

The coordinator package manages periodic data fetching from the ventilation unit via Modbus TCP
and distributes updates to all entities. It is organized as a package with separate modules:

**Package structure:**

- `base.py` - Main coordinator class (`AirfiDataUpdateCoordinator`)
- `data_processing.py` - `AirfiDeviceData`, what a poll read from the unit, decoded by register
- `feature_manager.py` - Which firmware and Modbus map versions are supported, and how many registers a map has
- `firmware.py` - `AirfiFirmwareCoordinator`, the daily check of the newest firmware version
- `issues.py` - `UnitIssues`, which raises and resolves the repair issues, and the issue each stop cause gets
- `ventilation.py` - `VentilationMonitor`, which judges over several polls whether both fans turn, and why they do not

**Core functionality:**

- Fixed update interval of 10 seconds (`UPDATE_INTERVAL`), per the Quality Scale `appropriate-polling` rule
- Shared data access for all entities
- Automatic retry on transient failures: the next poll. While polls keep losing their connection, it follows
  alternately `POLL_RETRY_SECONDS` and the usual interval later. Home Assistant keeps polls in step with the clock, so
  without the shorter delay a poll that met another Modbus client's could meet it again every time. The two delays
  share no factor, so a client that reads at a fixed interval of two seconds or more cannot stay in step with both
- Data validation and transformation before distribution
- A moved unit's new address comes from the discovery listener, which stores it in the entry and so reloads it; the
  coordinator never changes the address
- `AirfiDeviceData.ventilation` is the one part that no single poll holds: a frozen `VentilationState` with whether
  both fans turn, the cause when they do not, and whether an alarm keeps them stopped. The repair issue, the running
  sensor's `stop_cause` attribute and through it the panel card all name the cause from `VentilationMonitor`, which
  remembers an alarm the unit holds after it has ended. It judges a fan by most of its readings within a window of the
  clock and by how long ago it first read low, and times a stop by a command by the clock too, rather than by polls,
  because another Modbus client can make a poll fail and the user can poll at any interval
- Entities created by which registers the unit reports, as its Modbus map version decides

**Key class:** `AirfiDataUpdateCoordinator` (exported from `coordinator/__init__.py`)

`AirfiFirmwareCoordinator` is separate so that a failed check of Airfi's server touches none of the unit's entities. It
is the integration's only connection beyond the unit, and runs only while the firmware update entity is enabled:
[decision record 20261220](decisions/20261220-firmware-list-with-release-notes.md).

### API Client

**Directory:** `api/`

Handles all communication with the Airfi ventilation unit via Modbus TCP. Implements:

- pymodbus's asyncio client, one connection per poll or write, never two to the same address at once (a lock keyed
  by the address, shared with the config flow's and repair flow's connection checks)
- One more attempt for a write that could not connect, lost its connection or got no response,
  `WRITE_RETRY_DELAY_SECONDS` after the first one failed: the unit serves one Modbus client at a time, a new one takes
  the older one's place, and nothing else repeats a lost write. A write that waited too long for the address lock does
  not get one
- Noticing a closed connection at once; on one that stays open without a response, pymodbus's own timeouts and retries
  run first, about 8 seconds
- Writing home and away mode only when the unit is in the other one, and sending that write once per attempt, with the
  same 8 seconds to wait: the unit saves or restores a fan speed at each write, also one of the mode it is already in
- Modbus register reading (holding registers for config, input registers for sensors)
- Modbus register writing (fan speed, settings)
- Connection management and error translation to custom exceptions

It imports nothing from `homeassistant` or the rest of the integration, so it can become a library unchanged
([Moving code into a library](#moving-code-into-a-library)).

**Key class:** `AirfiApiClient`

### Config Flow

**Directory:** `config_flow_handler/`

Implements the configuration UI for adding and configuring the integration. The package
is organized modularly to support complex flows without becoming monolithic.

**Structure:**

- `config_flow.py`: Main flow (user setup, discovery, reconfigure)
- `schemas/`: Probatio schemas for all forms
- `validators/`: Connection validation (Modbus TCP reachability) and which unit is at an address

**Supported flows:**

- Automatic discovery: a listener started in `async_setup()` opens `integration_discovery` flows for new units and stores a known unit's new address; a `dhcp` matcher on the MAC prefix finds the first unit, before any entry has loaded the integration
- Search via UDP multicast when the user starts setup
- Manual user setup with host entry
- Reconfigure flow for changing device IP

**Note:** No reauthentication flow — Modbus TCP has no authentication.

**Key classes:**

- `AirfiConfigFlowHandler` (main flow)

### Base Entity

**Package:** `entity/`

Provides common functionality for all entities in the integration:

- Device information
- Unique IDs `<serial>_<key>` and the device identifier `(airfi_home, <serial>)`, so a unit added again gets its registry settings back
- Coordinator integration
- Availability tracking

**Key class:** `AirfiEntity` (in `entity/base.py`)

## Platform Organization

Each platform (sensor, binary_sensor, switch, etc.) follows this pattern:

```text
<platform>/
├── __init__.py              # Platform setup: async_setup_entry()
└── <entity_name>.py         # Individual entity implementation
```

Platform entities inherit from both:

1. Home Assistant platform base (e.g., `SensorEntity`)
2. `AirfiEntity` for common functionality

## Data Flow

```text
┌─────────────────┐
│  Config Entry    │ ← Created by config flow (discovery or manual)
└────────┬─────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│   Coordinator    │────▶│  API Client      │ ← Modbus TCP reads/writes
└────────┬─────────┘     └─────────────────┘
         │
         ▼
    ┌────┴────┐
    │  Data   │ ← Stored in coordinator.data
    └────┬────┘
         │
    ┌────┼───────────────────────┐
    │    │               │       │
    ▼    ▼               ▼       ▼
┌──────┐┌──────────┐┌──────────────┐┌─────────────────┐
│ Fan  ││ Sensors  ││Binary Sensor ││ Number / Switch │ ← Read from coordinator
└──────┘└──────────┘└──────────────┘└─────────────────┘
```

## AI Agent Context

Agent-facing content is layered so each piece is loaded only when it is relevant:

| Layer                             | Loaded                      | Contains                                          |
| --------------------------------- | --------------------------- | ------------------------------------------------- |
| `AGENTS.md`                       | always                      | project identity, workflow rules, validation loop |
| `.agents/instructions/*.md`       | per touched file            | passive style rules for one file type             |
| `.agents/skills/*/SKILL.md`       | when a task matches         | active procedures for a specific kind of work     |
| `docs/development/`, `docs/user/` | when a human or agent reads | explanations, decisions, guides — this document   |

Style rules belong in `.agents/instructions/`, procedures belong in a skill, explanations belong in `docs/`.

One copy of each instruction file serves two agents: GitHub Copilot and VS Code match its `applyTo` glob string,
Claude Code matches the same patterns via `paths` (a YAML list, one pattern per item) and reaches the same files
through the `.claude/rules/instructions` symlink. Codex and OpenCode have no comparable file-triggered mechanism —
their nested `AGENTS.md` support keys off the working directory or the files read, not on file-type patterns — so
they rely on the root `AGENTS.md` plus the pointers each skill carries.

The skill catalogue, the symlink layout that makes one directory work for every agent vendor, and the rules for writing
a new skill are documented in [`.agents/skills/README.md`](../../.agents/skills/README.md).

For working with AI coding agents in this repository, see [`AI_AGENTS.md`](./AI_AGENTS.md).

## Key Design Decisions

Architectural and design decisions made during development are records in [decisions/](decisions/README.md).

## Extension Points

To add new functionality:

### Adding a New Platform

1. Create directory: `custom_components/airfi_home/<platform>/`
2. Implement `__init__.py` with `async_setup_entry()`
3. Create entity classes inheriting from platform base + `AirfiEntity`
4. Add platform to `PLATFORMS` in `__init__.py`

### Adding a New Service Action

1. Create service action handler in `service_actions/<service_name>.py`
2. Define service action in `services.yaml` (legacy filename) with schema
3. Register service action in `__init__.py:async_setup()` (NOT `async_setup_entry`)

### Moving code into a library

Nothing here has to be a separate package from the start. When it should be — Home Assistant Core accepts only
integrations whose device communication is a PyPI library — `api/` moves out as it is, since it imports nothing
from Home Assistant. The integration then lists the library in `manifest.json` → `requirements` and imports it in
place of the package.

### Modifying Data Structure

1. Update coordinator data type in `coordinator.py`
2. Adjust API client response parsing in `api/client.py`
3. Update entity property implementations to match new structure

## Testing Strategy

- **Unit tests:** Test individual functions and classes in isolation
- **Integration tests:** Test coordinator with mocked API
- **Fixtures:** Shared test fixtures in `tests/conftest.py`

Tests mirror the source structure under `tests/`.

## Dependencies

Core dependencies (see `manifest.json`):

- `pymodbus` - Modbus TCP client for the unit
- Home Assistant 2026.11.0+ - the minimum in `hacs.json`

The firmware list request uses Home Assistant's shared `aiohttp` session, so it adds no requirement.

Development dependencies (see `requirements_dev.txt`, `requirements_test.txt`).
