---
name: "Panel Card"
description: "The dashboard card's sources, its build, and what reaches users' dashboards"
applyTo: "frontend/**, custom_components/airfi_home/frontend/**"
paths:
  - "frontend/**"
  - "custom_components/airfi_home/frontend/**"
---

# Panel Card Instructions

The card's sources are `frontend/src/`. `custom_components/airfi_home/frontend/airfi-home-panel-card.js` is built from
them and never committed or edited by hand: git ignores the whole `custom_components/airfi_home/frontend/` folder, so
nothing placed there reaches a release except what `script/hooks/build.post.sh` writes. `script/setup/bootstrap`,
`script/develop` and `script/test` rebuild the card first when it is missing or older than its sources. Without the
file, the rest of the integration still loads and logs a warning.

```bash
cd frontend && npm ci --ignore-scripts   # once, or after a lockfile change
npm run check                            # tsc, no auto-fix
npm run build                            # rewrites the built file
npm test                                 # Vitest in headless Chromium, with the coverage floor
```

`script/lint` formats the card's TypeScript and JSON with Prettier and `script/lint-check` checks them;
`script/type-check` runs `npm run check` after mypy; a full `script/test` runs `npm test` after pytest. The hooks in
`script/hooks/` do all three, and `script/setup/bootstrap` fetches the browser.

- The card's tests are in `frontend/test/`. The card's own behaviour is tested by mounting it with the fake `hass` of
  `test/hass.ts` and reading its shadow root, not by reaching into its private members. A change to what the card
  shows or does comes with a test. The coverage floor in `vitest.config.ts` only goes up.

A rebuilt card reaches the browser once Home Assistant restarts: its URL carries a hash of the built file, read at
startup, and browsers keep each URL for a month.

- The card drives entities through their services only (`fan`, `switch`, `select`, …), never the API or Modbus
  directly, and never stops the ventilation (Source: docs/development/decisions/20261125-ventilation-never-off.md).
- Card text lives in `frontend/src/strings.ts`, one block per language the integration ships (`en`, `fi`, `sv`, `pl`),
  not in `translations/*.json`.
- The card finds entities by platform and `translation_key`, listed in `frontend/src/roles.json`.
  `tests/test_frontend.py` fails when a key there has no entity of that platform.
- `frontend/src/icons.json` gives the fan sensors icons of the card's own, by translation key, as the integration's look
  too much alike without a name beside them. An icon the user chose always goes before them and is never
  turned.
- The card's notices — faults, a stopped ventilation, a due filter change, a new firmware — are listed in `frontend/src/notices.json`, most
  serious first. `causes` names the entities, or the stop causes, whose notice makes this one redundant, as one cause turns several of the
  unit's flags on; `state` is the state that needs attention when it is not `on`, `text` the key in `strings.ts` of
  a text shown instead of the entity's name, and `code` the unit's error code of an `error_eN` sensor ("E3"), which
  `tests/test_frontend.py` ties to the key. A new diagnostic binary sensor needs an entry there; `tests/test_frontend.py` fails without one. The exception is
  `binary_sensor/status.py`: defrost, the heat recovery bypass and the cooker hood damper show normal operation and get
  no notice.
- Why the fans stand comes from the running sensor's `stop_cause` attribute, which names the same cause as the repair
  issue; the card never works out a cause that the entities' current states do not show. `stopCauses` in `notices.json`
  gives the causes a notice also stands for while its own entity is off or disabled, each with its text in
  `strings.ts`: the unit can hold the stop of an alarm that has ended. That notice opens the running sensor.
  A freezing risk alarm that is on does not hide the emergency stop, which can be a stop of its own.
- The notices open from the key in the card's top corner, which is always there; a dot on it takes the most serious
  notice's color. A fault while the fans run replaces the usual status with "Fault E3", from the notice's
  `code`, and no option turns that off; a fault without a code never reaches the status line, and a stop keeps
  "Stopped".
- While the fans are stopped, the card shows neither away mode nor a speed as active, whatever the fan entity says.
  It reads speed 0 and the emergency stop from the fan's `operating_mode` attribute, never from its icon or state, and
  every other stop from the emergency stop alarm and the running sensor. The away and boost keys are disabled during any
  stop. While the emergency stop alarm is on, the speed keys are disabled too: the unit keeps speed 0 then, whatever speed is written (seen on software 4.3.3).
- A key that works out its value from the current one, as the speed, away and boost keys do, steps from a `PendingValue`
  (`src/pending.ts`), never straight from the entity's state: that still holds the old value while a write is on its
  way, so a quick second press would repeat the first. Speed or boost presses in a row send one call; a speed
  still waiting when the away key is pressed is sent before away mode, as the unit returns to it.
- What an entity already publishes — the fan's `percentage_step`, the boost select's `options` — the card reads from
  its state rather than repeating it.
- The card type `airfi-home-panel-card`, its option names (`device`, `name`, `style`, `top`, `top_name`, `bottom`,
  `bottom_name`, `labels`, `show_name`, `show_status`, `readouts`) and the `style` values `panel` and
  `minimal` are in users' dashboards: renaming one is a breaking change. The card ignores an option it no longer has,
  such as the `name` of a reading, and never reports it as an error.

Source: docs/development/decisions/20261212-panel-card-built-at-release-missing-file-tolerated.md
