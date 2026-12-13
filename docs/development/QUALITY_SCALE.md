# Integration Quality Scale

Airfi measures itself against Home Assistant's [Integration Quality Scale](https://contributors.home-assistant.io/core/quality-scale/).
The tier is a self-assessment: Home Assistant shows every custom integration as `custom` and checks none of this, so the
assessment is only worth what its evidence is worth.

## Where the status lives

[`custom_components/airfi_home/quality_scale.yaml`](../../custom_components/airfi_home/quality_scale.yaml) lists every
rule as `done`, `todo` or `exempt`, in the format Home Assistant Core uses. Each entry names its evidence: the file, the
behavior or the documentation section that meets the rule, or why the rule does not apply. That file is the only
place the status is kept; this page explains it.

`manifest.json` → `quality_scale` states the tier reached. `tests/test_quality_scale.py` does what hassfest does for
Core integrations and skips for custom ones: it fails when a rule is missing from the file, when an exemption gives no
reason, or when a rule of the claimed tier or below is still `todo`.

## Current tier: Gold

| Tier     | Status  | Open rules                |
| -------- | ------- | ------------------------- |
| Bronze   | ⚠️ met¹ | `dependency-transparency` |
| Silver   | ✅ met  | —                         |
| Gold     | ✅ met  | —                         |
| Platinum | ✅ met² | —                         |

¹ The integration's own code meets every Bronze rule. `dependency-transparency` stays open because of
[pymodbus](https://github.com/pymodbus-dev/pymodbus), the one library it uses: it is open source, on PyPI and tagged on
GitHub, but its releases are uploaded by hand rather than built and published by a public CI pipeline, which the rule
asks for. Only pymodbus can close this. The test lists it as the one known exception, and fails once the rule is met so
that the exception is removed.

² Every Platinum rule is done or exempt; `manifest.json` does not claim the tier yet.

## Exemptions

The rules marked `exempt` do not apply to an integration of this shape:

- **No service actions, triggers or conditions**, so the rules about them and their documentation do not apply. Entity
  commands still raise translated errors.
- **No credentials.** Modbus TCP has none, so there is nothing to reauthenticate:
  [decision record 20260407](decisions/20260407-reauthentication-not-applicable.md).
- **No options**, so there are no configuration parameters to document.
- **One unit per config entry, one device per unit.** Devices cannot appear or go stale within an entry; the device
  goes with the entry.
- **No HTTP**, so there is no web session to inject.

## Updating the assessment

1. Run the `haci-quality-review` skill against the branch.
2. Change the rule's entry in `quality_scale.yaml`, with the evidence in its `comment`.
3. Raise `quality_scale` in `manifest.json` only when every rule of the new tier is `done` or `exempt`;
   `script/test` refuses anything else.
4. Update the table above.
