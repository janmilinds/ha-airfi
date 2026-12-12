---
id: 20261212-panel-card-built-at-release-missing-file-tolerated
status: accepted
supersedes: 20261210-panel-card-built-at-release
rule: .agents/instructions/airfi.frontend.instructions.md
---

# Build the panel card when the release is made, and load the integration without it

## Context

The panel card's built file is not committed: `script/hooks/build.post.sh` bundles it into the release ZIP, and the
development hooks build it in place. Setup reads the file at startup for the hash in the card's URL, and until now a
missing file stopped the whole integration from loading. A copy taken straight from the repository has no card: the
release page's automatic source archive, GitHub's "Download ZIP", a clone, and VS Code's debug and test runners, which
start Home Assistant and pytest without the hooks.

## Decision

The card is still built when the release is made and never committed. `script/setup/bootstrap`, `script/develop` and
`script/test` build it in place when it is missing or older than its sources, so development and the tests run the
real card. Without the file, setup logs a warning and skips the card; the rest of the integration loads. Node is a
pinned project tool in `.config/mise/conf.d/project.toml`.

The earlier record rejected skipping the card as the way development and tests get by without Node. It is not that
here: the hooks still build the card, and the missing-file path only keeps a copy without it from failing as a whole.

## Consequences

- A user who installs from a source archive gets a working integration without the card, and a warning saying to
  install the release's ZIP file.
- Running Home Assistant or the tests from a checkout needs Node to have the card; mise brings it in every environment.
- The card finds its entities by `translation_key`, so renaming a key breaks the card as well as automations;
  `tests/test_frontend.py` checks every key the card uses.
- The card's type and options are in users' dashboards, so renaming them is a breaking change.
