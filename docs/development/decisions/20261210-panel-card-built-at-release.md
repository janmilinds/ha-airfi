---
id: 20261210-panel-card-built-at-release
status: superseded
supersedes: 20261127-panel-card-ships-with-integration
superseded-by: 20261212-panel-card-built-at-release-missing-file-tolerated
---

# Build the panel card when the release is made, and ship it inside the integration

## Context

The dashboard card mirrors the unit's control panel: speed steps, a boost countdown, configurable middle slots. Its
sources are TypeScript with Lit in `frontend/`. Until now the bundled file was committed next to the Python code, and
a workflow failed whenever it was not what the sources built. Every card change therefore carried a minified file in
its diff, and rebasing or stacking card branches conflicted on that file. The blueprint's release tooling now builds
generated files in `script/hooks/build.post.sh`, and its release rule is that build output is never committed.

## Decision

The card still ships inside the integration and is still built from `frontend/` with esbuild, but the built
`custom_components/airfi_home/frontend/airfi-home-panel-card.js` is no longer committed. `script/hooks/build.post.sh`
bundles it into the release ZIP, which is what HACS installs. The develop and test pre hooks build it in place when it
is missing or older than its sources, because `async_setup()` reads it at startup. Node is a pinned project tool in
`.config/mise/conf.d/project.toml`.

The rest of the earlier decision stands: `async_setup()` serves the file and loads it on every dashboard page, its URL
carries a hash of the file, and the card type is `custom:airfi-home-panel-card`.

## Considered options

**A missing file only skips the card.** Development and tests would need no Node, but setup would gain a code path
that never happens in a release, and tests would check a stub instead of the real card.

## Consequences

- Running Home Assistant or the tests from a checkout needs Node; mise brings it in every environment.
- A clone of the default branch has no card. HACS installs only the release ZIP (`hide_default_branch`).
- The card finds its entities by `translation_key`, so renaming a key breaks the card as well as automations;
  `tests/test_frontend.py` checks every key the card uses.
- The card's type and options are in users' dashboards, so renaming them is a breaking change.
