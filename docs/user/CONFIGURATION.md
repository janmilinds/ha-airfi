# Configuration Reference

All configuration options for the Airfi ventilation unit integration.

## Initial Setup

The integration is configured entirely through the Home Assistant UI — no YAML configuration is needed.

### Connection Settings (Config Entry)

These values are set during initial setup and stored in the config entry:

| Option            | Type   | Source                    | Description                                               |
| ----------------- | ------ | ------------------------- | --------------------------------------------------------- |
| **Host**          | string | Auto-discovered or manual | IP address of the ventilation unit                        |
| **Serial Number** | string | Auto-discovered or manual | Unique device identifier, digits only (used as unique ID) |
| **Model Name**    | string | Auto-discovered or manual | Device model (e.g., "Airfi 100 L")                        |
| **Modbus ID**     | number | 1, or asked during setup  | The unit's Modbus ID, 1–247 (see below)                   |

- **Port** is always 502 (Modbus TCP standard) and not configurable
- **No authentication** — Modbus TCP does not use credentials
- **No SSL** — communication is local-network Modbus TCP

When using **automatic discovery**, the host, serial number and model are taken from the unit's network announcement. When using **manual setup**, you must enter these three yourself: host IP, serial number, and model (selected from a dropdown). The type plate inside the unit shows both the serial number and the exact model. Both are also in the Airfi app, and in [Airfi Cloud](https://cloud.airfi.fi) if the unit is added there. The optional name in either path names the device; left empty, it is Airfi and the model. The entity IDs are formed from that name.

### Modbus ID

Almost every unit uses Modbus ID 1, so setup uses 1 without asking. Some installations give a unit another ID, for example the number of the flat. When Home Assistant finds the unit but the unit does not respond, setup asks for its Modbus ID and tests it before adding the unit.

You can find the Modbus ID in the Airfi app under **Info**, or on the unit in the **Potentiometric setup** menu, item **U1**. It is a number from 1 to 247.

### Reconfigure

To change the device IP address or Modbus ID after setup (the serial number and model cannot be changed):

1. Go to **Settings** > **Devices & services**
2. Find **Airfi**
3. Select the three-dot menu (⋮) > **Reconfigure**
4. Enter the new IP address. To change the Modbus ID, open **Advanced**
5. Select **Submit**

If the unit does not respond to the Modbus ID, the form shows an error and keeps **Advanced** open so you can correct it. The integration usually picks up a new IP address automatically, so this is rarely needed. An address that belongs to another Airfi unit is rejected; if Home Assistant cannot determine which unit is at the address, it asks you to confirm.

## Entities

The integration creates one device with the following entities:

### Fan

| Entity          | Description                    | Features                                 |
| --------------- | ------------------------------ | ---------------------------------------- |
| **Ventilation** | Speed and at-home or away mode | 5 speeds (1–5); on = at home, off = away |

The five speeds are the unit's own speed steps, the same ones as on its control panel. When to use each, based on the unit's manual:

| Speed | Shown as | When to use it                                              |
| ----- | -------- | ----------------------------------------------------------- |
| 1     | 20 %     | A long time away, such as a trip                            |
| 2     | 40 %     | Away, or at home when little ventilation is needed          |
| 3     | 60 %     | At home, the normal speed                                   |
| 4     | 80 %     | Somewhat more ventilation than normal, such as when cooking |
| 5     | 100 %    | The most ventilation, such as with many guests              |

Turning the fan off never stops the ventilation: it puts the unit in away mode, which runs it at the lowest speed. Turning it on returns the unit to at-home mode and the speed it had; setting a speed does the same. On reads **Home** and off reads **Away**.

The percentages only number the speeds; they are not how hard the fans run. From the factory, speeds 1–5 run the fans at 30, 40, 50, 75 and 100 % of their power, and your installer has usually adjusted these to your home. **Supply fan output** and **Extract fan output** show the actual percentages.

