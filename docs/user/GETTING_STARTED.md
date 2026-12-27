# Getting Started with Airfi

This guide covers installation, setup, and first steps for the Airfi custom integration for Home Assistant.

## What is Airfi?

Airfi is a Home Assistant integration for **Airfi ventilation units** (heat recovery ventilators). It connects to the unit over **Modbus TCP** on your local network and provides, among other things:

- **Ventilation control** — 5 speeds and at-home or away mode; the ventilation never stops, except by a separate button for emergencies and servicing that is disabled by default
- **Temperature and humidity sensors** — outdoor, extract, exhaust, and supply air, and relative humidity
- **Temperature settings** — supply air temperature at home and in away mode, and the minimum supply air temperature
- **Timed boost** — 30 to 120 minutes (register map 2.9 or newer)
- **Control panel card** — a dashboard card laid out like the unit's own panel
- **Automatic device discovery** — finds Airfi units on your network and updates a unit's IP address when it changes

## Prerequisites

- Home Assistant 2026.11 or newer
- An Airfi ventilation unit connected to the same network as Home Assistant, with software on Modbus register map 2.0 or newer (not firmware 3.2.0)

> [!NOTE]
> On Home Assistant 2026.4 to 2026.10, the last release that works is
> [Airfi 1.0.0](https://github.com/janmilinds/ha-airfi/releases/tag/v1.0.0), but it is not recommended: version 2.0.0
> moved the integration to a new domain, so a 1.x install has to be set up again later. Update Home Assistant first and
> install the current version instead.

In an apartment building, the ventilation unit may belong to the housing company, or the housing company may be responsible for maintaining it. Its rules may then decide who can change the unit's settings or stop it, so check with the housing company before you change them from Home Assistant. Stopping the ventilation when a public hazard warning tells you to is the exception: that is up to you, so find out in advance how to stop the ventilation and start it again.

## Installation

### Via the Marketplace (Recommended)

1. Select the button below. It opens Airfi in the Marketplace of your Home Assistant instance; you can also find it
   there under **Settings** > **Marketplace**.

   [![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=janmilinds&repository=ha-airfi&category=integration)

2. Select **Download**

### Manual Installation

1. Download `airfi_home.zip` from the [latest release](https://github.com/janmilinds/ha-airfi/releases/latest)
2. Extract it into `custom_components/airfi_home/` in your Home Assistant configuration directory
3. Restart Home Assistant

## Moving from version 1.x

> [!CAUTION]
> Version 2.0.0 changes the integration's domain from `airfi` to `airfi_home`, so it now installs into
> `custom_components/airfi_home/` instead of `custom_components/airfi/`. Home Assistant cannot move a unit from one
> domain to another, and the Marketplace does not update an integration whose domain changes: its update stops with a
> message asking you to uninstall and install again. So each unit is deleted, the integration is installed again, and
> each unit is added again. Done in this order, the new entities take over the entity IDs of the old ones, so history,
> long-term statistics, automations and dashboards carry on.

1. **Take a backup** of Home Assistant: **Settings** > **System** > **Backups**.
2. **Write down each unit's name and one of its entity IDs**, for example `fan.airfi_model_60_l_ventilation`. The
   entity IDs were formed from the name the unit got when it was first added: Airfi and its model, or the name you
   typed then. Renaming the device later did not change them, so the entity ID shows which name to use. Also write
   down:
   - every entity ID you changed by hand
   - the entities you turned on yourself: the fireplace and sauna switches and the diagnostic sensors are off by
     default
   - the settings of every helper that uses the unit's entities, such as a Statistics helper for a daily mean
     temperature
3. **Delete each unit:** go to **Settings** > **Devices & services** > **Airfi**, open the unit's ⋮ menu and select
   **Delete**. Delete units you chose to ignore too: the Marketplace does not uninstall an integration while any of
   its entries remain. Delete first: if the old unit is still there when the new one is added, the new entities get
   IDs ending in `_2`, and history and automations do not follow.
4. **Install again:** when you delete the last unit, Home Assistant asks whether to uninstall Airfi too. Select
   **Uninstall**; if it does not ask, open Airfi in the Marketplace and uninstall it there. Uninstalling removes
   `custom_components/airfi/`. Then open Airfi in the Marketplace again, for example with the button under
   [Installation](#via-the-marketplace-recommended), download it, and restart Home Assistant. If you installed
   manually, delete `custom_components/airfi/` yourself and extract `airfi_home.zip` into
   `custom_components/airfi_home/`.
5. **Add each unit again:** **Settings** > **Devices & services** > **Add integration** > **Airfi**. The search finds
   the unit at once; you can also select it under **Discovered** if Home Assistant already lists it there. **Give the
   unit the same name it had**: leave the name empty if its entity IDs start with `airfi_model_`, and type the custom
   name otherwise. A different name gives different entity IDs.
6. **Check the entity IDs** against your notes, and change any that differ back in the entity's settings (⚙️ >
   **Entity ID**); history, automations and dashboards follow the ID.
7. **Set again** what belonged to the old entries, since Home Assistant keeps it per domain:
   - entity IDs you changed by hand: rename the new entity to the old ID
   - entities you turned on yourself: turn them on again on the device page, under the entities that are not shown
   - areas, labels, custom entity names and icons
   - hidden entities
   - unit and display precision you chose for an entity
   - which entities are exposed to voice assistants, and their aliases
   - the logger key, if you enabled debug logging: `custom_components.airfi_home`
8. **Create the helpers again** that used the unit's entities, and give each the entity ID it had. Statistics, Trend,
   History stats and Change device type helpers are deleted together with the entity they follow; other helpers stay,
   and work again once the entity IDs are the same as before.
9. **Change templates, cards and automations that used what is gone.** The **Supply air temperature setting** no longer carries
   the measured temperature: read it from the **Supply air temperature** sensor, such as `sensor.airfi_model_60_l_supply_air`.
   The **Device connection** sensor is gone: when the unit cannot be reached, its entities show **Unavailable**.

## Initial Setup

### Found by Home Assistant

After installation and a restart, Home Assistant lists Airfi units under **Settings** > **Devices & services** > **Discovered**:

- The first unit appears when Home Assistant detects it on your network. This happens when the unit gets its IP address from your router, or at the latest within an hour.
- Once one unit is set up, further units appear within seconds, and a new IP address of a unit is picked up immediately.

Select **Add**, give the unit a name if you want one, and select **Submit**.

> [!TIP]
> A unit with a static IP address may not be detected automatically. Add it as described below; the search finds it without the IP address.

### Adding a unit yourself

1. Go to **Settings** > **Devices & services**.
2. Select **Add integration**.
3. Search for **Airfi**.
4. The integration searches your network for Airfi units.

If an Airfi unit is found, you will see a list of discovered devices showing the serial number and model. Select your device and select **Submit**.

### Manual Configuration

If automatic discovery does not find your device, for example because the unit is on a different subnet, choose **Add device manually** and enter:

- **IP address** — the IP address of your Airfi ventilation unit
- **Serial Number** — the device serial number, digits only
- **Model** — select your model from the dropdown list
- **Name** — optional; left empty, the device is named Airfi and its model. The entity IDs are formed from this name, so when you add a unit again, give it the name it had before

The type plate inside the unit shows both the serial number and the exact model. Both are also in the Airfi app, and in [Airfi Cloud](https://cloud.airfi.fi) if the unit is added there.

Modbus TCP port 502 is used automatically. Select **Submit** to test the connection and complete setup. If Home Assistant finds the unit but the unit does not respond, setup asks for the unit's [Modbus ID](./CONFIGURATION.md#modbus-id). Units found by Home Assistant are checked the same way.

## What Gets Created

After successful setup, the integration creates:

### Device

A device entry representing your Airfi ventilation unit with:

- Manufacturer: Airfi
- Model name, such as Model 60 L or Model 100 R
- Serial number
- Firmware and hardware versions

Under **Settings** > **Devices & services** > **Airfi**, each unit is listed by its model and serial number, such as
Model 60 L 12345678, and the device under it has the name given during setup. To rename the device, open it and
rename it there. Renaming the unit in the list changes only the list.

### Entities

| Entity                                                   | Type               | Description                                                                                                                                 |
| -------------------------------------------------------- | ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| **Ventilation**                                          | `fan`              | Speed 1–5; off is away mode, at the lowest speed; **Operating mode** shows a stop                                                           |
| **Outdoor air temperature**                              | `sensor`           | Temperature of incoming outdoor air (°C)                                                                                                    |
| **Extract air temperature**                              | `sensor`           | Temperature of air extracted from the building (°C)                                                                                         |
| **Exhaust air temperature**                              | `sensor`           | Temperature of air exhausted outdoors (°C)                                                                                                  |
| **Supply air temperature**                               | `sensor`           | Temperature of air supplied to the building (°C)                                                                                            |
| **Supply air after heat recovery temperature**           | `sensor`           | Supply air after the heat recovery cell, before the heater (°C); enabled once the unit reports a reading                                    |
| **Water coil temperature**                               | `sensor`           | The water coil's freeze protection sensor (°C; diagnostic, disabled by default without a water coil)                                        |
| **Relative humidity**                                    | `sensor`           | Indoor relative humidity (%)                                                                                                                |
| **Carbon dioxide**                                       | `sensor`           | Carbon dioxide reading (ppm); register map 3.4 or newer, enabled with the sensor                                                            |
| **Ventilation running**                                  | `binary_sensor`    | On while both fans turn                                                                                                                     |
| **Heat recovery bypass**, **Defrost**                    | `binary_sensor`    | The unit leads the air past the heat recovery cell, or defrosts it (diagnostic)                                                             |
| **Cooker hood damper**                                   | `binary_sensor`    | Whether the unit reports a connected cooker hood's damper as open (diagnostic, enabled once it opens)                                       |
| **Fan fault**, **Emergency stop**, **Fire risk alarm**   | `binary_sensor`    | The unit's fault and alarm flags (diagnostic)                                                                                               |
| **Freezing risk alarm**                                  | `binary_sensor`    | The unit's freeze protection has stopped the fans (diagnostic; disabled by default without a water coil)                                    |
| **E0** … **E8**, **E10**                                 | `binary_sensor`    | One sensor per error code (diagnostic; E5 disabled by default without a water coil)                                                         |
| **Filter change due**                                    | `binary_sensor`    | It is time to change the filters (diagnostic, enabled when the reminder is in use)                                                          |
| **Reset filter reminder**                                | `button`           | Restarts the unit's count to the next reminder (enabled when the reminder is in use)                                                        |
| **Filter change interval**                               | `select`           | How many times a year the unit reminds you: off, or 1–6 times                                                                               |
| **Stop ventilation**                                     | `button`           | Stops both fans for emergencies and servicing (disabled by default)                                                                         |
| **Supply air temperature setting**                       | `number`           | Target temperature of the supply air (°C)                                                                                                   |
| **Supply air away temperature setting**                  | `number`           | Target temperature of the supply air in away mode (°C, register map 2.3 or newer)                                                           |
| **Supply air minimum temperature setting**               | `number`           | How far the heat recovery bypass may cool the supply air (°C, register map 2.1 or newer)                                                    |
| **Cooling temperature setting**                          | `number`           | Cooling threshold: the room temperature above which the unit starts cooling the supply air with outdoor air (°C, register map 2.1 or newer) |
| **Boost timer**                                          | `select`           | Starts a boost of 30–120 minutes; 0 stops it (register map 2.9 or newer)                                                                    |
| **Boost ends**                                           | `sensor`           | When the running boost ends (register map 2.9 or newer)                                                                                     |
| **Boost increase**                                       | `number`           | How much a boost raises the fan speeds (disabled by default, register map 2.9 or newer)                                                     |
| **Carbon dioxide boost**, **Carbon dioxide boost limit** | `switch`, `number` | Boosts on the carbon dioxide reading above the limit (enabled with the sensor)                                                              |
| **Fireplace function**                                   | `switch`           | Helps you light a fireplace (disabled by default, register map 2.5 or newer)                                                                |
| **Sauna function**                                       | `switch`           | Keeps the fans from speeding up because of sauna steam (disabled by default, register map 2.5 or newer)                                     |
| **Boosted cooling**                                      | `switch`           | Cools the home faster with outdoor air, for example on a summer night (register map 2.1 or newer)                                           |
| **Firmware**                                             | `update`           | Shows when a newer firmware is available for the unit (diagnostic)                                                                          |
| **Firmware version**                                     | `sensor`           | Current firmware version (diagnostic, disabled by default)                                                                                  |
| **Modbus register version**                              | `sensor`           | Modbus register map version (diagnostic, disabled by default)                                                                               |

All temperature and humidity sensors support **long-term statistics** in Home Assistant.

## First Steps

### Dashboard Cards

The integration brings a card laid out like the unit's control panel: on a dashboard, select **Edit dashboard** > **Add card** and search for **Airfi**. See [Control panel card](./CONFIGURATION.md#control-panel-card).

To show the readings in a list instead, use an entities card:

```yaml
type: entities
title: Airfi Ventilation
entities:
  - entity: fan.airfi_model_60_l_ventilation
  - entity: sensor.airfi_model_60_l_supply_air
  - entity: sensor.airfi_model_60_l_extract_air
  - entity: sensor.airfi_model_60_l_outdoor_air
  - entity: sensor.airfi_model_60_l_relative_humidity
```

### Automations

**Example — boost ventilation for 30 minutes when humidity is high:**

```yaml
automation:
  - alias: "Boost ventilation on high humidity"
    trigger:
      - trigger: numeric_state
        entity_id: sensor.airfi_model_60_l_relative_humidity
        above: 70
    action:
      - action: select.select_option
        target:
          entity_id: select.airfi_model_60_l_boost_timer
        data:
          option: "30"
```

> [!NOTE]
> The boost needs register map 2.9 or newer; see [Boost](./CONFIGURATION.md#boost).

**Example — reduce ventilation at night:**

```yaml
automation:
  - alias: "Night mode ventilation"
    trigger:
      - trigger: time
        at: "22:00:00"
    action:
      - action: fan.set_percentage
        target:
          entity_id: fan.airfi_model_60_l_ventilation
        data:
          percentage: 20
```

### More Use Cases

- **Monitor indoor air quality** — track temperatures and humidity over time using Home Assistant's long-term statistics
- **Away mode control** — turn the Ventilation fan off when everyone leaves home (with presence detection) to put the unit in away mode, and on again when someone returns
- **Dashboard monitoring** — show the ventilation status, temperatures, and humidity on your dashboards
- **Alert on problems** — get notified when [the ventilation stops](./CONFIGURATION.md#ventilation-running), the ventilation unit becomes unreachable or humidity rises above a threshold

## Update interval

The integration reads the unit every 10 seconds, and there is nothing to configure after setup. To update the values on your own schedule, see [Data update mechanism](./CONFIGURATION.md#data-update-mechanism).

## Troubleshooting

### The unit is not found

Home Assistant and the Airfi app both find a unit through the announcements the unit sends to its local network. If
the app on your phone shows the unit but Home Assistant does not find it, the phone and the unit are probably on the
same network and Home Assistant on a different one, for example a different VLAN or subnet.

- Connect Home Assistant to the unit's network, or allow multicast traffic between the two networks
- Or add the unit manually, which only requires that Home Assistant can reach the unit on Modbus TCP port 502

### Connection Failed

If setup fails with connection errors:

1. Verify the IP address is correct and reachable (`ping <ip>`)
2. Ensure nothing is blocking Modbus TCP port 502
3. Check that the Airfi unit is powered on and connected to the network
4. Check Home Assistant logs for detailed error messages

### The unit is found but does not respond

If setup or a repair asks for the unit's Modbus ID, Home Assistant can reach the unit, but the unit does not respond. This usually means the unit uses a Modbus ID other than 1.

1. Look up the Modbus ID in the Airfi app under **Info**, or on the unit in the **Potentiometric setup** menu, item **U1**.
2. Enter it and select **Submit**. Home Assistant tests the ID before saving it.

### Entities Not Updating

Entities show "Unavailable" when Home Assistant cannot reach or read the unit. If they do, or if they stop updating:

1. Check that the ventilation unit is powered on and on the network
2. If the unit's IP address has changed, for example because the router assigned a new one, the integration searches for the unit automatically
3. If another system, such as building automation, reads the unit over Modbus TCP, the two can interrupt each other, because the unit serves one Modbus connection at a time. Set the other system to read less often, for example once a minute, and to close its connection after each read
4. Review logs: **Settings** > **System** > **Logs**
5. Try reloading the integration

### Device Unreachable Repair

If the unit is unreachable for more than 10 minutes, a **repair issue** is created in Home Assistant. Select **Fix** in the repairs panel and enter the unit's IP address; the integration tests the connection before saving.

- If the address belongs to another Airfi unit, it is rejected.
- If Home Assistant cannot determine which unit is at the address, it asks you to confirm. This is normal on networks where the units' announcements do not reach Home Assistant.
- If the unit can be reached but does not respond, for example because its Modbus ID was changed, the repair asks for the [Modbus ID](./CONFIGURATION.md#modbus-id) and saves it with the address.

### Ventilation Stopped Repair

If a command has kept the fans stopped for more than 30 minutes, a **repair issue** is created. Select **Fix**, choose a speed and select **Submit** to start the fans. See [Ventilation stopped](./CONFIGURATION.md#ventilation-stopped).

### Ventilation Stopped Unexpectedly

If a fan has stopped or run below its normal speed for more than 10 minutes and no command stopped it, a **repair issue** names the cause: the fire risk alarm, the freeze protection, the unit's emergency stop circuit, a fan fault, or a fan that runs below its normal speed although the unit reports no fault. Home Assistant cannot restart the fans in these cases; the issue tells you what to check, and closes by itself once both fans run again. See [Ventilation stopped unexpectedly](./CONFIGURATION.md#ventilation-stopped-unexpectedly).

### The unit needs a software update

If the unit's software is too old (register map older than 2.0) or is firmware 3.2.0, which has known issues, setup rejects the unit, and a unit that is already set up shows a **repair issue** with its firmware and register map.

1. Update the unit's software as the [support section of the Airfi website](https://airfi.fi/en/support/) describes, under **Software update**.
2. Reload the integration: **Settings** > **Devices & services** > **Airfi** > ⋮ > **Reload**.

The issue closes by itself once the unit reports supported software. See [Supported Devices](./CONFIGURATION.md#supported-devices).

### A unit is not listed under Discovered

- A unit with a static IP address does not request an address from your router, so Home Assistant may not detect it. Add it from **Add integration**.
- Home Assistant must be on the same network as the unit. In a container, use host networking.
- If the search in **Add integration** finds nothing either, the units' announcements do not reach Home Assistant; see [Network requirements](./CONFIGURATION.md#network-requirements), or add the unit manually.

### Debug Logging

Enable debug logging to troubleshoot issues:

```yaml
logger:
  default: warning
  logs:
    custom_components.airfi_home: debug
```

Add this to `configuration.yaml`, restart, and reproduce the issue.

The integration's own log lines show only the last four digits of a serial number, but Home Assistant's lines name each unit as it is listed, with its full serial number. Remove it before you share the log.

## Removing the Integration

To remove the integration:

1. Go to **Settings** > **Devices & services** > **Airfi**.
2. Open each unit's ⋮ menu and select **Delete**, ignored units included. This removes the unit's device and its entities.
3. When you delete the last unit, Home Assistant asks whether to uninstall Airfi too: select **Uninstall**. If it does not ask, uninstall Airfi in the Marketplace. If you installed manually, delete `custom_components/airfi_home/` yourself.

No other cleanup is needed: the integration does not create any files outside of Home Assistant's database.

> [!TIP]
> If you add the same unit again within 30 days, Home Assistant restores what you had set: the device's area and name, and each entity's ID, name, icon, and hidden or disabled state. History and automations then carry on as before.

## Next Steps

- See [CONFIGURATION.md](./CONFIGURATION.md) for detailed configuration options
- Report issues at [GitHub Issues](https://github.com/janmilinds/ha-airfi/issues)

## Support

- [GitHub Issues](https://github.com/janmilinds/ha-airfi/issues) — bug reports and feature requests
- [GitHub Discussions](https://github.com/janmilinds/ha-airfi/discussions) — questions and help
