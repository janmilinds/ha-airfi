---
id: 20261127-panel-card-ships-with-integration
status: accepted
rule: .agents/instructions/airfi.frontend.instructions.md
---

# Ship the panel card inside the integration, built from TypeScript

## Context

The dashboard card that mirrors the unit's control panel has a visual editor and state logic: speed steps, a boost
countdown, configurable middle slots. Cards usually live in a repository of their own and are installed and added
as a dashboard resource separately, which is a second install and a second version to keep in step with the entities
the card relies on.

## Decision

The card ships inside the integration. Its sources are TypeScript with Lit in `frontend/`, bundled by esbuild into
`custom_components/airfi_home/frontend/airfi-home-panel-card.js`, and the built file is committed. `async_setup()`
serves that file and loads it on every dashboard page, so the card is offered in the card picker with no resource to
add; no card appears until a user adds one. A hash of the built file, read at startup, is in the URL, so a browser
keeps the card for a month and loads a new one once Home Assistant starts with a changed file. The card type is
`custom:airfi-home-panel-card`, named after the domain: card names share one registry in the browser, and only the
domain is sure to be unique.

## Considered options

**A separate card repository.** The usual route, but every user installs and updates two things, and a card release
can drift from the entity keys of the integration release a user runs.

**One hand-written JavaScript component, no build.** No npm tooling at all, but no type checking for the editor
schema and the state logic either, which is where the card's mistakes would be.

## Consequences

- The release zip carries the committed file as is, so the `Panel card` workflow fails when it is not what
  `frontend/` builds.
- The card finds its entities by `translation_key`, so renaming a key breaks the card as well as automations;
  `tests/test_frontend.py` checks every key the card uses.
- The card's type and options are in users' dashboards, so renaming them is a breaking change.
- `frontend/` brings npm dependencies whose updates are not automated yet.