While the fans are stopped by [Stop ventilation](#stop-ventilation), or by another system that sets the speed to 0, **Ventilation** is off as well. It still reads **Away**, but its icon is a crossed-out fan instead of the away icon. Turning it on then starts the fans at speed 3, and choosing a speed starts them at that speed. Turning it off changes nothing while the fans are stopped by a command: the unit's away mode would start them at the lowest speed.

**Ventilation** has an **Operating mode** attribute that shows whether the fans are stopped or in away mode:

| Operating mode | Value     | When                                               |
| -------------- | --------- | -------------------------------------------------- |
| **Home**       | `home`    | At-home mode                                       |
| **Away**       | `away`    | Away mode, which runs the fans at the lowest speed |
| **Stopped**    | `stopped` | The speed is 0, or the unit's emergency stop is on |

A stop wins over away mode: when the fans are stopped in away mode, the operating mode is **Stopped**. The unit's emergency stop can come from the [Emergency stop button](#emergency-stop), its emergency stop circuit, the fire risk alarm or a command another system sends over Modbus. The unit then reports speed 0, so **Ventilation** is off with the crossed-out fan icon. Neither turning **Ventilation** on nor choosing a speed starts the fans while the emergency stop is on; [Ventilation stopped unexpectedly](#ventilation-stopped-unexpectedly) tells how it ends. The attribute does not show a stop by the freeze protection or a fan fault. These show on their own sensors, the error codes and **Ventilation running**, which turns off for every stop: to trigger on a stop, use **Ventilation running**.

Use the attribute as a condition, so that an automation leaves the fans alone while they are stopped on purpose. For example, to return to at-home mode when someone comes home, without ending a stop made for a hazard warning:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: zone.home
    above: 0
conditions:
  - condition: not
    conditions:
      - condition: state
        entity_id: fan.airfi_model_60_l_ventilation
        attribute: operating_mode
        state: stopped
actions:
  - action: fan.turn_on
    target:
      entity_id: fan.airfi_model_60_l_ventilation
```

An automation that turns **Ventilation** off when everyone leaves needs no such condition: turning it off leaves a stop as it is.

A tile card shows the state, which reads **Away** during a stop. To show the operating mode instead, so that the card reads **Stopped**:

```yaml
type: tile
entity: fan.airfi_model_60_l_ventilation
state_content: operating_mode
```

### Stop ventilation

| Entity               | Type   | Category      | Description                           |
| -------------------- | ------ | ------------- | ------------------------------------- |
| **Stop ventilation** | button | configuration | Stops both fans (disabled by default) |

> [!WARNING]
> Stop the ventilation only for a short, real need, and start it again as soon as the need is over. The unit's installation and user manual says the unit must always be on and is switched off only for maintenance. While the ventilation is stopped, the moisture from showers, cooking, laundry and breathing stays indoors. It can condense on cold surfaces, and over time the structures can get damp and grow mould ([Motiva](https://www.motiva.fi/tietopankki/ilmanvaihto-taloyhtiossa/)). Carbon dioxide and emissions from building materials build up, which can cause headaches and tiredness. Where the ground has radon, its level indoors rises while the ventilation is off ([STUK](https://stuk.fi/en/radon-concentration-during-working-hours)).

The ventilation should run all the time, and of the integration's controls, only this one and the [emergency stop](#emergency-stop) stop it. **Stop ventilation** is for the times when it has to stop: when a public hazard warning tells you to switch off ventilation, or while you service the unit. In an apartment building, servicing the unit may be the housing company's job, but stopping it for a public hazard warning is up to you: find out in advance how to stop the ventilation and start it again, and enable this button before you need it. The button is disabled by default and is a configuration entity, so it stays off auto-generated dashboards and out of HomeKit Bridge and voice assistants. To use it, go to **Settings** > **Devices & services** > **Entities**, select **Stop ventilation**, select the settings icon (⚙) and turn on **Enable entity**.

**Which unit has the button:** models 250 and 350, except their ENT models, have it on any supported firmware. On every other model the integration creates the button from firmware 3.8.0. Firmware 3.4.0 and older refuses speed 0 on them, so use the [emergency stop](#emergency-stop) there instead. If you enabled the button before version 2.4.0 of the integration, it stays, but on such a unit pressing it shows an error and the fans keep running. The device page shows the unit's model and firmware. After a [firmware update](#firmware-updates) to 3.8.0 or newer, the button is added by itself, disabled as described above. Test it once before you rely on it.

Pressing it sets the speed to 0, which stops both fans. They stay stopped until a speed is set again, also when **Ventilation** is turned off: turning it on starts them at speed 3, and choosing a speed starts them at that speed, also on the unit's own control panel. After 30 minutes Home Assistant shows the [Ventilation stopped](#ventilation-stopped) repair, which starts them too. While the fans are stopped, the **Operating mode** of **Ventilation** is **Stopped**, **Ventilation running** is off and the control panel card shows **Stopped**. The unit reports no fault for this stop, so **Emergency stop** and **E1** stay off. A power cut ends the stop: the fans start again when the power comes back. If the ventilation still has to be off, press the button again.

Home Assistant does not ask for confirmation when the button is pressed. To be asked first, add it to a dashboard as a button card whose tap action asks:

```yaml
type: button
entity: button.airfi_model_60_l_stop_ventilation
tap_action:
  action: perform-action
  perform_action: button.press
  target:
    entity_id: button.airfi_model_60_l_stop_ventilation
  confirmation:
    text: Stop the ventilation?
```

To stop the ventilation during a hazard warning and start it again when the warning ends:

```yaml
triggers:
  - trigger: state
    entity_id: input_boolean.hazard_warning
    to: "on"
    id: warning
  - trigger: state
    entity_id: input_boolean.hazard_warning
    to: "off"
    id: all_clear
mode: queued
actions:
  - wait_template: "{{ not is_state('button.airfi_model_60_l_stop_ventilation', 'unavailable') }}"
    timeout: "00:00:20"
  - choose:
      - conditions:
          - condition: trigger
            id: warning
        sequence:
          - action: button.press
            target:
              entity_id: button.airfi_model_60_l_stop_ventilation
      - conditions:
          - condition: trigger
            id: all_clear
        sequence:
          - action: fan.turn_on
            target:
              entity_id: fan.airfi_model_60_l_ventilation
```

The first step waits while the button is unavailable, such as after a missed update: Home Assistant skips a press of an unavailable button without an error. With `mode: queued`, a warning that ends during the wait is not missed. Replace `input_boolean.hazard_warning` with whatever tells you about the warning: a toggle helper you turn on yourself, or an entity of an integration that reports public warnings in your area. `fan.turn_on` starts the fans at speed 3; to start them at another speed, use `fan.set_percentage` instead, at 20 % per speed step.

### Emergency stop

| Entity                     | Type   | Category      | Description                                                           |
| -------------------------- | ------ | ------------- | --------------------------------------------------------------------- |
| **Emergency stop**         | button | configuration | Stops both fans until the stop is released (disabled by default)      |
| **Release emergency stop** | button | configuration | Ends the emergency stop (disabled by default, enabled with the other) |

> [!WARNING]
> The [warning about stopping the ventilation](#stop-ventilation) applies here too: stop it only for a short, real need, and start it again as soon as it is safe.

**Which stop to use:** every unit has the emergency stop, also the older ones without **Stop ventilation**. The two differ in what ends them:

- **Stop ventilation** ends as soon as anyone sets a speed: another person at the control panel, a schedule or an automation. It suits servicing the unit, or a time when you are at home and in charge.
- The **emergency stop** holds until it is released, whatever speed or away mode is set. It suits an automation that has to keep the fans stopped, such as one for a smoke detector.

To use the emergency stop, go to **Settings** > **Devices & services** > **Entities**, select the button **Emergency stop** (a sensor has the same name), select the settings icon (⚙) and turn on **Enable entity**. **Release emergency stop** is then enabled as well, within about a minute, unless you have disabled it yourself. Test both buttons once before you rely on them.

The **Emergency stop** button turns on the unit's own emergency stop, which stops both fans at once. The **Emergency stop** sensor and **E1** turn on, **Ventilation running** turns off, and the **Operating mode** of **Ventilation** is **Stopped**. If the stop is still on after 30 minutes, Home Assistant shows a [repair issue](#ventilation-stopped) that releases it.

**Release emergency stop** starts the fans again at the speed the unit had, or at one that was set during the stop, and in away mode if that was on. The fans take up to half a minute to reach their full speed. Pressing it without a stop changes nothing. It shows an error, and the fans stay stopped, when:

- the fire risk alarm or the freeze protection has stopped the fans, or stops them right after the release: check the alarm on the unit first
- something else holds the stop, such as a device wired to the unit's emergency stop circuit

> [!IMPORTANT]
> Neither the unit's control panel nor speeds set in the Airfi app end the emergency stop, and the control panel may not show it: it can look as if the unit works although the fans stand still. Make sure that everyone at home knows this and can release the stop. Without Home Assistant, restart the unit in the Airfi app's settings, or switch the unit off and on again. A power cut ends the stop as well, so check after one whether the fans still have to be stopped.

Home Assistant does not ask for confirmation when the button is pressed. A button card that asks first is shown under [Stop ventilation](#stop-ventilation); use `button.airfi_model_60_l_emergency_stop` in it instead.

**Example — stop the ventilation when a smoke detector goes off:**

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.hallway_smoke
    to: "on"
actions:
  - wait_template: "{{ not is_state('button.airfi_model_60_l_emergency_stop', 'unavailable') }}"
    timeout: "00:00:20"
  - action: button.press
    target:
      entity_id: button.airfi_model_60_l_emergency_stop
    continue_on_error: true
  - wait_template: "{{ is_state('binary_sensor.airfi_model_60_l_emergency_stop', 'on') }}"
    timeout: "00:00:20"
  - action: notify.notify
    data:
      message: >-
        {{ 'Smoke detected. The ventilation has stopped.' if wait.completed
           else 'Smoke detected, but the ventilation could not be stopped.' }}
```

The first step waits for the button, as in the example under [Stop ventilation](#stop-ventilation). The message goes by the unit's own **Emergency stop** sensor, so it is right also when the unit did not receive the command. Replace `binary_sensor.hallway_smoke` with your smoke detector, and `notify.notify` with the notify action of your phone.

The example does not start the ventilation when the detector goes quiet, because that alone does not show that the air is safe to spread. Release the stop yourself after you have checked the home. Smoke from burnt food stops the ventilation too, and it then stays stopped until someone releases it.

> [!CAUTION]
> This automation does not replace a smoke alarm, or a fire alarm or smoke detector wired to the unit's emergency stop circuit. It works only while Home Assistant, your network, the detector and the unit all work.

**Example — stop the ventilation during a hazard warning, also on units without Stop ventilation:**

```yaml
triggers:
  - trigger: state
    entity_id: input_boolean.hazard_warning
    to: "on"
    id: warning
  - trigger: state
    entity_id: input_boolean.hazard_warning
    to: "off"
    id: all_clear
mode: queued
actions:
  - wait_template: "{{ not is_state('button.airfi_model_60_l_emergency_stop', 'unavailable') }}"
    timeout: "00:00:20"
  - choose:
      - conditions:
          - condition: trigger
            id: warning
        sequence:
          - action: button.press
            target:
              entity_id: button.airfi_model_60_l_emergency_stop
      - conditions:
          - condition: trigger
            id: all_clear
        sequence:
          - action: button.press
            target:
              entity_id: button.airfi_model_60_l_release_emergency_stop
```

The first step waits for the buttons, and `mode: queued` keeps a warning that ends during the wait, as in the example under [Stop ventilation](#stop-ventilation). The release is automatic, because the end of the warning means that it is safe to ventilate again.

#### Emergency stop in Apple Home

With the emergency stop in Apple Home, you can stop the ventilation from your iPhone, also while you are away: for example when a public hazard warning is given for the area around your home. Apple Home needs a home hub, such as an Apple TV or a HomePod, to work away from home. If you can already open Home Assistant while away, you do not need this: use the buttons there.

HomeKit Bridge leaves both buttons out until you include them yourself:

1. Enable the button **Emergency stop** as described [above](#emergency-stop), and wait until **Release emergency stop** is enabled as well.
2. Go to **Settings** > **Devices & services** > **HomeKit Bridge** and open the options of your bridge.
3. Set **Inclusion mode** to **include**, and add **Button** to **Domains to include**. Keep the domains that are already selected.
4. On the next page, add both buttons to **Entities**, and leave the entities that are already there. If you select nothing from a domain, the bridge includes the whole domain, except configuration and diagnostic entities. If the bridge was set to **exclude** before, the entities you had excluded come back: to keep them out, select the ones you want from their domain instead.
5. Go through the remaining pages. The buttons then appear in the Home app as two switches.

**In the Home app:** turn on the **Emergency stop** switch to stop the ventilation, and the **Release emergency stop** switch to start it again. Each switch turns itself off after about 10 seconds, because it only presses the button. This does not end the stop, and neither does turning the switch off yourself.

**Check that the ventilation stopped:** the switch looks the same when the unit did not receive the command. Look at [**Ventilation running**](#ventilation-running) instead, which Apple Home shows as an occupancy sensor: when the fans have stopped, it no longer detects occupancy. Make sure that the bridge includes it too, and turn on its notifications to be alerted when the ventilation stops.

> [!IMPORTANT]
> The Home app does not ask for confirmation, Siri can turn on the switches too, and so can everyone who can control your home in the Home app. Test both switches once while you are at home, and once over mobile data with Wi-Fi turned off. The remote stop works only while your internet connection, the home hub, Home Assistant and the unit all work. Remember to release the stop when the danger is over.

### Temperature and bypass settings

| Entity                                     | Type   | Range    | Description                                                               |
| ------------------------------------------ | ------ | -------- | ------------------------------------------------------------------------- |
| **Supply air temperature setting**         | number | 5–26 °C  | Target supply air temperature in at-home mode                             |
| **Supply air away temperature setting**    | number | 5–26 °C  | Target supply air temperature in away mode                                |
| **Supply air minimum temperature setting** | number | 10–25 °C | Lowest supply air temperature the heat recovery bypass cools to           |
| **Bypass extract air threshold**           | number | 15–30 °C | Extract air temperature above which the heat recovery bypass may open     |
| **Bypass outdoor air threshold**           | number | 1–30 °C  | Outdoor air temperature below which the heat recovery bypass stays closed |
| **Bypass adjustment delay**                | number | 5–30 min | Time between the heat recovery bypass's steps; disabled by default        |

The first three set how warm the air is that the unit brings into the rooms, not the room temperature; the bypass settings decide when the unit leads the outdoor air past the heat recovery cell. The first two matter in cold weather, the others in warm weather:

- **Supply air temperature setting**: how warm the unit heats the supply air while someone is at home. Airfi recommends 17 °C, which is also the factory setting: air 3–4 °C cooler than the room mixes well with the room air, and a higher setting uses more energy. On a unit with a water coil, the setting starts at 13 °C, the lowest the unit accepts there.
- **Supply air away temperature setting**: the same while away mode is on (firmware 2.9.3 or newer). Set it lower than the at-home setting to save heating energy while nobody is at home. Factory setting 17 °C.
- **Supply air minimum temperature setting**: how cool the supply air may get when the unit cools the home with outdoor air. Lower it for more cooling on summer nights, raise it if the incoming air feels cold. Factory setting 14 °C. In warm weather the bypass lets outdoor air pass the heat recovery cell to cool the home; when the supply air falls below the minimum, the unit turns the bypass back towards heat recovery. [Boosted cooling](#boosted-cooling) also runs only while the supply air is warmer than the minimum. The heater does not use the minimum.
- **Bypass extract air threshold**: how warm the extract air, the air drawn from the rooms, must be before the heat recovery bypass may open. Above it, the unit leads the outdoor air past the heat recovery cell, so the supply air is no longer warmed by the air leaving the home; below it, the unit turns the bypass back towards heat recovery. The bypass also opens only while the extract air is warmer than the outdoor air, the supply air is warmer than the minimum, and the outdoor air is no colder than the bypass outdoor air threshold. The extract air comes from every extract point at once, so a heated sauna or the kitchen can make it warmer than the rooms: compare the threshold with **Extract air temperature**, not with a room thermometer. Factory setting 22 °C. Above the extract air temperature you usually have, the bypass opens only when the home gets too warm. Set lower, it opens whenever the outdoor air allows, also on mild winter days. [Boosted cooling](#boosted-cooling) uses the same threshold.
- **Bypass outdoor air threshold**: how warm the outdoor air must be before the heat recovery bypass may open. When the outdoor air is colder, the unit closes the bypass, whatever the other settings say, and the heat recovery cell warms the supply air. Factory setting 9 °C. Lower it to cool the home with outdoor air on cool spring and autumn days too; the supply air minimum still keeps the supply air from getting too cold. On a unit with a water coil, the threshold starts at 9 °C, the lowest the unit accepts there. [Boosted cooling](#boosted-cooling) uses the same threshold.
- **Bypass adjustment delay**: how long the unit waits between moving the bypass one step towards open or closed. Factory setting 5 minutes. A shorter delay brings the supply air to the minimum sooner; a longer one lets the supply air settle between the steps. It is disabled by default: [enable it](#enabling-and-disabling-entities) to change it.

While the bypass is open, it keeps the supply air from getting colder than the minimum. When the outdoor air is colder than the minimum, it holds the supply air at about the minimum; when the outdoor air is warmer, the bypass stays fully open and the supply air is about as warm as the outdoor air, until the outdoor air is warmer than the extract air and the bypass closes. A heater that runs at the same time still warms the supply air to the supply air temperature setting: a water coil, or an electric heater while the outdoor air is below the heater's limit. While the bypass is closed, the supply air is often warmer than the setting: the heat recovery cell warms it with heat from the air leaving the home, which costs nothing and lowers your home's heating need. The setting decides only how far the heater warms air that is colder. On a unit with an electric heater, the heater runs only while the outdoor air is colder than a limit set in the Airfi app or on the unit's control panel, 8 °C from the factory.

To keep the supply air at the setting in mild weather too, set the minimum to the same temperature as the supply air temperature setting, and the bypass extract air threshold below the extract air temperature you usually have. An [automation](#automations-for-the-temperature-and-bypass-settings) can keep the minimum with the setting. When the outdoor air is warmer than the bypass outdoor air threshold but colder than the setting, the bypass then holds the supply air at about the setting, and the heat recovered above it is lost. For a lower supply air or away mode temperature to take effect in warm weather, set the minimum no higher than that temperature. Cool supply air can make moisture condense in the ducts, which is why the minimum is 14 °C from the factory: lower it only when the ducts are insulated against condensation.

These are the unit's own settings, the same ones its control panel sets, and changing one of them never changes the others. They are settings rather than everyday controls, so Home Assistant shows them under **Configuration** on the device page and leaves them out of the dashboard it creates on its own.

Earlier versions of the integration set the minimum to the supply air temperature setting whenever that setting changed. The unit keeps the minimum they last set until you change it.

### Automations for the temperature and bypass settings

The unit stores each of these settings permanently whenever it changes, so let an automation change them a few times a day, not every few minutes. The bypass moves one step at a time, one bypass adjustment delay apart, so a change takes effect gradually.

**Minimum that follows the supply air temperature setting:** for a steady supply air temperature, keep the minimum at the setting, or a little below it. This automation sets the minimum 2 °C below the setting whenever the setting changes; remove `- 2` to keep the two the same. The minimum accepts 10–25 °C, so the template keeps the value in that range.

```yaml
triggers:
  - trigger: state
    entity_id: number.airfi_model_60_l_supply_air_temperature_setting
    not_to:
      - unavailable
      - unknown
actions:
  - action: number.set_value
    target:
      entity_id: number.airfi_model_60_l_supply_air_minimum_temperature_setting
    data:
      value: >-
        {{ [[states('number.airfi_model_60_l_supply_air_temperature_setting') | float - 2, 10] | max, 25] | min }}
```

**Bypass by your own room thermometer:** the unit compares the bypass extract air threshold with the extract air, which comes from every extract point at once: a heated sauna, the kitchen or a fireplace room warms it even when the other rooms are not warm. The bypass then opens and the supply air can fall to the minimum, which can feel like a draft. To let a room thermometer decide instead, lower the threshold when the room gets warm and raise it when the room has cooled down:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.living_room_temperature
    above: 23.5
    id: warm
  - trigger: numeric_state
    entity_id: sensor.living_room_temperature
    below: 22.5
    id: cool
actions:
  - action: number.set_value
    target:
      entity_id: number.airfi_model_60_l_bypass_extract_air_threshold
    data:
      value: "{{ 15 if trigger.id == 'warm' else 30 }}"
```

At 15 °C the bypass may open whenever the outdoor air allows; at 30 °C it stays closed. The gap between 22.5 and 23.5 °C keeps the automation from changing the setting back and forth. Replace `sensor.living_room_temperature` with your own thermometer.

**Sauna or fireplace only:** if the room thermometer automation is more than you need, raise the threshold to 30 °C when the sauna heater is turned on or the [fireplace function](#fireplace-function) turns on, and set it back when it turns off. Do it when the heater starts: the [sauna function](#sauna-function) does not keep the bypass closed.

**Other ideas:** lower the minimum for the night in summer, when cool air does not bother anyone, and raise it again in the morning. Or keep the threshold high in the heating season, so that the heat recovered from the extract air stays in the home, and return it to 22 °C for the summer.

### Boosted cooling

**Boosted cooling** (switch) cools the home faster with outdoor air, for example on a summer night after a hot day. When the rooms are too warm and it is cooler outdoors, the unit already lets the outdoor air in past the heat recovery cell. With boosted cooling on, it also speeds up the fans, so more cool air comes in.

**When to use it:** turn it on for the summer and leave it on. The unit then speeds up the fans by itself when that cools the home, and slows them down again when it does not. Turn it off if the fans are too loud at night. It cools with outdoor air only, so it does not help while it is as warm outdoors as indoors.

**When the fans speed up:** turning the switch on does not speed them up at once. All of these have to be true:

- The extract air, the air drawn from the rooms, is warmer than the outdoor air and warmer than the [bypass extract air threshold](#temperature-and-bypass-settings), 22 °C from the factory.
- The outdoor air is no colder than the [bypass outdoor air threshold](#temperature-and-bypass-settings), 9 °C from the factory, and the unit leads all of it past the heat recovery cell.
- The supply air is warmer than the [supply air minimum temperature setting](#temperature-and-bypass-settings).
- Neither the [sauna function](#sauna-function) nor the unit's humidity boost is on.

**How much they speed up:** the warmer the rooms, the more. If the fans speed up too much or too little, change the control factor for boosted cooling on the unit, in the **Potentiometric setup** menu, item **P3**: 10–100 %, 15 % from the factory.

Boosted cooling is off from the factory. Like the temperature settings, it shows under **Configuration** on the device page and is left out of the dashboard Home Assistant creates on its own. On a unit added with an earlier version of the integration, the switch stays disabled until you [enable it](#enabling-and-disabling-entities).

### Boost

A boost airs the home more for a while, like the boost key on the unit's own control panel: when you cook, after a shower, or when you have guests. When the time runs out, the fans return to the selected speed by themselves.

| Entity             | Type                                  | Description                                                                                                                            |
| ------------------ | ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **Boost timer**    | select: 0, 30, 60, 90, 120 minutes    | Choosing a time starts a boost or changes the running one; 0 stops it. The state is the remaining time, rounded up to the next option. |
| **Boost ends**     | sensor, timestamp                     | When the running boost ends; unknown when no boost runs.                                                                               |
| **Boost increase** | number, 0–100 % (disabled by default) | How much a boost speeds up the fans, 30 % from the factory.                                                                            |

**Boost increase** is relative to the speed the fans run at: with 30 %, a fan running at 50 % runs at 65 % during the boost. Raise it if a boost does too little, and lower it if a boost is too loud.

**At high speeds a boost may do nothing:** if either fan would go above 100 %, the unit does not boost at all. With the factory settings this happens at speed 5, where the fans already run at full power, and at speed 4 too if the increase is above 33 %.

The unit updates the remaining time once a minute. The boost needs firmware 3.4.0 or newer; on older firmware these entities are not created.

> [!TIP]
> To start a boost of the time already shown again, choose a longer time, or run the action from an automation: selecting the option a dashboard already shows has no effect.

> [!IMPORTANT]
> The options are numbers written as text. In YAML, quote them, also in a state trigger or condition (`to: "0"`); a template can pass the minutes as they are (`option: "{{ minutes }}"`).

**Example — boost for 30 minutes when the bathroom humidity rises:**

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.bathroom_humidity
    above: 70
actions:
  - action: select.select_option
    target:
      entity_id: select.airfi_model_60_l_boost_timer
    data:
      option: "30"
```

### Fireplace function

**Fireplace function** (switch, disabled by default) makes it easier to light a fireplace. The unit brings in more air than it takes out, which raises the air pressure indoors. The smoke then rises up the chimney more easily instead of coming into the room.

**When to use it:** turn it on just before you light the fire, and turn it off once the fire burns and the chimney draws well. It also helps when a cooker hood or a central vacuum cleaner takes a lot of air out of the home.

**How long it stays on:** it turns off by itself after one hour, and the fans return to the selected speed. Turning it on again from an automation while it is on starts a new hour.

**Fan speeds:** while it is on, the fans run at the speeds set for this function, whichever speed is selected: from the factory, the supply fan at 70 % and the extract fan at 35 %. If the chimney still does not draw, or the fans are too loud, change these on the unit, in the **Potentiometric setup** menu, items **N3** (supply fan) and **N4** (extract fan).

The switch needs firmware 3.0.2 or newer; [enable it](#enabling-and-disabling-entities) to use it. If a fireplace switch is wired to the unit, this switch also shows as on while the wired one keeps the function on. How long it then stays on depends on the wiring and the unit's own settings.

### Sauna function

**Sauna function** (switch, disabled by default) keeps the fans from speeding up because of the steam while you are in the sauna. Normally the unit increases the ventilation by itself when the humidity in the extract air rises, for example after a shower. With the sauna function on, it does not react to the humidity.

**When to use it:** turn it on when you go to the sauna. If you turn it on already when the heater starts, it may turn off before you have finished. Turn it off when you are done: the unit then increases the ventilation again if the air is humid, which helps the rooms dry.

**How long it stays on:** it turns off by itself when the sauna time set on the unit has passed, or when you turn on away mode. The time is 0.5–4 hours, half an hour from the factory. If your sauna evenings are longer, set a longer time on the unit, in the **Potentiometric setup** menu, item **N5**.

**What it does not stop:** only the boost from the unit's built-in humidity sensor and [boosted cooling](#boosted-cooling) wait while it is on. You can still change the speed, and the [carbon dioxide boost](#carbon-dioxide) works as usual.

The switch needs firmware 3.0.2 or newer; [enable it](#enabling-and-disabling-entities) to use it.

### Sensors

| Entity                                                        | Device Class | Unit | State Class | Description                                                |
| ------------------------------------------------------------- | ------------ | ---- | ----------- | ---------------------------------------------------------- |
| **Supply air temperature**                                    | temperature  | °C   | measurement | Air brought into the rooms, after the heater               |
| **Supply air after heat recovery temperature**                | temperature  | °C   | measurement | Supply air after the heat recovery cell, before the heater |
| **Extract air temperature**                                   | temperature  | °C   | measurement | Air drawn from rooms                                       |
| **Outdoor air temperature**                                   | temperature  | °C   | measurement | Outside air intake                                         |
| **Exhaust air temperature**                                   | temperature  | °C   | measurement | Air exhausted outside                                      |
| **Water coil temperature**                                    | temperature  | °C   | measurement | The water coil's freeze protection sensor (diagnostic)     |
| **Relative humidity**                                         | humidity     | %    | measurement | Relative humidity                                          |
| **Ventilation speed**                                         | —            | —    | measurement | The speed 0–5 the unit reports                             |
| **Supply fan output**, **Extract fan output**                 | —            | %    | measurement | How hard the unit drives the fan; firmware 2.9.3 or newer  |
| **Supply fan rotation speed**, **Extract fan rotation speed** | —            | rpm  | measurement | How fast the fan turns; firmware 3.8.0 or newer            |

All sensors report `measurement` state class, making them suitable for long-term statistics in Home Assistant.

If a temperature sensor in the unit is missing or broken, the unit reports a value below −55 °C, and the temperature shows unknown instead.

**Supply air after heat recovery temperature:** many units have no sensor in this place. The sensor is disabled until the unit reports a reading, and shows unknown if the reading stops. With the outdoor and extract air temperatures it shows how well the heat recovery cell works: (after heat recovery − outdoor) ÷ (extract − outdoor). The **Supply air temperature** is the one the temperature settings control.

**Water coil temperature:** the temperature the unit's freeze protection watches on a water coil. It is enabled by default only on models with a water coil; on other models the unit does not use it.

**Ventilation speed:** in away mode it shows 1, the speed the unit runs at. A boost leaves it at the selected speed; the fan output and rotation speed show the boost.

**Output and rotation speed:** the output is the percentage the unit drives the fan at, which follows the fan settings of the current speed. The rotation speed is what the fan actually does. A fan that does not turn while its output is above 0 % points to a fault. While the fans are stopped, the output shows 0 %, and the rotation speed 0 or a few dozen rpm.

**Which unit shows which fan sensor:** before firmware 2.9.3, the unit reports no fan output, and before firmware 3.8.0 it reports 0 rpm while the fans run. The integration creates these sensors only when the unit's firmware reports them, so an older unit does not show values that look like a stopped fan. The device page shows the unit's firmware.

### Ventilation running

| Entity                  | Device Class | Enabled | Description             |
| ----------------------- | ------------ | ------- | ----------------------- |
| **Ventilation running** | running      | yes     | On while both fans turn |

The sensor is off when either fan has stopped or runs below its normal speed, also while the other one runs: the unit needs both to ventilate as it should.

- **At once**, when the speed is 0, or when the unit reports an emergency stop, a freezing risk alarm or a fan fault.
- **After two minutes**, when a fan turns slower than 100 rpm, even if the unit reports no fault and whatever stopped it, such as another system that sets the fan's output to 0 %. The sensor counts the readings of the last four minutes and turns off when more than half are below 100 rpm and the fan first read low at least two minutes ago, so a single reading in either direction does not decide it. When the fan turns again, the sensor turns back on once most of the readings are above the limit again, which takes up to about two minutes. This needs the fan rotation speeds, which a unit reports from firmware 3.8.0.

Away mode runs the fans at the lowest speed, so the sensor stays on. So does the fireplace function, even when its settings stop the extract fan: the unit raises the pressure indoors on purpose then, and the sensor counts the fan again once the function ends. A supply fan that stops during the function still turns the sensor off.

The **Stop cause** attribute shows why the sensor is off. It names the same cause as the [repair issue](#ventilation-stopped-unexpectedly):

| Stop cause                             | Value                | Meaning                                                                                                         |
| -------------------------------------- | -------------------- | --------------------------------------------------------------------------------------------------------------- |
| **Speed 0**                            | `speed_0`            | The speed is set to 0, such as with **Stop ventilation**                                                        |
| **Fire risk alarm**                    | `fire_risk_alarm`    | The fire risk alarm has stopped the fans, also when the alarm is over but the unit waits for a separate reset   |
| **Freeze protection**                  | `freezing_risk`      | The freeze protection has stopped the fans, also when its alarm is over but the unit waits for a separate reset |
| **Emergency stop from Home Assistant** | `own_emergency_stop` | The **Emergency stop** button has stopped the fans                                                              |
| **Emergency stop**                     | `emergency_stop`     | The emergency stop is on for another reason                                                                     |
| **Fan fault**                          | `fan_fault`          | The unit reports that a fan has stopped                                                                         |
| **Fan problem**                        | `fan_problem`        | A fan runs below its normal speed, and the unit reports no fault                                                |

The attribute is empty while both fans run, and when a fan has stopped only because another system has set its output to 0 %.

To get a notification when the ventilation stops:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.airfi_model_60_l_ventilation_running
    to: "off"
actions:
  - action: notify.notify
    data:
      message: The ventilation has stopped.
```

The trigger has no `from`, so that it also works when an update fails just before the stop is seen. If the connection to the unit is lost and restored while the ventilation is stopped, you get the notification again.

To name the cause in the notification, use this message instead. It gives the cause in the language of Home Assistant, such as **Fire risk alarm**, and leaves it out when the attribute is empty:

```yaml
message: >-
  The ventilation has stopped.
  {% if trigger.to_state.attributes.stop_cause %}
  Cause: {{ state_attr_translated(trigger.entity_id, 'stop_cause') }}.
  {% endif %}
```

To act on one cause only, compare the value, such as `fire_risk_alarm`, in a template condition:

```yaml
conditions: "{{ trigger.to_state.attributes.stop_cause == 'fire_risk_alarm' }}"
```

**HomeKit:** Apple Home has no sensor type for this, so HomeKit Bridge shows it as an occupancy sensor: occupancy is detected while the fans turn. In the Home app, you can turn on its notifications or use it in an automation to be alerted when the ventilation stops. If you do not want it in Apple Home, exclude the entity in the options of HomeKit Bridge.

#### Ventilation stopped

Ventilation should run all the time. If the speed has been set to 0 for more than 30 minutes, Home Assistant shows a repair issue. The command can come from Home Assistant or from another system that uses Modbus.

1. Go to **Settings** > **System** > **Repairs** and select the issue.
2. Choose the speed, 1–5, and select **Submit**. This starts the fans. It also ends away mode.

The issue closes by itself when the fans are started in another way, such as by turning **Ventilation** on or choosing a speed for it. If you keep the ventilation stopped on purpose, for example because of a public hazard warning, you can ignore the issue; it is shown again the next time the fans are left stopped. A power cut ends the stop, so check after one that the fans are still off.

The same applies to an emergency stop you turned on with the [Emergency stop button](#emergency-stop): after 30 minutes Home Assistant shows a repair issue that says so, also when Home Assistant has restarted in between. Submitting a speed releases the emergency stop and starts the fans. Turning **Ventilation** on or choosing a speed for it does not end an emergency stop.

[Ventilation stopped unexpectedly](#ventilation-stopped-unexpectedly) covers every other stop: an emergency stop that did not come from Home Assistant, an alarm or a fault.

#### Ventilation stopped unexpectedly

If the fans have stopped although the speed is not set to 0, Home Assistant shows a repair issue that names the cause it found. For the fire risk alarm and the emergency stop, the issue comes within about 20 seconds. For the other causes, a fan must have stopped or run below its normal speed for more than 10 minutes:

| Cause             | What the integration found                                                                                                                                                                                                                                                                          |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Fire risk alarm   | The unit detected too high a temperature in the supply or extract air and stopped the fans                                                                                                                                                                                                          |
| Freeze protection | The unit's freeze protection has stopped the fans. On a water coil model it protects the coil from freezing; on other models the installer may have set it up for a device connected to the unit, such as a cooling coil, and a faulty outdoor or supply air temperature sensor can also trigger it |
| Emergency stop    | The unit's emergency stop is on, and no alarm explains it: its emergency stop circuit has stopped the fans, or a command from another system. A fire damper, a condensate pump alarm or building automation can be wired to the circuit                                                             |
| Fan fault         | The unit reports that a fan has stopped (E3 or E4)                                                                                                                                                                                                                                                  |
| Fan problem       | A fan has run below its normal speed (under 100 rpm) for more than 10 minutes, and the unit reports no fault; firmware 3.8.0 or newer. A fan also stops while its own overheat protection is on, and starts again once it has cooled                                                                |

**Emergency stop:** the unit does not show whether its emergency stop circuit or a command turned the stop on, so find out the cause first. To end the stop, select the issue, choose a speed and select **Submit**. This releases the stop, starts the fans and ends away mode. If a device or system wired to the emergency stop circuit still holds the stop, the unit turns it on again and Home Assistant shows that; the fans then start at the speed you chose once nothing holds the stop. A power cut also ends a stop made by a command. If you keep the ventilation stopped on purpose, you can ignore the issue.

**Other causes:** Home Assistant cannot restart the fans, so the issue has no **Fix** button. It tells you what to check for its cause, such as the unit's control panel or the water coil's hot water on a water coil model, then to switch the unit off and on again, and to contact your installer if the stop comes back. The issue closes by itself once both fans turn again.

The freeze protection can stop the fans again soon after it has started them: on a water coil model, for example, it starts them once the coil has warmed up, but without hot water it soon stops them again. On every model, stops less than 10 minutes apart therefore count as one, and the issue closes once the fans have run for 10 minutes without the protection stopping them.

An alarm may need a separate reset. Until it is reset, the fans stay stopped although its cause has passed, and the issue still names the alarm that stopped them. Your installer knows how the unit is set.

A fan the unit sets to 0 % on purpose is not a fault: the 10 minutes count only while the unit drives the fan, so neither direct control nor the fireplace function raises the issue.

**What tells you about each stop:**

| How the fans stopped                                                         | What shows it                                                                                               |
| ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Speed 0                                                                      | **Ventilation running**, and the [Ventilation stopped](#ventilation-stopped) repair after 30 minutes        |
| Emergency stop circuit, an emergency stop over Modbus or the fire risk alarm | **Emergency stop**, **E1**, for the alarm also **Fire risk alarm**, and this repair within about 20 seconds |
| The **Emergency stop** button                                                | **Emergency stop**, **E1**, and the [Ventilation stopped](#ventilation-stopped) repair after 30 minutes     |
| Freeze protection                                                            | **Freezing risk alarm**, **E5**, and this repair after 10 minutes                                           |
| Fan fault the unit detects                                                   | **Fan fault**, **E3**, **E4**, and this repair after 10 minutes                                             |
| A fan runs below its normal speed, the unit reports nothing                  | **Ventilation running**, and this repair after 10 minutes; firmware 3.8.0 or newer                          |
| The unit cannot be reached, for example after a power cut                    | Entities become unavailable, and the unit unreachable repair after 10 minutes                               |

**Known limitation:** a unit with firmware older than 3.8.0 does not report how fast its fans turn. On such a unit, Home Assistant cannot see a fan that runs below its normal speed while the unit reports no fault.

### Carbon dioxide

Carbon dioxide builds up when many people are at home or a room is closed for long, and the air feels stuffy. Newer units can have a built-in carbon dioxide sensor or multisensor, and increase the ventilation by themselves until it falls again. These entities need firmware 4.0.0 or newer.

| Entity                         | Type                           | Enabled         | Description                                                                                                 |
| ------------------------------ | ------------------------------ | --------------- | ----------------------------------------------------------------------------------------------------------- |
| **Carbon dioxide**             | sensor, ppm                    | with the sensor | The carbon dioxide reading the unit's CO2 boost follows                                                     |
| **Carbon dioxide boost**       | switch (setting)               | with the sensor | When on, the unit raises both fans while the reading is above the limit                                     |
| **Carbon dioxide boost limit** | number, 200–3000 ppm (setting) | with the sensor | The reading above which the CO2 boost raises the fans; the unit's control panel sets it in steps of 100 ppm |

**Enabled with the sensor:** a unit without the sensor reads 0. When the integration finds 0 at setup, it creates the three entities disabled, so a unit without the sensor does not show them. Within about a minute after the unit reports a reading, for example from a sensor fitted later, the integration enables them; an entity you disabled yourself stays disabled, and none is enabled while enabling newly added entities is turned off in the system options of the Airfi entry. They stay enabled if the reading returns to 0, and **Carbon dioxide** then shows unknown.

**Choosing the limit:** the factory setting is 900 ppm. A lower limit keeps the air fresher, but the fans run faster more often; a higher limit is quieter. Outdoor air has about 420 ppm, so with a limit near that the fans would stay raised all the time.

**Carbon dioxide boost:** the further the reading stays above the limit, the more the unit raises the fans, a little at a time; it lowers them again once the reading falls. With the switch off, the sensor still shows the reading. When another boost also runs, such as the humidity boost, the fans follow the one that raises them most. Both settings are stored in the unit and kept after a power cut.

The sensor works in HomeKit Bridge as a carbon dioxide sensor; the two settings stay off auto-generated dashboards and out of HomeKit Bridge.

### Defrost and heat recovery bypass

What the unit does with the air on its own. Both sensors are diagnostic: they show on the device page and work in automations and history, but stay off auto-generated dashboards and out of HomeKit Bridge.

| Entity                   | Enabled | Description                                                                                                 |
| ------------------------ | ------- | ----------------------------------------------------------------------------------------------------------- |
| **Heat recovery bypass** | yes     | On while the unit leads all or part of the outdoor air past the heat recovery cell; firmware 4.0.0 or newer |
| **Defrost**              | yes     | On while the unit defrosts its heat recovery cell; firmware 3.4.0 or newer                                  |

**Heat recovery bypass:** in summer, the unit can lead the outdoor air past the heat recovery cell, so that the warm extract air does not heat it. It can also bypass the cell only partly, for example in spring when the outdoor air warms up during the day. The sensor is on in both cases. The unit decides this itself from its [bypass settings](#temperature-and-bypass-settings) and the supply air minimum temperature setting. The sensor shows the position the unit has set for the bypass damper, not a measured one: a damper that does not move shows as error **E2**.

**Defrost:** in freezing weather, moisture from the extract air freezes in the heat recovery cell. The unit's frost protection thaws the cell only when it needs to, with heat from the extract air. It can lead the outdoor air past the cell meanwhile, which makes the supply air cooler than usual; on firmware 4.0.0 or newer, **Heat recovery bypass** then turns on too. A defrost started from the Airfi app shows here as well. During a defrost, the unit can raise a fan that runs slowly to a minimum speed.

**Known limitation:** the unit's software has a part of the automatic defrost that the unit does not report: **Defrost** is then off while **Heat recovery bypass** is on (firmware 4.0.0 or newer; on older firmware, nothing shows this part). This has not been seen on a unit yet, and a bypass that stays on for about a minute after **Defrost** turns off is not it. The unit bypasses the cell for cooling only when the outdoor air is no colder than the [bypass outdoor air threshold](#temperature-and-bypass-settings) (9 °C from the factory), so a bypass in freezing weather is most likely a defrost.

### Cooker hood damper

A cooker hood connected to the unit extracts more air while its damper is open, usually when someone cooks. The sensor shows whether the unit reports the damper as open or closed.

| Entity                 | Device Class | Enabled             | Description                                           |
| ---------------------- | ------------ | ------------------- | ----------------------------------------------------- |
| **Cooker hood damper** | opening      | once the hood opens | Open while the unit reports the hood's damper as open |

**Which hoods it works with:** an Airfi control hood (Pia, Suvi, Ida or Eva), or another hood whose damper contact is wired to pins 1, 2 and 3 of the unit's junction box. For any hood wired to these pins, the unit's setting **D3** must be 1, hood compensation, as it is from the factory. With 0, the same contact stops the unit instead and the sensor does not follow the hood.

**Enabled once the hood opens:** the unit does not report whether it has a hood, and a closed damper looks the same as no hood. The integration therefore creates the sensor disabled. Open the damper once and keep it open for at least 10 seconds: the integration then enables the sensor, and it shows the damper's state within about a minute. This first opening may be missing from the history. The sensor stays enabled after the damper closes. An entity you disabled yourself stays disabled, and none is enabled while enabling newly added entities is turned off in the system options of the Airfi entry. You can also enable it by hand on the device page.

The unit can raise the ventilation speed while the damper is open; **Ventilation speed** then shows the higher speed.

The sensor is diagnostic: it shows on the device page and works in automations and history, but stays off auto-generated dashboards and out of HomeKit Bridge.

### Faults and alarms

The unit's own fault and alarm flags. They are diagnostic: they show on the device page and work in automations, but stay off auto-generated dashboards and out of HomeKit Bridge.

| Entity                   | Device Class | Enabled           | Description                                                                                           |
| ------------------------ | ------------ | ----------------- | ----------------------------------------------------------------------------------------------------- |
| **Fan fault**            | problem      | yes               | The unit reports that a fan has stopped; on while error E3 or E4 is                                   |
| **Emergency stop**       | —            | yes               | The unit has stopped its fans: by a Modbus command, its emergency stop circuit or the fire risk alarm |
| **Fire risk alarm**      | safety       | yes               | The unit has detected too high a temperature in the supply or extract air                             |
| **Freezing risk alarm**  | cold         | water coil models | The unit's freeze protection has stopped the fans                                                     |
| **E0** … **E8**, **E10** | problem      | yes               | One sensor per error code, as the unit's control panel shows it; E5 enabled on water coil models only |

On a model without a water coil, **Freezing risk alarm** and **E5** are disabled by default: the freeze protection stops the fans there only when the installer has set it up for a device connected to the unit, or when an outdoor or supply air temperature sensor is faulty. Enable them on the device page if your installer has set the protection up. The repair issue about a stop comes either way.

**Emergency stop** and **E1** also come on when someone stops the fans on purpose. That is not a malfunction; the fans start again when the stop is released.

**Error codes:** each sensor is named after its code and what it concerns, such as **E2 bypass damper** or **E6 sensor error**; its state shows whether the error is on.

| Code | Meaning                                     | What to check                                                                                                                         |
| ---- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| E0   | General alarm                               | On during a fire risk alarm, or when the unit's factory identity is missing; contact your installer for the latter                    |
| E1   | Fans stopped externally                     | A Modbus command, the emergency stop circuit or the fire risk alarm has stopped the fans                                              |
| E2   | Bypass damper fault                         | The heat recovery bypass damper or its actuator                                                                                       |
| E3   | Supply fan not turning                      | The supply fan, its wiring and its control                                                                                            |
| E4   | Extract fan not turning                     | The extract fan, its wiring and its control                                                                                           |
| E5   | Freeze protection                           | On a water coil model, the coil's temperature and water circulation; on other models, ask your installer how the protection is set up |
| E6   | Sensor fault                                | The unit's sensors and their wiring                                                                                                   |
| E7   | Frost protection pressure transmitter fault | The pressure transmitter that detects frost in the heat recovery cell                                                                 |
| E8   | Implausible supply and extract temperatures | Whether the unit is set up as the correct hand, L or R                                                                                |
| E10  | Memory test failed at startup               | Restart the unit; if it comes back, contact your installer                                                                            |

E3 and E4 come on when the fan has turned slower than 50 rpm for 2 minutes (5 minutes on C5 models) while the unit drives it at 15 % or more, and go off as soon as it turns again. The **Fan fault** sensor is on while either is.

E9, the constant pressure control alarm, has no sensor: it can only come on when the unit's constant pressure control is in use, which the integration does not support yet.

**HomeKit:** Apple Home has no sensor type for these alarms; a sensor you include in HomeKit Bridge yourself shows as an occupancy sensor. The fire risk alarm is not offered as a smoke detector because the unit raises it from an air temperature, not from smoke.

### Filter change reminder

The unit can remind you to change its filters 1 to 6 times a year. Airfi tells you to change them at least every six months, so **2 times a year** suits most homes; choose more if the filters get dirty faster, for example near a busy road. From the factory, the reminder is off.

| Entity                     | Type          | Category   | Enabled                     | Description                                                                        |
| -------------------------- | ------------- | ---------- | --------------------------- | ---------------------------------------------------------------------------------- |
| **Filter change interval** | select        | config     | yes                         | How many times a year the unit reminds you: off, or 1 to 6 times                   |
| **Filter change due**      | binary sensor | diagnostic | when the reminder is in use | **Yes** when the unit reminds that it is time to change the filters                |
| **Reset filter reminder**  | button        | config     | when the reminder is in use | Clears the reminder and starts the unit's count to the next one from the beginning |

**Turning the reminder on:** choose an interval. If the reminder was off when you added the unit, **Filter change due** and **Reset filter reminder** are disabled at first. They are enabled by themselves within about a minute after the unit gets an interval, also when you set it on the unit's control panel. If you have disabled one of them yourself, it stays disabled. Neither is enabled by itself while enabling newly added entities is turned off in the system options of the Airfi entry; enable them in their entity settings then. Turning the reminder off later does not disable them.

**After changing the filters,** press **Reset filter reminder**. You can press it at any time, so also when you change the filters before the reminder comes. Resetting the reminder on the unit's control panel does the same.

**When the reminder comes:** the unit counts the time it has been powered on since the last reset. With an interval of 2 times a year, the reminder comes after about 6 months; time without power does not count. The unit checks the count every 8 hours, so a changed interval can take that long to have an effect. It does not report how much time is left.

**Filter guard:** this reminder is based on time only. The filter guard, an accessory that measures how dirty the filters are, works independently of it, and both can be in use at the same time. Resetting the reminder does not clear a filter guard alarm, and the integration does not show the filter guard's alarms yet.

> [!IMPORTANT]
> The interval's options are numbers written as text, `"0"` for off. In YAML, quote them, such as `option: "2"`.

To be notified when the filters are due:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.airfi_model_60_l_filter_change_due
    to: "on"
actions:
  - action: persistent_notification.create
    data:
      notification_id: airfi_filters
      title: Change the filters of the ventilation unit
      message: "Press Reset filter reminder when you have changed them."
```

Until you reset the reminder, the notification comes again after each restart and each time the unit has been unavailable.

**HomeKit:** HomeKit Bridge leaves these entities out, as they are configuration and diagnostic entities. If you include them in it yourself, Apple Home shows **Filter change due** as an occupancy sensor, **Reset filter reminder** as a switch, and **Filter change interval** as a switch for each option.

### Firmware updates

| Entity       | Type   | Category   | Enabled | Description                                                        |
| ------------ | ------ | ---------- | ------- | ------------------------------------------------------------------ |
| **Firmware** | update | diagnostic | yes     | The unit's firmware version, and the newest one Airfi has released |

The entity is on when Airfi has released a newer firmware than the one in the unit. Home Assistant cannot install it: the update is installed with a USB flash drive. Select the entity to see what the new firmware changes, as Airfi describes it (usually in English), and the installation steps, or follow the instructions on [Airfi's support page](https://airfi.fi/en/support/). The entity goes off once the unit reports its new version.

**Where an available update shows:** on the device page, and on the updates page (**Settings** > **System** > **Updates**) under the updates that cannot be installed from Home Assistant. The front page of the settings and the number in the sidebar count only updates Home Assistant can install, so use a notification such as the one below if you do not want to miss one.

**After you install an update:** once the unit responds again, the integration adds the entities the new firmware brings by itself. There is nothing to restart.

**What is sent where:** Home Assistant requests the list of released firmware versions, with Airfi's description of each, from Airfi's server `cloud.airfi.fi` (HTTPS, port 16000) when the integration starts and once a day after that. The request contains nothing about you or your unit: Home Assistant picks the newest version made for your model from the response. As with any web request, the server sees your IP address and that the request comes from Home Assistant. Airfi has not documented this service, so it may change or stop working without notice.

**Turning the check off:** [disable the entity](#enabling-and-disabling-entities). Home Assistant then sends nothing to Airfi's server.

**Without an internet connection** the entity shows **Unknown**, or the version of the last successful check, and everything else works as before. Home Assistant tries again every hour.

To be notified of a new version:

```yaml
triggers:
  - trigger: state
    entity_id: update.airfi_model_60_l_firmware
    to: "on"
actions:
  - action: persistent_notification.create
    data:
      notification_id: airfi_firmware
      title: New firmware for the ventilation unit
      message: "Version {{ state_attr('update.airfi_model_60_l_firmware', 'latest_version') }} is available."
```

The notification also comes when the new version is found right after a restart. Until you install or skip the update, it comes again after each restart and each time the unit has been unavailable.

### Diagnostic Entities (Disabled by Default)

These entities are disabled by default and can be enabled in entity settings if needed:

| Entity                      | Type   | Category   | Description                          |
| --------------------------- | ------ | ---------- | ------------------------------------ |
| **Firmware version**        | sensor | diagnostic | Current firmware version of the unit |
| **Modbus register version** | sensor | diagnostic | Modbus register map version          |

The version sensors are useful for tracking firmware updates. There is no separate connection entity: when the unit cannot be reached, all of its entities show **Unavailable**.

### Enabling and disabling entities

Some entities are disabled by default, such as **Fireplace function** and **Sauna function**. To enable an entity, or to disable one you do not need:

1. Go to **Settings** > **Devices & services** > **Entities**
2. Find and select the entity; if a disabled entity is not listed, change the filter to show disabled entities
3. Select the settings icon (⚙)
4. Turn **Enable entity** on or off

Disabled entities are hidden and are no longer updated in Home Assistant.

> [!NOTE]
> If an entity is not in the list at all, your unit's firmware may not support it. Compare the unit's firmware, shown on the device page, with the firmware mentioned for the entity on this page.

## Control panel card

The integration includes a dashboard card laid out like the unit's own control panel. Because the card is installed with the integration, there is nothing else to install and no dashboard resource to add. The card is available when you add a card to a dashboard, and appears on a dashboard only after you add it there.

> [!TIP]
> After an update, reload the browser page to get the new card.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/panel-card-dark.png">
  <img src="images/panel-card-light.png" alt="The Airfi control panel card at speed 3 with 25 minutes of a 30-minute boost left: speed keys and speeds 1 to 5 on the left, the unit's name and status in the middle with the fireplace and sauna keys above and below, away and boost keys and boost times on the right" width="480">
</picture>

With **Style** set to **Minimal**, the same card without the key shapes:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/panel-card-minimal-dark.png">
  <img src="images/panel-card-minimal-light.png" alt="The same card in the minimal style: the keys show only their icons, the boost key has a colored circle behind its icon, and the current speed and boost time have a colored background" width="480">
</picture>

The three dots in the top right corner open the card's [notices](#notices) over the keys:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/panel-card-notice-dark.png">
  <img src="images/panel-card-notice-light.png" alt="The card's notices view: the title Notices with a close key in the corner, a yellow row that reads Filter change due and a blue row that reads Update available, each with an arrow on its right" width="480">
</picture>

### Adding the card

1. Open a dashboard and select **Edit dashboard**.
2. Select **Add card** and search for **Airfi**.
3. Under **Airfi device**, choose the unit. With several units, add one card for each.

When the **Fireplace function** and **Sauna function** switches are enabled, a new card shows them in the middle column.

### What the keys do

| Key                         | What it does                                                                                                                                             |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Speed up**, **Slow down** | Change the speed by one step. In away mode, either key returns the unit to at-home mode; after a stop by speed 0, either key starts the fans at speed 3. |
| Speed 1–5                   | Sets that speed. The lit speed is the current one; none is lit in away mode or while the fans are stopped.                                               |
| **Away**                    | Turns away mode on and off. Away mode runs the ventilation at the lowest speed; the card never stops it. Dimmed while the fans are stopped.              |
| Boost 30–120 min            | Starts a boost of that time. Selecting the lit time stops the boost.                                                                                     |
| **Boost**                   | Moves to the next longer time: 30, 60, 90, 120 minutes, then off. The lit time is the remaining time, rounded up to the next step.                       |
| Middle slots                | A switch is turned on or off; a sensor shows its value, and selecting it opens its details.                                                              |

The boost keys are dimmed on a unit whose firmware has no boost (older than 3.4.0), or while the **Boost timer** entity is disabled. The card needs the **Ventilation** entity, and says so if you have disabled it. By default, the middle column shows the unit's name and status: the speed or away mode, the fireplace and sauna functions when on, and the remaining boost time. When the fans are stopped, the status is **Stopped**, neither a speed nor **Away** is lit, and **Away** and the boost keys are dimmed. While **Emergency stop** is on, the speed keys are dimmed too: the unit keeps the fans stopped whatever the speed, until the stop is released, as described in [Ventilation stopped unexpectedly](#ventilation-stopped-unexpectedly). The card reads speed 0 and the emergency stop from the **Operating mode** of **Ventilation**, and other stops from **Emergency stop** and **Ventilation running**. While only one fan has a fault, the lit speed or **Away** still shows how the unit runs, and the status names the fault, such as **Fault E3** ([Notices](#notices)).

### Notices

The three dots in the card's top right corner open the notices. When something needs attention, a dot on the three dots shows it, in the color of the most serious notice:

| Color  | What it reports                                                                                                                      |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| Red    | A fault, alarm or error code of the unit, by the name of its sensor, such as **Fan fault**; **Ventilation stopped**, also on purpose |
| Yellow | **Filter change due**                                                                                                                |
| Blue   | **Update available**: Airfi has released a newer firmware                                                                            |

The view lists every notice, the most serious first, or reads **Nothing needs attention**; while the unit cannot be reached, it reads **Unavailable**. Selecting a notice opens the details of that sensor or, for **Update available**, the steps for installing the firmware. The cross in the corner, or the Escape key, closes the view. When one cause turns on several sensors, the list shows only the cause: during a fire risk alarm the unit also reports an emergency stop and the errors E0 and E1, and the list reads **Fire risk alarm**. If the alarm is over but the unit keeps the fans stopped until it is reset, the list reads **Stopped by the fire risk alarm**, or **Stopped by the freeze protection**, as the repair issue does. **A fan has a problem** means that a fan has stopped or runs below its normal speed, and the unit reports no fault. **Ventilation stopped** appears only when no alarm or fault explains the stop.

While the fans keep running despite a fault, such as one fan that has stopped or a sensor error, the status in the middle names the fault by its error code in red, such as **Fault E3**. A stop shows **Stopped**, also when only one fan stands and the unit gives no error code for it; the notices then show the cause. With **Show the status** turned off, a fault shows only as the dot.

A notice disappears when its cause is over: for the filters, when you press **Reset filter reminder**, and for a firmware version you do not want to install, when you skip it. A disabled sensor gives no notice, but an alarm that has stopped the ventilation is still named as the cause.

### Card settings

All settings are in the card's visual editor.

| Setting                                      | Option                    | Description                                                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------------------------------------- | ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Airfi device**                             | `device`                  | The unit the card controls. Required.                                                                                                                                                                                                                                                                                                                                                                                              |
| **Name in the middle**                       | `name`                    | A name to show instead of the unit's own.                                                                                                                                                                                                                                                                                                                                                                                          |
| **Style**                                    | `style`                   | **Control panel** (`panel`, the default) draws the keys as the unit's own panel does. **Minimal** (`minimal`) leaves their shapes out: an active key gets a colored circle behind its icon, and the current speed and boost time a colored background.                                                                                                                                                                             |
| **Upper middle slot**, **Lower middle slot** | `top`, `bottom`           | An enabled switch or sensor of the unit for each slot. An empty slot stays empty; with both slots empty and nothing to show in the middle, the middle column is left out and the card needs only half the width.                                                                                                                                                                                                                   |
| **Upper slot name**, **Lower slot name**     | `top_name`, `bottom_name` | The slot key's name: shown under the key when **Button names** is on, and read out by screen readers. By default, the entity's name without the unit's name.                                                                                                                                                                                                                                                                       |
| **Button names**                             | `labels`                  | Show a name under every key. Off by default.                                                                                                                                                                                                                                                                                                                                                                                       |
| **Show the name**                            | `show_name`               | Show the name in the middle. On by default.                                                                                                                                                                                                                                                                                                                                                                                        |
| **Show the status**                          | `show_status`             | Show the status in the middle. On by default.                                                                                                                                                                                                                                                                                                                                                                                      |
| **States in the middle**                     | `readouts`                | The unit's sensors and settings to show in the middle, in the order you drag them to. Each shows the entity's icon and its state, or – while the state is unknown; select one to open its details. The end of a boost shows as the time left, such as 1 h 25 min. The arrow in the icon points down for the supply fan's sensors and up for the extract fan's. An icon you choose in an entity's settings is always shown instead. |

In YAML:

```yaml
type: custom:airfi-home-panel-card
device: 0123456789abcdef0123456789abcdef
style: minimal
top: switch.airfi_model_60_l_fireplace_function
bottom: switch.airfi_model_60_l_sauna_function
show_status: true
readouts:
  - entity: sensor.airfi_model_60_l_supply_air
  - entity: sensor.airfi_model_60_l_outdoor_air
labels: false
```

When you choose another unit in the editor, the slots and readings switch to the matching entities of that unit; an entity the new unit does not have is removed.

The card's own keys are linked to the device, not to entity IDs, so they keep working when you rename an entity ID. The middle slots and readings refer to entity IDs, so after renaming one, select the entity again in the card settings.

## Multiple Devices

You can add multiple Airfi ventilation units, each one separately.

Once one unit is set up, further units are listed under **Settings** > **Devices & services** > **Discovered** within seconds. You can also add one yourself:

1. Go to **Settings** > **Devices & services**.
2. Select **Add integration**.
3. Search for **Airfi**.
4. The search finds any new units on the network.

Each unit is identified by its serial number, so the same unit cannot be added twice. Because the device and its entities are also tied to the serial number, a unit that is deleted and added again within 30 days gets back its area, names, entity IDs, and hidden or disabled entities.

## Diagnostic Data

To download diagnostic data for troubleshooting:

1. Go to **Settings** > **Devices & services**
2. Find **Airfi** and select the device
3. Select **Download diagnostics**

Diagnostic data includes data update statistics, Modbus connection status, device information, the result of the last firmware check, every entity (including those disabled by default), and the raw value of every input and holding register the unit reports. **Sensitive data (host IP, serial number) is automatically redacted.**

## Network Requirements

The integration connects to the ventilation unit over your local network:

- **Protocol:** Modbus TCP
- **Port:** 502 (standard Modbus port)
- **Discovery:** UDP multicast on 239.255.100.200:3000, where each unit sends its announcements; the first unit can also be detected through Home Assistant's DHCP discovery, by the MAC address prefix `BC:97:40:7`

Ensure:

- Home Assistant and the ventilation unit are on the same network (or routable)
- Port 502 is not blocked by firewalls
- UDP multicast is allowed if using automatic discovery; between different VLANs or subnets, it needs multicast routing. Manual setup works without multicast
- Optional: HTTPS to `cloud.airfi.fi`, port 16000, for the [firmware update check](#firmware-updates)
- For DHCP discovery, Home Assistant needs direct access to the network: Home Assistant OS, or a container with host networking

> [!WARNING]
> Modbus TCP has no password: any device that reaches port 502 on the unit can change its settings. Keep the unit on a trusted network, and do not open port 502 to the internet.

## Supported Devices

The integration supports all Airfi ventilation unit models with firmware 2.3.0 or newer, except firmware 3.2.0. The device page shows the unit's firmware. Supported models (L = left, R = right variant):

| Model Family         | Variants                               |
| -------------------- | -------------------------------------- |
| **60**               | 60 L, 60 R                             |
| **100**              | 100 L, 100 R                           |
| **130**              | 130 L, 130 R                           |
| **150**              | 150 L, 150 R                           |
| **250 Electric**     | 250 L Electric, 250 R Electric         |
| **250 Water**        | 250 L Water, 250 R Water               |
| **350 Electric**     | 350 L Electric, 350 R Electric         |
| **350 Water**        | 350 L Water, 350 R Water               |
| **C5 Electric**      | C5 L Electric, C5 R Electric           |
| **C5 Water**         | C5 L Water, C5 R Water                 |
| **53 mini**          | 53 mini L, 53 mini R                   |
| **53 miniENT**       | 53 miniENT L, 53 miniENT R             |
| **60 ENT**           | 60 ENT L, 60 ENT R                     |
| **130 ENT**          | 130 ENT L, 130 ENT R                   |
| **150 ENT**          | 150 ENT L, 150 ENT R                   |
| **250 ENT Electric** | 250 ENT L Electric, 250 ENT R Electric |
| **250 ENT Water**    | 250 ENT L Water, 250 ENT R Water       |
| **350 ENT Electric** | 350 ENT L Electric, 350 ENT R Electric |
| **350 ENT Water**    | 350 ENT L Water, 350 ENT R Water       |
| **ReFit 10**         | ReFit 10 L, ReFit 10 R                 |
| **60 Arctic**        | 60 Arctic L, 60 Arctic R               |
| **100 Arctic**       | 100 Arctic L, 100 Arctic R             |
| **130 Arctic**       | 130 Arctic L, 130 Arctic R             |

> [!IMPORTANT]
> Firmware older than 2.3.0 and firmware 3.2.0, which has known issues, are not supported. Setup rejects a unit whose firmware is too old or is 3.2.0, and such a unit that is already set up stops working and shows a repair issue that tells you what to update; after updating the unit's firmware, reload the integration.

## Data Update Mechanism

The integration reads the ventilation unit's values over Modbus TCP every 10 seconds. The interval is fixed and cannot be changed. Each update reads:

- **Input registers** — Sensor values (temperatures, humidity, ventilation speed and fan readings, device status)
- **Holding registers** — Configuration state (fan speed, operating mode)

All entity states are updated together in a single update. Each update opens a Modbus TCP connection, reads all registers and closes the connection. An update and a change made in Home Assistant are never sent to the unit at the same time; one waits for the other to finish.

**Other systems that use Modbus:** the unit serves one Modbus TCP connection at a time, the newest one. A building automation system, or another program that reads the unit over Modbus TCP, can connect between the updates. If the two connect at the same moment, either one can be interrupted:

- **An interrupted update** makes the entities unavailable, usually for a few seconds. The next update follows after 3 seconds instead of 10, which also moves the later updates to another moment, so that the other system does not interrupt every update. If you have turned off the automatic updates, the entities stay unavailable until your automation updates them again.
- **An interrupted change** is sent once more after a second. If that fails too, Home Assistant shows an error and you have to make the change again.

If the unit leaves an interrupted request without a response, both take about 8 seconds longer. A system that keeps its connection open has to reconnect after the next update from Home Assistant. Firmware 4.3.3 closes the older connection; firmware 4.1.0 or older leaves it open but no longer responds to it.

> [!WARNING]
> On firmware 4.1.0 or older, two systems that use Modbus TCP can make the unit stop responding on the network until it is restarted. The risk is greatest when the other system keeps its connection open. [Update the unit's firmware](#firmware-updates) to 4.3.3 or newer, or let only Home Assistant use Modbus TCP.

**Updating on your own schedule:** turn off the automatic updates and update the values from an automation instead.

1. Go to **Settings** > **Devices & services** > **Airfi**.
2. Select the three-dot menu (⋮) of the unit's entry > **System options**, and turn off **Enable polling for changes**.
3. Create an automation that runs the `homeassistant.update_entity` action, with a time pattern trigger or whatever trigger suits you. Target any one of the unit's entities except **Firmware**, which would also request the newest version from Airfi's server every time; one update refreshes all entities of that unit.

```yaml
triggers:
  - trigger: time_pattern
    minutes: "/1"
actions:
  - action: homeassistant.update_entity
    target:
      entity_id: sensor.airfi_model_60_l_supply_air
```

Home Assistant's [custom polling interval guide](https://www.home-assistant.io/common-tasks/general/#defining-a-custom-polling-interval) describes the same steps.

The newest firmware version is read separately, once a day: see [Firmware updates](#firmware-updates). With the automatic updates turned off, it is read only when the integration starts.

**Recovery behavior:** When an announcement from the unit arrives from another IP address than the saved one, the integration saves that address immediately. If the unit cannot be reached for more than 10 minutes, Home Assistant shows a repair issue.

## Known Limitations

- **One unit at a time** — Multiple units are supported, but each unit is added separately.
- **Not every unit setting** — The integration controls the speed, away mode, the three supply air temperature settings, the heat recovery bypass settings, the fireplace, sauna and boosted cooling functions, the boost, and the CO2 boost and its limit. Other settings are made on the unit's own panel or interface.
- **Boost at high fan settings** — A boost multiplies the fan speeds of the current speed step by the boost increase. If either fan would go above 100 %, the unit does not boost at all and the fans keep their speed. Whether that happens depends on the fan settings of the unit's speed steps: with a boost increase of 50 %, any step whose fan setting is above about 66 % is affected. If a boost seems to do nothing, lower the **Boost increase** or use a lower speed.
- **The speed after a power cut** — The unit does not keep a speed chosen in Home Assistant over a power cut: it starts at the speed its wiring was set to when the unit was installed, usually speed 3. On firmware 3.4.0 or newer, a speed set on the unit's control panel or in the Airfi app is kept, unless the speed has been changed in Home Assistant since.
- **No stop on older units** — With firmware older than 3.8.0, **Stop ventilation** is created only on models 250 and 350, except their ENT models. The [emergency stop](#emergency-stop) works on every unit.
- **A stopped fan on older units** — Before firmware 3.8.0 the unit does not report how fast its fans turn. **Ventilation running** then turns off only for a stop, an alarm or a fan fault the unit itself reports.
- **Defrost may not show all of it** — During part of an automatic defrost, only **Heat recovery bypass** may show it, and only on firmware 4.0.0 or newer. See [Defrost and heat recovery bypass](#defrost-and-heat-recovery-bypass).
- **A CO2 transmitter on AUX3 or AUX4** — A carbon dioxide transmitter wired to the unit's AUX3 or AUX4 input does not show in **Carbon dioxide**, and its boost does not follow **Carbon dioxide boost** or its limit; the unit controls it with its own settings.
- **Firmware updates are shown, not installed** — The **Firmware** entity shows when a new version is available; installing it happens outside Home Assistant.
- **Local network only** — Modbus TCP requires direct network access; remote access needs a VPN or similar solution.
- **Static IP and discovery** — Home Assistant detects the first unit when it requests an IP address from your router, so a unit with a static IP address may not be listed under **Discovered**. Add it from **Add integration**; the search finds it without the IP address.
- **No authentication** — Modbus TCP has no built-in security. Ensure the ventilation unit is on a trusted network.

## Related Documentation

- [Getting Started](./GETTING_STARTED.md) — Installation, setup, and removal
- [GitHub Issues](https://github.com/janmilinds/ha-airfi/issues) — Report problems
