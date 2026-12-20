---
id: 20261220-controls-and-settings
status: accepted
rule: .agents/instructions/airfi.entities.instructions.md
---

# Sort writable entities into controls and settings by how people use them

## Context

Every writable entity is either uncategorised, so Home Assistant shows it under **Controls**, or has the `config`
category and shows under **Configuration**. The category also decides more than the device page: a `config` entity is
left out of the auto-generated dashboard, out of HomeKit Bridge unless included by hand, and is not exposed to Assist
or the cloud voice assistants by default. Until now each entity's category was chosen on its own, and the supply air
temperature and boosted cooling, which most households set once, sat among the everyday controls.

## Decision

A **control** is something a person changes in response to the moment: leaving home, cooking, a shower, the sauna,
lighting the fireplace. It is changed often, its effect ends when the moment does, and it belongs on a dashboard. A
**setting** decides how the unit behaves by itself: set once or a few times a year, usually with a factory default
and a range from the manual. When in doubt, the question is whether a household member who did not set up Home
Assistant would look for it; if so, it is a control.

The controls are the fan, the boost and the fireplace and sauna functions, which are exactly the panel card's keys.
Everything else that writes is a setting and carries the `config` category, including the supply air temperature and
boosted cooling. Fireplace and sauna stay controls although they are occasional: each is tied to a moment.

Airfi's own app makes the same split: its front page holds the everyday controls, and every temperature setting sits
under its settings tab. Someone moving between the app and Home Assistant finds the setpoint in the same group in both.

## Consequences

- A new writable entity gets its category from this test when it is added; plan 06's temperature entities and the
  alarm sound start as settings.
- Moving an existing entity changes its category in the entity registry for existing installs too. Entity IDs and
  states stay, so it is not a breaking change, but the release notes say where the entity went.
- A voice assistant keeps an exposure choice it has already stored for an entity, so moving one to `config` changes
  the default only where nothing was stored yet.
- The card and the device page tell the same story: a key on the card is a control, and a new key needs a control.
