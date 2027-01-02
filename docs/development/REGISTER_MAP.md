# Airfi Modbus register map

The Modbus registers of an Airfi unit, from register map 2.0, the oldest the integration supports. **Since** is the map
version that introduced a register.

Supply air goes into the rooms, extract air comes out of them, exhaust air leaves the building. `3x00004` is input
register 4 (read only), `4x00012` holding register 12 (read and write). [Sources](#sources) explains the marks
"Software X" and "Seen on a unit, software X".

## Communication

| Setting            | Value                                  |
| ------------------ | -------------------------------------- |
| Modbus TCP         | port 502, unit ID 1 (factory defaults) |
| Modbus RTU         | 38400 baud, 8N1, ID 1                  |
| Registers per read | at most 30[^read-limit]                |
| Register size      | 16-bit integer                         |
| Addressing         | register _n_ at protocol address _n_   |

A read that reaches past the map's last register fails as a whole with Modbus exception 2, so the integration reads a
map version it does not know with the register counts of the nearest lower one.

The unit serves one Modbus TCP client at a time, the one that connected last.[^one-client]

### Announcement

The unit announces itself on the local network with a 15-byte UDP packet to port 3000 of the multicast group
239.255.100.200. Its numbers are little-endian.[^announcement]

| Bytes | Content                                                                                     |
| ----- | ------------------------------------------------------------------------------------------- |
| 0–3   | the unit's own IP address                                                                   |
| 4–5   | the port of the unit's own UDP service, 4000                                                |
| 6–9   | serial number                                                                               |
| 10    | 1, meaning unknown                                                                          |
| 11–14 | model code: twice the model's index in `AIRFI_MODELS` (`const.py`), plus 1 for L or 2 for R |

## Map versions

Airfi adds registers for new features without changing those already published.[^academy]
The unit reports its software and map version as three digits, one per version part: map 245 is 2.4.5.

| Map | From software       | Input | Holding | Added                                                            |
| --- | ------------------- | ----- | ------- | ---------------------------------------------------------------- |
| 2.0 |                     | 1–40  | 1–34    | identity registers, AUX, alarms, constant pressure, filter guard |
| 2.1 | 2.3.0               | 1–40  | 1–51    | fan speed tuning, bypass, supply air minimum, enhanced cooling   |
| 2.2 | 2.9.2[^unpublished] | 1–40  |         |                                                                  |
| 2.3 | [^unpublished]      | 1–40  | 1–55    | away setpoint, cooling and preheating limits, AUX2               |
| 2.4 | 2.9.3               | 1–40  | 1–55    |                                                                  |
| 2.5 | 3.0.0[^reported]    | 1–40  | 1–58    | humidity transmitter mode, sauna mode, fireplace                 |
| 2.6 | 3.0.2[^reported]    | 1–41  | 1–58    | S1 read value                                                    |
| 2.7 | 3.2.0[^reported]    | 1–42  | 1–59    | room sensor, menu lock                                           |
| 2.8 | 3.4.0               | 1–44  | 1–63    | post-heating valve, defrost, CO2 and boost settings              |
| 2.9 | 3.7.0               | 1–47  | 1–65    | airflow, AUX1 status, boost blocking                             |
| 3.0 | 3.8.0               | 1–47  | 1–65    | fan rpm                                                          |
| 3.4 | 4.0.0               | 1–50  | 1–68    | status output valve, bypass state, CO2 reading, Modbus sensors   |
| 3.6 | 4.1.0               | 1–52  | 1–68    | measured pressures                                               |

### What each software version provides

The unit can have more registers than the map it reports lists. The integration goes by the reported map.
What has not been seen on a unit comes from the software itself.

| Software | Reports map | Input | Holding | Seen on a unit      |
| -------- | ----------- | ----- | ------- | ------------------- |
| 2.6.2    | 2.1         | 1–40  | 1–51    | map, input          |
| 2.7.0    | 2.1         | 1–40  | 1–52    |                     |
| 2.7.1    | 2.1         | 1–40  | 1–52    |                     |
| 2.8.0    | 2.1         | 1–40  | 1–52    |                     |
| 2.9.1    | 2.1         | 1–40  | 1–55    |                     |
| 2.9.2    | 2.2         | 1–40  | 1–55    |                     |
| 2.9.3    | 2.4         | 1–40  | 1–56    | map, input          |
| 3.0.0    | 2.4.5       | 1–40  |         | map, input          |
| 3.0.2    | 2.5         | 1–41  | 1–58    | map, input          |
| 3.1.1    | 2.6         | 1–41  | 1–59    |                     |
| 3.2.0    | 2.6         | 1–42  | 1–59    | map, input          |
| 3.4.0    | 2.8         | 1–44  | 1–63    | map, input, holding |
| 3.8.1    | 3.0         | 1–47  | 1–65    | map, input, holding |
| 4.0.0    | 3.4         | 1–50  | 1–68    | map, input, holding |
| 4.0.1    | 3.4         | 1–50  | 1–68    |                     |
| 4.1.0    | 3.6         | 1–52  | 1–68    |                     |
| 4.3.3    | 3.6         | 1–52  | 1–68    | map, input, holding |

The integration does not support software 3.2.0, which refuses `3x00010` with exception 2: a read of several registers
fails when that one is among them.

## Input registers (`3x`, read only)

| Register  | Name                                     | Range   | Unit / scale   | Values and notes                                                                                                                                                           | Since |
| --------- | ---------------------------------------- | ------- | -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| `3x00001` | Hardware version                         |         |                | see [map versions](#map-versions)                                                                                                                                          | 2.0   |
| `3x00002` | Software version                         |         |                | as `3x00001`                                                                                                                                                               | 2.0   |
| `3x00003` | Map version                              |         |                | as `3x00001`                                                                                                                                                               | 2.0   |
| `3x00004` | T1 outdoor air temperature               |         | °C ×10         | signed 16-bit                                                                                                                                                              | 2.0   |
| `3x00005` | T2 supply air temperature                |         | °C ×10         | [^no-sensor]                                                                                                                                                               | 2.0   |
| `3x00006` | T3 extract air temperature               |         | °C ×10         |                                                                                                                                                                            | 2.0   |
| `3x00007` | T4 exhaust air temperature               |         | °C ×10         |                                                                                                                                                                            | 2.0   |
| `3x00008` | T5 supply air temperature                |         | °C ×10         | into the home, after the post-heater                                                                                                                                       | 2.0   |
| `3x00009` | T6 freeze protection temperature         |         | °C ×10         | water models only[^no-sensor]                                                                                                                                              | 2.0   |
| `3x00010` | reserved                                 |         |                |                                                                                                                                                                            | 2.0   |
| `3x00011` | Extract fan control                      | 0–100   | %              | [^fan-percent]                                                                                                                                                             | 2.0   |
| `3x00012` | Supply fan control                       | 0–100   | %              | [^fan-percent]                                                                                                                                                             | 2.0   |
| `3x00013` | AUX3 mode                                | 0–3     |                | 0 not in use, 1 switch, 2 transmitter, 3 filter guard[^aux-mode]                                                                                                           | 2.0   |
| `3x00014` | AUX4 mode                                | 0–3     |                | as `3x00013`                                                                                                                                                               | 2.0   |
| `3x00015` | Fireplace / pressure equalization (AUX1) | 0–1     |                | 0 off, 1 on                                                                                                                                                                | 2.0   |
| `3x00016` | Home / away                              | 0–1     |                | 0 home, 1 away                                                                                                                                                             | 2.0   |
| `3x00017` | Emergency stop                           | 0–1     |                | 0 off, 1 on[^emergency-stop]                                                                                                                                               | 2.0   |
| `3x00018` | Freezing risk alarm                      | 0–1     |                | freeze protection has stopped both fans[^freezing-risk]                                                                                                                    | 2.0   |
| `3x00019` | Unit fault                               | 0–1     |                | 0 no fault, 1 fault[^unit-fault]                                                                                                                                           | 2.0   |
| `3x00020` | reserved                                 |         |                |                                                                                                                                                                            | 2.0   |
| `3x00021` | Supply fan speed                         |         | rpm            | [^rpm]                                                                                                                                                                     | 3.0   |
| `3x00022` | Extract fan speed                        |         | rpm            | [^rpm]                                                                                                                                                                     | 3.0   |
| `3x00023` | Measured humidity                        | 25–100  | %RH            | internal sensor[^humidity]                                                                                                                                                 | 2.0   |
| `3x00024` | Fan speed                                | 0–5     |                | [^fan-speed]                                                                                                                                                               | 2.0   |
| `3x00025` | Forced control                           | 0–3     |                | 0 none, 1 emergency stop, 2 away[^forced-control]                                                                                                                          | 2.0   |
| `3x00026` | Direct control on / off                  | 0–1     |                | [^wired-control]                                                                                                                                                           | 2.0   |
| `3x00027` | Direct control                           | 0–100   | %              | Model 250: at most 75 %[^wired-control]                                                                                                                                    | 2.0   |
| `3x00028` | Temperature setpoint                     | 0–260   | °C ×10         | reads `4x00005`, also in away mode[^setpoint-copies]                                                                                                                       | 2.0   |
| `3x00029` | AUX3 setpoint                            |         |                | reads `4x00006`[^setpoint-copies]                                                                                                                                          | 2.0   |
| `3x00030` | AUX4 setpoint                            |         |                | reads `4x00007`[^setpoint-copies]                                                                                                                                          | 2.0   |
| `3x00031` | Filter change interval                   | 0–6     | times per year | reads `4x00008`[^setpoint-copies]                                                                                                                                          | 2.0   |
| `3x00032` | Error info                               | bitmask |                | see [error codes](#error-codes)                                                                                                                                            | 2.0   |
| `3x00033` | AUX3 read value                          |         |                | humidity, CO2 or other, depending on the actuator; whole numbers[^aux-reading]                                                                                             | 2.0   |
| `3x00034` | AUX4 read value                          |         |                | as `3x00033`                                                                                                                                                               | 2.0   |
| `3x00035` | Constant pressure alarm, supply          | 0–9     |                | 0 none, 1 no setpoint entered, 2 deviation, 3 no pressure measured, 9 possible failure[^pressure-alarm]                                                                    | 2.0   |
| `3x00036` | Constant pressure alarm, extract         | 0–9     |                | as `3x00035`                                                                                                                                                               | 2.0   |
| `3x00037` | Filter guard alarm                       | 0–7     |                | 0 none, 1 supply filter dirty, 2 extract filter dirty, 3 both, 4 sensor fault supply, 5 sensor fault extract, 6 sensor fault both, 7 inaccurate calibration[^filter-guard] | 2.0   |
| `3x00038` | AUX2 status                              | 0–1     |                |                                                                                                                                                                            | 2.0   |
| `3x00039` | Fire risk alarm                          | 0–1     |                |                                                                                                                                                                            | 2.0   |
| `3x00040` | Cooker hood damper                       | 0–1     |                | 0 closed or no cooker hood, 1 open[^cooker-hood]                                                                                                                           | 2.0   |
| `3x00041` | S1 read value                            |         |                | humidity, CO2 or other, depending on the actuator; whole numbers[^aux-reading]                                                                                             | 2.6   |
| `3x00042` | Room sensor                              |         | °C ×10         | sensor T7, signed 16-bit[^room-sensor]                                                                                                                                     | 2.7   |
| `3x00043` | Post-heating control valve               | 0–100   | V ×10          | the valve's feedback voltage, 0.0–10.0 V; water models with an electric control valve[^valve-feedback]                                                                     | 2.8   |
| `3x00044` | Defrost active                           | 0–1     |                | [^defrost]                                                                                                                                                                 | 2.8   |
| `3x00045` | Airflow, supply                          | 0–3000  | m³/h           | C series[^airflow]                                                                                                                                                         | 2.9   |
| `3x00046` | Airflow, extract                         | 0–3000  | m³/h           | C series[^airflow]                                                                                                                                                         | 2.9   |
| `3x00047` | AUX1 status                              | 0–1     |                |                                                                                                                                                                            | 2.9   |
| `3x00048` | Status output valve control              | 0–100   | %              | 0 when the status output does not drive a valve                                                                                                                            | 3.4   |
| `3x00049` | Bypass state                             | 0–1     |                | 0 winter, 1 summer or dynamic[^bypass]                                                                                                                                     | 3.4   |
| `3x00050` | CO2                                      | 0–2000  | ppm            | 0 when there is none[^co2]                                                                                                                                                 | 3.4   |
| `3x00051` | Measured supply pressure                 |         | Pa             | 0 while `4x00009` is 0[^pressure]                                                                                                                                          | 3.6   |
| `3x00052` | Measured extract pressure                |         | Pa             | as `3x00051`                                                                                                                                                               | 3.6   |

## Holding registers (`4x`, read and write)

The unit refuses a value outside the range with Modbus exception 3 and changes nothing. The software differs from the
published ranges below; where no version is named, in every version from 2.6.2 to 4.3.3:

| Registers                                  | What the software does                                                                         |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| `4x00002`                                  | accepts any value; one above 2 has no effect                                                   |
| `4x00005`                                  | water models accept values from 50 before software 3.4.0, C5 and ENT water models before 3.8.1 |
| `4x00006`–`07`                             | software 3.8.1 and older: a write does something else[^aux-setpoint]                           |
| `4x00008`                                  | stores a value above 6 as 6                                                                    |
| `4x00010`–`11`                             | accept values from 0                                                                           |
| `4x00008`, `4x00012`, `4x00024`, `4x00027` | use only the low byte of the value                                                             |
| `4x00013`–`23`                             | accept any value                                                                               |
| `4x00025`–`26`                             | accept any value                                                                               |
| `4x00028`                                  | accepts values from 0                                                                          |
| `4x00032`                                  | accepts values up to 99                                                                        |
| `4x00034`                                  | accepts only 0                                                                                 |
| `4x00035`–`44`                             | Model 250: a value above 75 is stored as 75                                                    |
| `4x00048`                                  | water models accept values from 1 before software 3.4.0, C5 and ENT water models before 3.8.1  |
| `4x00068`                                  | accepts any value                                                                              |

The limits of Model 250 apply to the 250 ENT models from software 3.8.1.

A power cut resets `4x00001`–`04`, `4x00010`–`11`, `4x00055`, `4x00057`–`58`, `4x00062` and `4x00064`–`68`. The unit
keeps the other holding registers. Software 4.3.3.

After a power cut, a unit in home mode starts at the speed last set on its control panel, its electronic cooker hood or
in the Airfi app. If a speed has been written to `4x00001` since, it starts at the speed its SPEED inputs are wired
to.[^start-speed]

| Register       | Name                                            | Range     | Unit / scale   | Values and notes                                                                                                  | Since |
| -------------- | ----------------------------------------------- | --------- | -------------- | ----------------------------------------------------------------------------------------------------------------- | ----- |
| `4x00001`      | Speed                                           | 0–5       |                | 0 stops both fans[^speed-zero]                                                                                    | 2.0   |
| `4x00002`      | Forced control                                  | 0–2       |                | 0 off, 1 emergency stop, 2 away; writing 0 also acknowledges critical alarms and ends away mode[^emergency-stop]  | 2.0   |
| `4x00003`      | Direct control enabled                          | 0–1       |                |                                                                                                                   | 2.0   |
| `4x00004`      | Direct control                                  | 0–100     | %              | both fans; Model 250: at most 75 %                                                                                | 2.0   |
| `4x00005`      | Temperature setpoint                            | 50–260    | °C ×10         | water models at least 130; whole degrees only, 215 sets 21 °C[^whole-degrees]                                     | 2.0   |
| `4x00006`      | AUX3 setpoint                                   | 0–3000    |                | depends on the actuator; at most 100 in humidity mode                                                             | 2.0   |
| `4x00007`      | AUX4 setpoint                                   | 0–3000    |                | as `4x00006`                                                                                                      | 2.0   |
| `4x00008`      | Filter change interval                          | 0–6       | times per year | default 0[^filter-count]                                                                                          | 2.0   |
| `4x00009`      | Constant pressure control mode                  | 0–2       |                | 0 not in use, 1 at speeds 1–2, 2 at speeds 1–5                                                                    | 2.0   |
| `4x00010`      | Supply fan direct control                       | 25–100    | %              | Model 250: at most 75 %                                                                                           | 2.0   |
| `4x00011`      | Extract fan direct control                      | 25–100    | %              | Model 250: at most 75 %                                                                                           | 2.0   |
| `4x00012`      | Home / away                                     | 0–1       |                | 0 home, 1 away[^fan-speed][^home-speed]                                                                           | 2.0   |
| `4x00013`–`17` | Constant pressure setpoint, supply, speeds 1–5  | 0–500     | Pa             |                                                                                                                   | 2.0   |
| `4x00018`–`22` | Constant pressure setpoint, extract, speeds 1–5 | 0–500     | Pa             |                                                                                                                   | 2.0   |
| `4x00023`      | Constant pressure deviation alarm threshold     | 5–300     | Pa             | default 10                                                                                                        | 2.0   |
| `4x00024`      | Filter guard mode                               | 0–2       |                | 0 off, 1 on, 2 calibrate (then on)[^filter-guard]                                                                 | 2.0   |
| `4x00025`      | Filter guard fouling factor, supply             | 15–30     | ×10            | default 20[^filter-reference]                                                                                     | 2.0   |
| `4x00026`      | Filter guard fouling factor, extract            | 15–30     | ×10            | default 20[^filter-reference]                                                                                     | 2.0   |
| `4x00027`      | Critical alarm acknowledgement                  | 0–1       |                | 0 clears when the alarm ends, 1 waits for `4x00002` = 0; emergency stop, fire risk, water coil freezing           | 2.0   |
| `4x00028`      | Humidity boost: control factor                  | 10–100    | %              | default 15                                                                                                        | 2.0   |
| `4x00029`      | Humidity boost: deviation                       | 1–5       | %              | default 5                                                                                                         | 2.0   |
| `4x00030`      | Fire risk limit, supply air                     | 0–99      | °C             | 0 off, default 50                                                                                                 | 2.0   |
| `4x00031`      | Fire risk limit, extract air                    | 0–99      | °C             | 0 off, default 70                                                                                                 | 2.0   |
| `4x00032`      | Post-ventilation time                           | 0–10      | min            | default 3                                                                                                         | 2.0   |
| `4x00033`      | Alarm buzzer                                    | 0–1       |                | 0 sounds (default), 1 silent[^buzzer]                                                                             | 2.0   |
| `4x00034`      | Filter change reminder                          | 0–1       |                | 1 the filters are due; write 0 to reset[^filter-count]                                                            | 2.0   |
| `4x00035`–`39` | Supply fan speed at speeds 1–5                  | 25–100    | %              | defaults 30, 40, 50, 75, 100                                                                                      | 2.1   |
| `4x00040`–`44` | Extract fan speed at speeds 1–5                 | 25–100    | %              | as `4x00035`–`39`                                                                                                 | 2.1   |
| `4x00045`      | Separate supply values or common correction     | 0–1       |                | 0 separate values per speed, 1 one correction for all speeds                                                      | 2.1   |
| `4x00046`      | Supply fan correction                           | 1–199     | %              | 100 = none, 95 = −5 %, 105 = +5 %                                                                                 | 2.1   |
| `4x00047`      | Bypass setpoint                                 | 15–30     | °C             | default 22[^bypass-setpoint]                                                                                      | 2.1   |
| `4x00048`      | Bypass outdoor air lower limit                  | 1–30      | °C             | water models at least 9; default 9                                                                                | 2.1   |
| `4x00049`      | Bypass delay                                    | 5–30      | min            | default 5; the bypass moves one step per delay[^bypass-setpoint]                                                  | 2.1   |
| `4x00050`      | Supply air minimum                              | 10–25     | °C             | not scaled; default 14                                                                                            | 2.1   |
| `4x00051`      | Enhanced cooling allowed                        | 0–1       |                | 0 not allowed, 1 allowed[^boosted-cooling]                                                                        | 2.1   |
| `4x00052`      | Away temperature setpoint                       | 50–260    | °C ×10         | default 170; whole degrees only, as `4x00005`[^whole-degrees]                                                     | 2.3   |
| `4x00053`      | Cooling temperature limit                       | 10–25, 99 | °C             | 99 = controlled by `4x00055`                                                                                      | 2.3   |
| `4x00054`      | Preheating temperature limit                    | 2–6, 99   | °C             | below zero, written without the sign: 2 = −2 °C; 99 = controlled by `4x00055`[^preheating]                        | 2.3   |
| `4x00055`      | AUX2 forced control                             | 0–1       |                | 0 off, 1 on; reads 2 when not in use[^aux2]                                                                       | 2.3   |
| `4x00056`      | Internal humidity transmitter mode              | 0–2       |                | 0 switch, 1 transmitter, 2 not in use                                                                             | 2.5   |
| `4x00057`      | Sauna mode                                      | 0–1       |                | 0 off, 1 on[^sauna]                                                                                               | 2.5   |
| `4x00058`      | Pressure equalization / fireplace               | 0–1       |                | on for at most 1 h per on command; also reads 1 while AUX1 is active, except in motion detection mode[^fireplace] | 2.5   |
| `4x00059`      | Control knob menu lock                          | 0–1       |                | 0 menu usable, 1 locked[^menu-lock]                                                                               | 2.7   |
| `4x00060`      | CO2 boost setpoint                              | 200–3000  | ppm            | default 900[^co2-boost]                                                                                           | 2.8   |
| `4x00061`      | CO2 boost                                       | 0–1       |                | 0 off, 1 on[^co2-boost]                                                                                           | 2.8   |
| `4x00062`      | Boost time                                      | 0–120     | min            | [^boost-time]                                                                                                     | 2.8   |
| `4x00063`      | Boost speed                                     | 0–100     | %              | default 30[^boost-speed]                                                                                          | 2.8   |
| `4x00064`      | Boost blocking                                  | 0–4       |                | 0 all allowed, 1 humidity blocked, 2 CO2 blocked, 3 both blocked, 4 all blocked                                   | 2.9   |
| `4x00065`      | AUX1 status                                     | 0–1       |                | on for at most 1 h per on command[^fireplace]                                                                     | 2.9   |
| `4x00066`      | Modbus humidity sensor                          | 0–100     | %RH            | written by a Modbus client; 65535 when none has[^modbus-sensors]                                                  | 3.4   |
| `4x00067`      | Modbus CO2 sensor                               | 0–10000   | ppm            | as `4x00066`                                                                                                      | 3.4   |
| `4x00068`      | Modbus temperature sensor                       | −50–50    | °C ×10         | written by a Modbus client; 64536 (−100.0 °C) when none has[^modbus-sensors]                                      | 3.4   |

## Error codes

`3x00032`: each active code sets its bit, so the register holds the sum, such as 10 for E1 and E3.

| Code | Bit | Meaning                                                                  |
| ---- | --- | ------------------------------------------------------------------------ |
| E0   | 0   | General alarm                                                            |
| E1   | 1   | Fans stopped by a Modbus or Ethernet command                             |
| E2   | 2   | Bypass damper fault                                                      |
| E3   | 3   | Supply fan not turning                                                   |
| E4   | 4   | Extract fan not turning                                                  |
| E5   | 5   | Freeze protection, on every model                                        |
| E6   | 6   | Sensor fault                                                             |
| E7   | 7   | Frost protection pressure transmitter fault                              |
| E8   | 8   | Supply and extract temperatures implausible: check the unit's handedness |
| E9   | 9   | Constant pressure control alarm                                          |
| E10  | 10  | Memory write test failed at startup; not in the published map[^e10]      |

When the codes are on, in software 4.3.3:

- **E0:** while the fire risk alarm (`3x00039`) is, or while the unit's serial number, model or product ID is unset.
- **E1:** while the emergency stop flag `3x00017` is.
- **E3 and E4:** after the fan has turned slower than 50 rpm on consecutive checks for 2 minutes (5 minutes on C5
  models) while the unit drives it at 15 % or more, until the first check it turns again.
- **E5:** while `3x00018` is, and while an electric control valve reports less than 1.2 V. With the outdoor air at 7 °C
  or warmer, the valve alone turns on only E5, and the fans keep running.
- **E9:** while `3x00035` or `3x00036` is not 0, so also when no setpoint has been entered.

## Open questions

- `3x00005`: what it reads on a unit with the T2 sensor fitted.
- `3x00018`: whether each of its causes turns it on, on a unit.
- `3x00045`–`46`: what they read outside the C series, and which of the two the software fills with the supply airflow.
- The first software with map 2.0, and whether a map 3.5 exists.
- Byte 10 of the [announcement](#announcement).
- Registers per read and register counts on hardware versions other than 160.
- Whether the unit serves a web page. None was found in its software.

## Sources

Airfi's [Modbus register map](https://airfi.fi/en/dokumentit/modbus-register-map/),
[installation instructions](https://airfi.fi/en/support/brochures-and-instructions/?_post_tag=installation-instructions)
and [software update changelog](https://airfi.fi/en/support/brochures-and-instructions/?_post_tag=software-update), the
unit's software itself, and readings from units.

- No mark: from Airfi's published map or manual.
- "Software X": how software X behaves, not yet seen on a unit.
- "Seen on a unit, software X": read from a unit running software X.

A mark covers the sentences before it, back to the previous mark. A range such as "software 2.8.0–4.3.3" covers the
versions in [what each software version provides](#what-each-software-version-provides). The units had hardware
version 160.

[^academy]: [Airfi Academy: Modbus RTU or Modbus TCP in air handling units](https://airfi.fi/en/airfi-academy/modbus-rtu-or-modbus-tcp-in-air-handling-units-key-differences-and-connection-methods/).

[^reported]: Software 3.0.0, 3.0.2 and 3.2.0 report the previous map version, 2.4.5, 2.5 and 2.6. Software 3.0.2 and 3.2.0 still have the input registers of the map in this row. Seen on a unit, software 3.0.0, 3.0.2 and 3.2.0.

[^no-sensor]: About −60 to −63 °C (64906–64936) when no sensor is fitted; `3x00009` and other temperatures can read 0 just after the unit has started. Seen on a unit, software 2.6.2–4.3.3. Below −55 °C the unit treats a temperature input as missing or broken (E6), and the integration shows that temperature as unknown. Software 4.3.3.

[^fan-percent]: The control percentage the unit commands, equal to the fan's speed setting (`4x00035`–`44`), raised by a running boost; 0 at speed 0. Reads 0 on software 2.6.2. Seen on a unit, software 2.6.2–4.3.3. Reads 0 up to software 2.7.1 and is filled from 2.8.0 on, although 2.8.0–2.9.2 report maps 2.1 and 2.2; the integration goes by the reported map and uses it from map 2.4. Software 2.7.0–2.9.2.

[^fan-speed]: The speed step the unit runs at: 1 in away mode, when `4x00001` also reads 1 and `4x00002` and `3x00025` read 2; a running boost leaves it at the selected step. Away mode started during a stop by speed 0 starts the fans at 1. Seen on a unit, software 4.3.3.

[^home-speed]: Each 1, like each `4x00002` = 2, saves the current speed as the one to return to, also while away mode is on already. The speed then reads 1, so after a second 1 the unit returns home at speed 1. While an electronic cooker hood on the RS485 bus reports its damper open, the speed from before it opened is saved instead. Each 0 puts the saved speed back, also at home, where `4x00002` = 0 changes nothing. Only models 250 and 350 and, from software 3.8.1, their ENT models return to speed 0; the others stay at 1. Software 2.8.0–4.3.3; the hood: 4.3.3.

[^rpm]: Reads 0 on software 3.4.0 and older. About 600 rpm at the lowest speed setting, about 2 700 rpm at 100 %, 0 or a few dozen rpm when stopped. Seen on a unit, software 2.6.2–4.3.3.

[^emergency-stop]: On after `4x00002` = 1, and while the fire risk alarm or the hardwired stop input is; shown as E1. Speed 0 in `4x00001` does not set it. While it is on, whatever turned it on, `4x00002` and `3x00025` read 1, so no register shows whether a command or the hardwired input did. `4x00001` and `3x00024` read 0, and a speed written meanwhile is kept and used once it ends. `4x00002` = 0 ends a stop started with `4x00002` = 1; while the alarm or the input holds, the stop comes back within a second. `4x00002` = 2 ends it too and starts away mode, unless `4x00027` is 1; `4x00012` = 1 does not end it. While `4x00027` is 1, the stop also stays on after its cause has gone, until `4x00002` = 0 or `4x00027` = 0. Software 4.3.3. A power cut ended it on a unit wired to start at a fixed speed, which then ran at that speed. Seen on a unit, software 4.3.3; the stop, its release and the speed kept meanwhile also on 3.4.0.

[^unit-fault]: On while error E3 or E4 is, that is while a fan does not turn; the unit derives it on every read. Software 2.6.2–4.3.3.

[^defrost]: The defrost that starts when the frost protection pressure transmitter (E7) reads a pressure above the unit's defrost limit. Software 4.3.3. Also a forced defrost started from the Airfi app, after which `3x00049` can stay 1 for about a minute. Seen on a unit, software 4.3.3. In another defrost phase, with the bypass set to summer and the post-heater at full power, `3x00044` reads 0; it ends once the outdoor air is above −4 °C, or after 30 minutes. When the pressure-triggered defrost starts, the unit raises a fan running below a stored minimum to that minimum, which no register shows. Software 4.3.3.

[^bypass]: The damper position the unit has set, not a measured one; its three positions (winter, summer, dynamic) read 0 for winter and 1 for both others. Software 4.3.3.

[^bypass-setpoint]: Compared with T3 extract air (`3x00006`). The bypass steps towards summer, once every `4x00049` minutes, only while T3 is warmer than this and than T1, T1 is at least `4x00048`, and the supply air is warmer than `4x00050`; while T3 is cooler than this or than T1, or the supply air is cooler than `4x00050`, it steps back towards winter, and with T1 below `4x00048` it goes to winter. Boosted cooling (`4x00051`) uses the same comparison. Software 4.3.3.

[^co2]: The reading the unit's CO2 boost follows: a value written to `4x00067`, else the built-in sensor or multisensor. A CO2 transmitter on AUX3 or AUX4 shows only in `3x00033` or `3x00034`. Software 4.0.0 and 4.3.3.

[^co2-boost]: `4x00061` = 1 turns on the CO2 boost, which raises both fans gradually while `3x00050` is above `4x00060`; it does nothing on a unit with no reading there. A transmitter on AUX3 or AUX4 has its own boost with the setpoint `4x00006` or `4x00007`. The unit's control panel sets `4x00060` in steps of 100 ppm. Software 4.0.0 and 4.3.3.

[^boost-time]: Writing a number of minutes starts a boost and the register counts down; 0 ends it. No input register shows a running boost. Seen on a unit, software 4.3.3. It reads whole minutes left, rounded down, so 0 during the last minute. Software 4.3.3.

[^boost-speed]: Relative to each fan's control percentage: 50 runs it at 1.5 times. If either fan would exceed 100 %, the unit skips the boost. Software 3.4.0 and 4.3.3.

[^filter-count]: The unit counts the time it has been powered on since the last reset and sets `4x00034` once that passes one year divided by `4x00008`; it checks every 8 hours. A written 0 restarts the count also while the filters are not due. Changing the interval does not restart the count. The filter guard (`4x00024`–`26`, `3x00037`) neither uses nor changes these registers. Software 4.3.3.

[^read-limit]: Reads of 30 registers work. Seen on a unit, software 2.6.2–4.3.3. Software 4.3.3 refuses a longer read with exception 3; software 2.7.0–4.1.0 returns only the first 30 registers, and software 2.6.2 returns them all.

[^one-client]: Software 4.3.3 closes the older connection when a new client connects. Seen on a unit, software 4.3.3. Software 2.6.2–4.1.0 leaves the older connection open. While the newer client is connected, the unit carries out the older client's requests but sends the responses to the newer one, and closes the newer connection when the older one closes. After the newer client has left, the unit ignores the older client's requests until that client reconnects. It does not free the network buffer of a request it ignores, so enough of them can use up the buffers, after which the unit would not respond on the network at all, ping included, until it is restarted. Software 2.6.2–4.1.0; not seen on a unit.

[^announcement]: The layout, byte 10 included, is the same in software 2.6.2–4.3.3. Address, port, serial number and model code: seen on a unit, software 4.3.3. The numbering of the other models: software 4.3.3.

[^unpublished]: Airfi has not published map 2.2. Its map 2.3 names software 2.9.1, which reports map 2.1. Software 2.9.1 and 2.9.2.

[^aux-setpoint]: A write to `4x00006` accepts 0–2 and changes `4x00009`. A write to `4x00007` accepts 0–100 and does not change what `4x00007` reads. Software 2.6.2–3.8.1.

[^start-speed]: The start at the set speed: Airfi's instructions, from software 3.4.0. A speed set in the app is used even when the SPEED inputs are wired to another one: seen on a unit, software 4.3.3. `4x00001` itself is not kept, and writing a new speed to it also clears the stored start speed: software 3.4.0–4.3.3. Older software stores no speed at all: software 2.6.2–3.2.0. A unit stopped by `4x00001` = 0 started at its wired speed: seen on a unit, software 4.3.3.

[^speed-zero]: Seen on a unit, software 4.3.3. Software 2.6.2–3.4.0 refuses 0 with exception 3 on every model but 250 and 350; it refuses it on their ENT models too. Software 3.8.1–4.3.3 accepts it on every model. The refusal: seen on a unit, software 3.4.0. No published build of 3.7.0 or 3.8.0 has been found; the changelog lists only bug fixes for 3.8.1, so the integration offers the stop on every model from 3.8.0.

[^whole-degrees]: Decimals are dropped. Software 4.3.3.

[^filter-guard]: The guard runs only while AUX3 or AUX4 is in filter guard mode (`3x00013`, `3x00014`) or on a C5 model; otherwise the unit sets it back to off. `4x00024` also reads 1 while no calibration is stored, even with the guard off, and `3x00037` reads 0 while the guard is off, not calibrated or calibrating. The alarm comes on after 5 checks over the limit, one a minute, and goes off below 0.9 times the limit. Software 4.3.3. `4x00024` reads 1 on a unit without the guard: seen on a unit, software 4.3.3.

[^filter-reference]: The range, scale and default are the published ones, for a fouling factor of 1.5–3.0. The software uses the register for something else: it reads twice the pressure measured with clean filters in the last calibration, 0 before the first, and a write replaces that stored pressure with half the value. The factor itself is not on Modbus. Software 4.3.3.

[^buzzer]: It sounds when a fan does not turn (E3, E4), when the outdoor or extract air is below 2 °C with the outdoor air the warmer of the two, and when the outdoor air sensor is missing or broken. It does not sound for any other alarm. The beep on a speed change ignores this register. Software 4.3.3.

[^boosted-cooling]: Runs only while the supply air is warmer than `4x00050`, the extract air is warmer than the outdoor air and `4x00047`, the outdoor air is at least `4x00048`, the bypass is fully open, and neither the humidity boost nor sauna mode is on. Software 4.3.3.

[^preheating]: Software 2.9.3 returns the value with its sign: 65532 for −4 °C. Later software returns 4. Seen on a unit, software 2.9.3–4.3.3. Software 2.9.1 and 2.9.2 return the sign too.

[^sauna]: Ends when the unit's own sauna time has passed, 30 minutes by default, or in away mode. Writing 1 again starts the time over. It blocks the humidity boost and boosted cooling, but not the CO2 boost. Software 4.3.3. Away mode ends it: seen on a unit, software 4.3.3.

[^fireplace]: The hour applies to an on over Modbus, whatever the unit's own overpressure time is. An on ends a running boost (`4x00062`), and the function blocks the humidity boost while it runs. Software 4.3.3.

[^menu-lock]: Locks the menu of the control panel and nothing else. Software 4.3.3.

[^modbus-sensors]: A written value stays until the next write or power cut; it does not expire. 65535 is refused in `4x00066` and `4x00067`. No function of the unit uses `4x00068`. Software 4.0.0–4.3.3.

[^e10]: Software 4.3.3. Software 2.6.2–4.1.0 never sets it.

[^aux-mode]: Also reads 4: a second humidity transmitter for the humidity boost. Software 4.3.3.

[^freezing-risk]: On water models: the coil temperature (`3x00009`) is below the limit, 8 °C by default while the outdoor air is at most 5 °C and otherwise 4 °C, until it is 2 °C above it; or an electric control valve reports less than 1.2 V with the outdoor air below 7 °C. On any model: the freeze protection of the D7 output, when the outdoor and supply air are both below 3 °C or either sensor fails, until the supply air reaches 5 °C; or an external cooling coil with the supply air below 2 °C. Software 4.3.3.

[^humidity]: Reads 25 for anything lower and 90 for anything higher. Software 4.3.3.

[^forced-control]: The range is the published one; software 2.6.2–4.3.3 never returns 3. 2 in away mode: seen on a unit, software 4.3.3.

[^wired-control]: Also shows a control voltage wired to the unit, which then sets both fans: `3x00026` and `4x00003` read 1, and `3x00027` and `4x00004` the percentage. Software 4.3.3.

[^setpoint-copies]: Software 4.3.3.

[^aux-reading]: Decimals are dropped. Software 4.3.3.

[^pressure-alarm]: 3 is not in the published map: both fans have run for about 5 minutes without a measured pressure. Reads 0 while `4x00009` is 0. Software 4.3.3.

[^cooker-hood]: 1 while a hood on the unit's RS485 bus reports its damper open, for at most 2 hours, or while the wired speed input is open on a unit set to compensate for a hood. Software 4.3.3.

[^room-sensor]: Without the sensor, about −62 °C (64907–64910) on software 3.2.0–4.0.0, and varying values that mean nothing, such as 1917 and 62651, on 4.3.3. Seen on a unit, software 3.2.0–4.3.3. The sensor, scale and sign: software 4.3.3.

[^valve-feedback]: Software 4.3.3.

[^airflow]: Computed from a pressure difference of 0–1500 Pa, so at most about 2 980 m³/h. Software 4.3.3.

[^pressure]: Rounded to whole pascals; a negative pressure reads 0. Software 4.3.3. Reads 0 on a unit without constant pressure control: seen on a unit, software 4.3.3.

[^aux2]: Reads 2 while neither `4x00053` nor `4x00054` is 99. Software 2.9.3–4.3.3. 2 with both limits in use: seen on a unit, software 2.9.3–4.3.3.
