# How the release notes for Airfi read

Airfi is a Home Assistant integration for Airfi ventilation units. It connects to the unit over the local network
(Modbus TCP), finds units on its own, and gives them native Home Assistant entities: a fan for the ventilation,
temperature and humidity sensors, a supply air temperature setting, and switches for the unit's special functions. The
entities work with Apple Home through HomeKit Bridge and are designed for voice assistants.

## Who reads them

People who use Home Assistant and own an Airfi unit. Most know their unit and Home Assistant's UI, not Modbus. Some
are advanced users who read the unit's registers, set up entities for them, and want to know exactly what changed.

- Say first, in plain language, what changes for the user and what they need to do.
- Technical detail only where an advanced user needs it to act: the unit's software version a change depends on, in
  parentheses at the end of the plain sentence, such as "(software 3.4.0 or newer)". Never a register address or a
  register map version.
- Leave out how the integration works inside: its classes, functions, tests and internal terms such as coordinator,
  config entry or listener. Network details (multicast, DHCP) only where a user has to act on them, for example to
  let discovery reach Home Assistant.

## Length

The notes are read in Home Assistant's update dialog, and the full changelog is one link away. Keep the body to about
15 lines.

- One bullet per change a user notices: one sentence, two at most. No nested lists.
- Name what changed; leave out how it works, examples, error message texts, and lists of icons or model codes.
- A setting's range only in a fix that changes it.
- A fix to something added in the same release is part of that feature, not a fix of its own.
- All fixes to one language's wording share one bullet, starting with the language and "translations", such as
  "Polish translations:", never the language name alone.
- Nothing the commits do not say, such as a minimum Home Assistant version.

## Order

1. Anything a user must do **before or while updating** comes first, as numbered steps, with nothing above it but one
   sentence of context. A release that moves the integration to a new domain, or otherwise needs units deleted and added
   again, repeats the steps from the "Moving from version 1.x" section of `docs/user/GETTING_STARTED.md` word for word,
   including what carries over and what must be set again.
2. Other changes that break something a user relies on: say what stops working and what to do instead. Only in a
   major release; in a minor one, such a change goes under what is new or the fixes.
3. What is new, grouped by what the user notices, not by code area.
4. Fixes.

## Rules

- Never mention, link or compare with any other Airfi integration or repository.
- Use Home Assistant's own names for its menus, in bold, with `>` between steps: **Settings** > **Devices & services**.
- "Unit" or "device" for the ventilation unit, never "air handling unit".
- No internal work: tests, refactoring, tooling, agent review.
- Never repeat the caution about updating from 1.x: `header.md` adds it above every release's notes.
