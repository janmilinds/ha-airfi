---
name: "Panel Card"
description: "The dashboard card's sources, its build, and what reaches users' dashboards"
applyTo: "frontend/**, custom_components/airfi_home/frontend/**"
paths:
  - "frontend/**"
  - "custom_components/airfi_home/frontend/**"
---

# Panel Card Instructions

The card's sources are `frontend/src/`; `custom_components/airfi_home/frontend/airfi-home-panel-card.js` is built
from them and never edited by hand. Commit both together.

```bash
cd frontend && npm ci --ignore-scripts   # once, or after a lockfile change
npm run check                            # tsc, no auto-fix
npm run build                            # rewrites the built file
```

Browsers keep the built file for a month, and a rebuild does not change its versioned URL: try a rebuilt card with the
browser's developer tools open and **Disable cache** on, or clear the companion app's cache.

- The card drives entities through their services only (`fan`, `switch`, `select`, …), never the API or Modbus
  directly, and never stops the ventilation.
- Card text lives in `frontend/src/strings.ts`, one block per language the integration ships (`en`, `fi`, `sv`, `pl`),
  not in `translations/*.json`.
- The card finds entities by platform and `translation_key`, listed in `frontend/src/roles.json`.
  `tests/test_frontend.py` fails when a key there has no entity of that platform.
- What an entity already publishes — the fan's `percentage_step`, the boost select's `options` — the card reads from
  its state rather than repeating it.
- The card type `airfi-home-panel-card` and its option names (`device`, `name`, `top`, `top_name`, `bottom`,
  `bottom_name`, `labels`, `center`, `readouts`) are in users' dashboards: renaming one is a breaking change.

Source: docs/development/decisions/20261127-panel-card-ships-with-integration.md
