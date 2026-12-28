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

A user-friendly Home Assistant integration for Airfi ventilation units (air handling units with heat
recovery), with local control over Modbus TCP. It supports Airfi Models 53 mini, 60, 100, 130, 150, 250 and 350, the C5,
ENT and Arctic models, and ReFit 10, with firmware 2.3.0 or newer (not firmware 3.2.0).

<!-- ha-marketplace:exclude-start -->

[Install it](#installation) from the Marketplace in Home Assistant 2026.11 or newer.

<!-- ha-marketplace:exclude-end -->

> [!CAUTION]
> **Updating from 1.x?** Follow [Moving from version 1.x](#moving-from-version-1x) before you update: delete your units,
> uninstall Airfi and download it again, then add the units back with the same names.

## Why Airfi for Home Assistant

- **Real Home Assistant entities.** The unit appears as a fan with on/off and speed control, where off switches the unit to away mode so the ventilation never stops completely, together with temperature and humidity sensors that carry the right device classes. They work in Apple Home through HomeKit Bridge, and are designed to work with Google Assistant, Alexa and Assist in the same way.
- **Automatic discovery and address updates.** Home Assistant lists Airfi units on your network under **Discovered** automatically, and setup can also search the network, so you do not need to look up an IP address. If a unit later gets a new IP address, the integration picks it up from the unit's next network announcement and keeps working.
- **Local control.** Home Assistant reads and controls the unit over your local network using Modbus TCP. No cloud account and no internet connection are needed. The only thing read from the internet is the newest firmware version and Airfi's description of it, once a day, and you can [turn that off](docs/user/CONFIGURATION.md#firmware-updates).
- **Helps when something is wrong.** Guided repairs help you when the unit stays unreachable or its fans stay stopped, and Home Assistant shows an issue when an alarm or a fault stops a fan or the unit's firmware is not supported. Diagnostics you download have the host and serial number removed.
- **Fits your unit and your language.** You get switches only for the functions your unit's firmware offers, and the integration is translated into English, Finnish, Swedish and Polish.
- **Built to Home Assistant's quality standards.** By its own assessment, the integration reaches the Platinum tier of Home Assistant's [Integration Quality Scale](https://contributors.home-assistant.io/core/quality-scale/); the [assessment](custom_components/airfi_home/quality_scale.yaml) names the evidence for each rule. One rule stays open, which only pymodbus, the Modbus library the integration uses, can meet: its releases are not built and published by a public automated pipeline. Home Assistant itself does not check custom integrations against the scale. Automated tests run every line of the integration's code.

## Features

- **Ventilation:** a fan with speeds 1–5, where off is the unit's away mode, and a sensor that shows whether the fans are running. Separate buttons, disabled by default, stop the fans for public hazard warnings and servicing, or turn on the unit's emergency stop, such as from a smoke detector automation.
- **Air readings:** outdoor, extract, exhaust and supply air temperature, relative humidity, carbon dioxide where the unit has the sensor, and each fan's output and rotation speed.
- **Boost and functions:** a timed boost of 30 to 120 minutes, a carbon dioxide boost, and the fireplace, sauna and boosted cooling functions.
- **Temperature settings:** the supply air temperature at home and in away mode, its minimum, and when the unit leads the outdoor air past the heat recovery cell.
- **Faults and maintenance:** the unit's alarms and error codes, a filter change reminder, and a notice of new firmware for the unit.
- **What the unit is doing:** defrost, heat recovery bypass, and the damper of a connected cooker hood.
- **Control panel card:** a [dashboard card](docs/user/CONFIGURATION.md#control-panel-card) laid out like the unit's control panel, installed with the integration.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/janmilinds/ha-airfi/main/docs/user/images/panel-card-dark.png">
  <img src="https://raw.githubusercontent.com/janmilinds/ha-airfi/main/docs/user/images/panel-card-light.png" alt="The Airfi control panel card in a dashboard" width="420">
</picture>

Which entities you get depends on the unit's model, sensors and firmware, and some are disabled by default. See the
[list of entities](docs/user/GETTING_STARTED.md#entities), and the
[Configuration Reference](docs/user/CONFIGURATION.md#entities) for what each one does.

The values are read from the unit every 10 seconds. The integration adds no actions of its own; control the unit through
its entities.

## Supported models

The unit needs firmware 2.3.0 or newer; firmware 3.2.0 is not supported. The integration includes model mapping for Airfi model families and variants (L/R, Electric/Water, ENT/C5/mini/Arctic where applicable), including:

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

Version 2.0.0 changed the integration's domain from `airfi` to `airfi_home`, and the Marketplace cannot update it in
place. Note each unit's name and entity IDs, delete the units, uninstall Airfi and download it again, then add each unit
back with the same name. History, automations and dashboards carry on when the entity IDs are the same as before.

Follow the [full steps](docs/user/GETTING_STARTED.md#moving-from-version-1x) before you update: they also list what you
have to set again.

## Setup

Once Airfi is installed, Home Assistant lists the units on your network under **Settings** > **Devices & services** >
**Discovered**, the first one within an hour. Select **Add** and confirm. To start right away, or if a unit is not
listed, add the integration yourself:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=airfi_home)

Airfi then searches your network for units. If it finds none, enter the unit's IP address, serial number and model; the
type plate inside the unit shows the last two. More in
[Getting Started](docs/user/GETTING_STARTED.md#initial-setup).

## Repairs

Home Assistant shows a repair issue when:

- **The unit is unreachable** for more than 10 minutes. The repair changes its IP address or Modbus ID.
- **The ventilation is stopped** by speed 0, or by an emergency stop turned on from Home Assistant, for more than 30 minutes. The repair starts the fans again. See [Ventilation stopped](docs/user/CONFIGURATION.md#ventilation-stopped).
- **The ventilation has stopped unexpectedly:** the fire risk alarm or an emergency stop from outside Home Assistant has stopped the fans, or a fan has stopped or run below its normal speed for more than 10 minutes. The issue names the cause and what to check. See [Ventilation stopped unexpectedly](docs/user/CONFIGURATION.md#ventilation-stopped-unexpectedly).
- **The unit needs a software update:** its firmware is too old or is 3.2.0. The issue links to Airfi's instructions.

## Troubleshooting

- **The unit is not found:** Home Assistant and the unit are probably on different networks. Connect them to the same one, or add the unit manually.
- **Entities show Unavailable:** Home Assistant cannot connect to the unit or read its values. Check that the unit is powered on and that nothing blocks Modbus TCP port `502`.
- **The unit is found but does not respond:** it probably uses a [Modbus ID](docs/user/CONFIGURATION.md#modbus-id) other than 1.

More problems and debug logging: [Troubleshooting](docs/user/GETTING_STARTED.md#troubleshooting) in Getting Started.

## Documentation

- [Getting Started](docs/user/GETTING_STARTED.md) — Installation, setup, examples, troubleshooting, and removal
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
