---
name: "Airfi Entities"
description: "Which entities may stop the ventilation, and which never may"
applyTo: "custom_components/airfi_home/fan/**, custom_components/airfi_home/number/**, custom_components/airfi_home/select/**, custom_components/airfi_home/switch/**, custom_components/airfi_home/button/**"
paths:
  - "custom_components/airfi_home/fan/**"
  - "custom_components/airfi_home/number/**"
  - "custom_components/airfi_home/select/**"
  - "custom_components/airfi_home/switch/**"
  - "custom_components/airfi_home/button/**"
---

# Airfi Entity Instructions

## The ventilation never stops from a user-facing control

- ❌ The fan entity, any entity enabled by default, and anything reaching voice assistants never write speed 0 to
  4x01, never set the emergency stop 4x02, and never drive a fan below 25 %.
- ✅ The fan's off is away mode (4x12 = 1); on is at-home mode (4x12 = 0); its speeds are 1–5.
- ✅ An entity that can stop the fans is disabled by default and carries a `config` or `diagnostic` category, which
  also keeps it out of HomeKit Bridge.
- ❌ A stop for emergencies is never folded into the fan's off, away mode or a speed step; if one is ever offered, it
  is its own, explicitly named control.

Source: docs/development/decisions/20261125-ventilation-never-off.md
