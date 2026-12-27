<!-- ha-marketplace:exclude-start -->

# Airfi Home Assistant

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/janmilinds/ha-airfi/main/docs/dark_logo.svg">
  <img src="https://raw.githubusercontent.com/janmilinds/ha-airfi/main/docs/logo.svg" alt="Airfi Logo" width="120" />
</picture>

[![GitHub Release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]](LICENSE)
![Project Maintenance][maintenance-shield]

<!-- ha-marketplace:exclude-end -->

A user-friendly Home Assistant integration for Airfi ventilation units: local control, with native Home Assistant
entities that are ready for Apple Home and voice assistants.

> [!CAUTION]
> **Updating from 1.x?** Version 2.0.0 moves the integration to a domain of its own, and the Marketplace cannot
> update it in place. Before you update, follow [Moving from version 1.x](#moving-from-version-1x): delete your
> units, uninstall Airfi and download it again, then add the units back with the same names.

## Why Airfi for Home Assistant

- **Real Home Assistant entities.** The unit appears as a fan with on/off and speed control, where off switches the unit to away mode so the ventilation never stops completely, together with temperature and humidity sensors that carry the right device classes. They work in Apple Home through HomeKit Bridge, and are designed to work with Google Assistant, Alexa and Assist in the same way.
- **Automatic discovery and address updates.** Home Assistant lists Airfi units on your network under **Discovered** automatically, and setup can also search the network, so you do not need to look up an IP address. If a unit later gets a new IP address, the integration picks it up from the unit's next network announcement and keeps working.
- **Local control.** Home Assistant reads and controls the unit over your local network using Modbus TCP. No cloud account and no internet connection are needed. The only thing read from the internet is the newest firmware version and Airfi's description of it, once a day, and you can [turn that off](docs/user/CONFIGURATION.md#firmware-updates).
- **Built to Home Assistant's quality standards.** By its own assessment, the integration reaches the Platinum tier of Home Assistant's [Integration Quality Scale](https://contributors.home-assistant.io/core/quality-scale/); the [assessment](custom_components/airfi_home/quality_scale.yaml) names the evidence for each rule. One rule stays open, which only pymodbus, the Modbus library the integration uses, can meet: its releases are not built and published by a public automated pipeline. Home Assistant itself does not check custom integrations against the scale. Automated tests run every line of the integration's code.

Also included: guided repairs when the unit stays unreachable or its fans stay stopped, a notice when a fan stops without a command, a warning for unsupported firmware, switches only for the functions your unit's firmware offers, diagnostics with the host and serial number removed, and translations in English, Finnish, Swedish and Polish.

## Features

- Outdoor, extract, exhaust and supply air temperature sensors; the supply air after heat recovery where the unit has that sensor, and the water coil temperature on water coil models
- Relative humidity sensor
- Carbon dioxide sensor, with the CO2 boost and its limit, on units with a built-in sensor (register map 3.4 or newer)
- Ventilation speed, and each fan's output (%) and rotation speed (rpm), depending on the register map
- Shows whether the ventilation is running, and reminds you when the fans have been left stopped
- A separate button that stops the fans, for public hazard warnings and servicing (disabled by default)
- Shows when the unit defrosts its heat recovery cell or leads the air past it (diagnostic, depending on the register map)
- Shows when the damper of a connected cooker hood is open (diagnostic, enabled once it opens)
- Fault and alarm sensors: fan fault, emergency stop, fire risk alarm and freezing risk alarm; each error code E0–E8 and E10
- Filter change reminder: shows when the filters are due, with a button to reset it and the interval to choose
- Timed boost of 30 to 120 minutes, with the time it ends (register map 2.9 or newer)
- A dashboard card laid out like the unit's control panel, installed with the integration; it also shows faults, a due filter change and a new firmware ([Control panel card](docs/user/CONFIGURATION.md#control-panel-card))
- Shows when a new firmware version is available for the unit
- Diagnostic sensors: firmware version, Modbus register version (disabled by default)
- Change the unit's IP address without removing it
- Values are read from the unit every 10 seconds, and all entities are updated at the same time

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/janmilinds/ha-airfi/main/docs/user/images/panel-card-dark.png">
  <img src="https://raw.githubusercontent.com/janmilinds/ha-airfi/main/docs/user/images/panel-card-light.png" alt="The Airfi control panel card in a dashboard" width="420">
</picture>

## Supported models

The unit's software needs Modbus register map 2.0 or newer; map 1.5 and firmware 3.2.0 are not supported. The integration includes model mapping for Airfi model families and variants (L/R, Electric/Water, ENT/C5/mini/Arctic where applicable), including:

- 60, 100, 130, 150
- 250 (Electric/Water)
- 350 (Electric/Water)
- C5 variants
- 53 mini / miniENT variants
- ENT variants (60/130/150/250/350)
- Arctic variants (60/100/130)
- ReFit 10

<!-- ha-marketplace:exclude-start -->

## Installation

> [!IMPORTANT]
> Airfi needs Home Assistant 2026.11 or newer, which has the Marketplace built in (**Settings** > **Marketplace**).

In the Marketplace, open this repository and select **Download**, or open Airfi there straight from here:

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=janmilinds&repository=ha-airfi&category=integration)

> [!NOTE]
> On Home Assistant 2026.4 to 2026.10, the last release that works is [Airfi 1.0.0](https://github.com/janmilinds/ha-airfi/releases/tag/v1.0.0), but it is not recommended: version 2.0.0 moved the integration to a new domain, so a 1.x install has to be set up again later. Update Home Assistant first and install the current version instead.

<details>
<summary><strong>Manual installation</strong></summary>

1. Download `airfi_home.zip` from the [latest release](https://github.com/janmilinds/ha-airfi/releases/latest).
2. Extract it into `custom_components/airfi_home/` in your Home Assistant configuration directory.
3. Restart Home Assistant.

</details>

<!-- ha-marketplace:exclude-end -->

## Moving from version 1.x

> [!CAUTION]
> Version 2.0.0 changes the integration's domain from `airfi` to `airfi_home`, and the Marketplace cannot update it in
> place.

The move takes a few steps:

1. Take a backup of Home Assistant.
2. Note each unit's name and one of its entity IDs, any entity ID you changed by hand, the entities you turned on
   yourself, and the settings of any helper that uses the unit's entities.
3. Delete each unit, ignored ones included: **Settings** > **Devices & services** > **Airfi** > ⋮ > **Delete**. When
   you delete the last one, Home Assistant asks whether to uninstall Airfi too: select **Uninstall**. If it does not
   ask, uninstall Airfi in the Marketplace.
4. Open Airfi in the Marketplace again, for example with this button, download it, and restart Home Assistant.

   [![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=janmilinds&repository=ha-airfi&category=integration)

5. Add each unit again with the same name it had, or leave the name empty if it had the default: **Settings** >
   **Devices & services** > **Add integration** > **Airfi**.
6. Compare the entity IDs with the ones you noted, and change any that differ back in the entity's settings.
7. Turn on again the entities you had turned on yourself. The fireplace and sauna switches are off by default.
8. Create again the helpers that used the unit's entities, with the entity IDs they had. Statistics, Trend, History
   stats and Change device type helpers are deleted together with the entity they follow.
9. Change templates and cards that read the measured temperature from the Supply air temperature setting: read it
   from the Supply air temperature sensor. The Device connection sensor is gone: when the unit cannot be reached, its entities
   show Unavailable.

Once the entity IDs are the same as before, history, automations and dashboards carry on. Areas, custom names and
icons, labels and hidden entities are set again. The full steps are in
[Getting Started](docs/user/GETTING_STARTED.md#moving-from-version-1x).

## Setup

### Add the integration

Install the integration first.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=airfi_home)

Or go to **Settings** > **Devices & services** > **Add integration** > **Airfi**.

### Found automatically

Home Assistant lists Airfi units under **Settings** > **Devices & services** > **Discovered** without you having to start setup:

- The first unit appears when Home Assistant detects it on your network by the hardware address (MAC address) of its network card. This happens when the unit gets its IP address from your router, or at the latest within an hour.
- Once one unit is set up, further units appear within seconds.

Select **Add**, give the unit a name if you want one, and confirm.

> [!TIP]
> A unit with a static IP address may not be detected automatically; add it as described below.

### Search and manual setup

When you start setup yourself, Airfi searches your network for units. The search usually takes about 5 seconds, and
up to about 15 seconds on some networks.

If the search finds nothing, or you choose to, add the unit manually with:

- Host (IP or hostname)
- Serial number (digits only)
- Model
- Name (optional; Airfi and the model when left empty)

The type plate inside the unit shows the serial number and the exact model. Both are also in the Airfi app, and in [Airfi Cloud](https://cloud.airfi.fi) if the unit is added there.

If Home Assistant finds the unit but the unit does not respond, setup asks for the unit's [Modbus ID](docs/user/CONFIGURATION.md#modbus-id), which is almost always 1. Units found by Home Assistant are checked the same way.

### Reconfigure

Reconfiguring lets you change the host and, under **Advanced**, the Modbus ID. The serial number and model cannot be changed. An address that belongs to another Airfi unit is rejected; if Home Assistant cannot determine which unit is at the address, it asks you to confirm.

### Update interval

The integration reads the unit's values every 10 seconds. The interval cannot be changed; to update the values on your own schedule instead, see [Data update mechanism](docs/user/CONFIGURATION.md#data-update-mechanism).

## Created entities

### Fan

- Ventilation: speeds 1–5, shown as 20–100 %. Off puts the unit in away mode, which runs the ventilation at the lowest speed and shows as **Away**; on returns it to at-home mode and its previous speed, and shows as **Home**. While the fans are stopped, it is off with a crossed-out fan icon; off then leaves the stop as it is, and on starts them at speed 3. Its **Operating mode** attribute reads **Home**, **Away** or **Stopped**, so an automation can distinguish a stop from away mode

### Stop ventilation (disabled by default)

- **Stop ventilation** (button, configuration) — stops both fans until a speed is set again, for public hazard warnings and servicing; it stays out of HomeKit Bridge and voice assistants. Stop the ventilation only for a short, real need and start it again soon: while it is stopped, moisture stays indoors. See [Stop ventilation](docs/user/CONFIGURATION.md#stop-ventilation)

### Sensors

- Outdoor air, extract air, exhaust air and supply air temperature
- Supply air after heat recovery temperature: the supply air between the heat recovery cell and the heater; disabled on a unit without the sensor until the sensor reports a reading
- Water coil temperature (diagnostic): the water coil's freeze protection sensor; disabled by default on models without a water coil
- Relative humidity
- Carbon dioxide (register map 3.4 or newer): the reading of the unit's built-in sensor, in ppm; disabled on a unit without the sensor until the sensor reports a reading
- Ventilation speed: the speed 0–5 the unit runs at, 1 in away mode
- Supply fan output and extract fan output (register map 2.4 or newer): how hard the unit drives each fan, in %
- Supply fan rotation speed and extract fan rotation speed (register map 3.0 or newer): how fast each fan turns, in rpm

### Ventilation running

- **Ventilation running** (binary sensor) — on while both fans turn; off as soon as they are stopped or the unit reports a fan fault, and when a fan has read below 100 rpm for two minutes, judged by most of its readings over the last four minutes (register map 3.0 or newer); the extract fan is exempt while the fireplace function is on

See [Ventilation running](docs/user/CONFIGURATION.md#ventilation-running) for alerts, also in Apple Home.

### Carbon dioxide boost

- **Carbon dioxide boost** (switch, setting) — the unit raises both fans while the carbon dioxide reading is above the limit
- **Carbon dioxide boost limit** (number, setting, 200–3000 ppm) — the reading above which the boost starts

Both need register map 3.4 or newer and the unit's built-in sensor; see [Carbon dioxide](docs/user/CONFIGURATION.md#carbon-dioxide).

### Defrost and heat recovery bypass (diagnostic)

- **Heat recovery bypass** (binary sensor, register map 3.4 or newer) — on while the unit leads the outdoor air past the heat recovery cell, as it does in summer
- **Defrost** (binary sensor, register map 2.8 or newer) — on while the unit defrosts its heat recovery cell; the bypass can turn on with it and the supply air is then cooler than usual, see [Defrost and heat recovery bypass](docs/user/CONFIGURATION.md#defrost-and-heat-recovery-bypass)

### Cooker hood damper (diagnostic)

- **Cooker hood damper** (binary sensor) — open while the unit reports the damper of a connected cooker hood as open; enabled once it opens for the first time, see [Cooker hood damper](docs/user/CONFIGURATION.md#cooker-hood-damper)

### Faults and alarms (diagnostic)

- Fan fault: the unit reports that a fan has stopped
- Emergency stop: the unit has stopped its fans by a Modbus command, its emergency stop circuit or the fire risk alarm
- Fire risk alarm: the unit has detected too high a temperature in the supply or extract air
- Freezing risk alarm: the unit's freeze protection has stopped the fans, usually to keep a water coil from freezing; disabled by default on models without a water coil
- Error codes E0–E8 and E10, one sensor each: the codes the unit's control panel shows; E5 (freeze protection) disabled by default on models without a water coil

HomeKit Bridge leaves these sensors out. See [Faults and alarms](docs/user/CONFIGURATION.md#faults-and-alarms) for what each error code means.

### Filter change reminder

- **Filter change interval** (select) — how many times a year the unit reminds you, off or 1–6
- **Filter change due** (binary sensor, diagnostic) — the unit reminds that it is time to change the filters
- **Reset filter reminder** (button) — restarts the unit's count to the next reminder

The last two are enabled when the reminder is in use. See [Filter change reminder](docs/user/CONFIGURATION.md#filter-change-reminder).

### Number

- Supply air temperature setting (configuration; target temperature in at-home mode, 5–26 °C, 13–26 °C on units with a water coil)
- Supply air away temperature setting (configuration; target temperature in away mode, 5–26 °C; register map 2.3 or newer)
- Supply air minimum temperature setting (configuration; how far the heat recovery bypass may cool the supply air, 10–25 °C; register map 2.1 or newer)
- Bypass extract air threshold (configuration; the extract air temperature above which the heat recovery bypass may open, 15–30 °C; register map 2.1 or newer)
- Bypass outdoor air threshold (configuration; the outdoor air temperature below which the heat recovery bypass stays closed, 1–30 °C, 9–30 °C on units with a water coil; register map 2.1 or newer)
- Bypass adjustment interval (configuration, disabled by default; minutes between the heat recovery bypass's steps, 5–30; register map 2.1 or newer)

See [Temperature and bypass settings](docs/user/CONFIGURATION.md#temperature-and-bypass-settings).

### Boost (register map 2.9 or newer)

- **Boost timer** (select) — 0, 30, 60, 90 or 120 minutes; choosing a time starts a boost, 0 stops it
- **Boost ends** (sensor) — when the running boost ends
- **Boost increase** (number, disabled by default) — how much a boost raises the fan speeds, relative to their current speed

### Switches (depending on firmware)

Available when the device's Modbus register map version supports them:

- **Fireplace function** (≥ 2.5.0, disabled by default) — helps you light a fireplace: raises the air pressure indoors for up to an hour, so that the smoke rises up the chimney
- **Sauna function** (≥ 2.5.0, disabled by default) — keeps the fans from speeding up because of the steam while you are in the sauna
- **Boosted cooling** (configuration; ≥ 2.1.0) — cools the home faster with outdoor air, for example on a summer night: the unit speeds up the fans by itself when it helps

You have to enable the fireplace and sauna switches yourself. When to use each one: [Fireplace function](docs/user/CONFIGURATION.md#fireplace-function), [Sauna function](docs/user/CONFIGURATION.md#sauna-function) and [Boosted cooling](docs/user/CONFIGURATION.md#boosted-cooling).

### Diagnostic sensors (disabled by default)

- Firmware version
- Modbus register version

### Firmware update (diagnostic)

- Firmware: whether Airfi has released a newer firmware than the one in the unit; the update is installed with a USB flash drive, not from Home Assistant

## Actions

The integration adds no actions of its own; control the unit through its entities.

## Network and discovery

Auto-discovery uses UDP multicast:

- Group: `239.255.100.200`
- Port: `3000`

If Home Assistant and the unit are on different VLANs or subnets, discovery requires multicast routing between them.

The first unit is detected through Home Assistant's DHCP discovery, by the start of its MAC address (`BC:97:40:7`). Home Assistant detects it when the unit requests an IP address from your router, so a unit with a static IP address may never be found this way; add it from **Add integration** instead, where the search finds it by its multicast announcement.

Manual setup works without multicast as long as Home Assistant can reach the unit over Modbus TCP.

## IP address changes

If the unit's IP address changes, the integration updates it automatically:

- The unit sends regular announcements to the network; when one arrives from another address than the saved one, the address is saved immediately
- The unit is identified by its serial number
- The new address is saved, and updates continue

You therefore rarely need to reconfigure the unit when your router assigns it a new address.

## Repairs

**The unit is unreachable:** if the unit cannot be reached for more than 10 minutes, Home Assistant shows a repair issue for the integration.
The repair lets you:

- Update the unit's IP address
- Enter the unit's Modbus ID if the unit can be reached but does not respond
- Confirm the address if Home Assistant cannot determine which unit is at it

The connection is tested before the address is saved, and an address that belongs to another Airfi unit is rejected.
After the fix, the integration is reloaded.

**The ventilation is stopped:** if a command has kept the fans stopped for more than 30 minutes, the repair starts them again at the speed you choose. See [Ventilation stopped](docs/user/CONFIGURATION.md#ventilation-stopped).

**The ventilation has stopped unexpectedly:** if a fan has stopped or run below its normal speed for more than 10 minutes and no command stopped it, Home Assistant shows an issue that names the cause (fire risk alarm, freeze protection, emergency stop circuit, fan fault, or a fan that runs below its normal speed with no fault reported) and what to check. See [Ventilation stopped unexpectedly](docs/user/CONFIGURATION.md#ventilation-stopped-unexpectedly).

**The unit needs a software update:** if the unit's software is not supported (register map older than 2.0, or firmware 3.2.0), Home Assistant shows an issue that names the unit's firmware and register map and links to Airfi's software update instructions. After updating, reload the integration. See [Supported Devices](docs/user/CONFIGURATION.md#supported-devices).

## Troubleshooting

- Check that the unit is reachable on your network, on Modbus TCP port `502`
- If entities show **Unavailable**, Home Assistant cannot connect to the unit or read its values
- If units are not found, check that multicast traffic reaches Home Assistant on your network
- If the Airfi app shows the unit but Home Assistant does not find it, your phone and the unit are probably on the same network and Home Assistant on a different one: connect Home Assistant to that network, allow multicast traffic between the two networks, or add the unit manually
- Download diagnostics from **Settings** > **Devices & services** > **Airfi** for a closer look

Enable debug logging in [config/configuration.yaml](config/configuration.yaml):

```yaml
logger:
  default: info
  logs:
    custom_components.airfi_home: debug
```

The integration's own log lines show only the last four digits of a serial number, but Home Assistant's lines name each unit as it is listed, with its full serial number. Remove it before you share the log.

## Documentation

- [Getting Started](docs/user/GETTING_STARTED.md) — Installation, setup, and first steps
- [Configuration Reference](docs/user/CONFIGURATION.md) — All options, entities, and supported devices

<!-- ha-marketplace:exclude-start -->

## Development

- Project guidelines: [AGENTS.md](AGENTS.md)
- Architecture notes: [docs/development/ARCHITECTURE.md](docs/development/ARCHITECTURE.md)
- Tests: `script/test` runs the suite, which covers 100 % of the integration's code; CI fails any change that lowers the coverage

<!-- ha-marketplace:exclude-end -->

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).

[commits-shield]: https://img.shields.io/github/commit-activity/y/janmilinds/ha-airfi.svg?style=for-the-badge
[commits]: https://github.com/janmilinds/ha-airfi/commits/main
[license-shield]: https://img.shields.io/github/license/janmilinds/ha-airfi.svg?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/maintainer-%40janmilinds-blue.svg?style=for-the-badge
[releases-shield]: https://img.shields.io/github/release/janmilinds/ha-airfi.svg?style=for-the-badge
[releases]: https://github.com/janmilinds/ha-airfi/releases
