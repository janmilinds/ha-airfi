import { afterEach, describe, expect, it, vi } from "vitest";

import "../src/airfi-home-panel-card";
import { CARD_TYPE } from "../src/config";
import type { HomeAssistant } from "../src/hass";
import { DEVICE, DEVICE_NAME, button, fan, id, makeHass, mount, text, type Card, type StateSpec } from "./hass";

const BOOST = { state: "0", attributes: { options: ["0", "30", "60", "90", "120"] } };

/** A unit running at the given speed with boost available, plus the given states. */
function running(speed: number, states: Record<string, StateSpec> = {}) {
  return makeHass({
    states: {
      "fan.fan": fan(speed, { friendly_name: "Ventilation" }),
      "select.boost_timer": BOOST,
      "binary_sensor.ventilation_running": "on",
      ...states,
    },
  });
}

function status(card: Card): string | undefined {
  return text(card, ".status");
}

function lastCall(hass: HomeAssistant): unknown[] {
  return (hass.callService as ReturnType<typeof vi.fn>).mock.lastCall ?? [];
}

afterEach(() => {
  document.body.replaceChildren();
  vi.useRealTimers();
});

describe("without a device", () => {
  it("asks for one when none is chosen", async () => {
    const card = await mount(running(3), { device: undefined });
    expect(text(card, ".note")).toBe("Choose an Airfi device in the card settings");
  });

  it("asks for one when the chosen device has no fan", async () => {
    const card = await mount(running(3), { device: "not-airfi" });
    expect(text(card, ".note")).toBe("Choose an Airfi device in the card settings");
  });
});

describe("speed", () => {
  it("shows the speed in the status line and in the speed column", async () => {
    const card = await mount(running(3));
    expect(status(card)).toBe("Speed 3");
    expect(text(card, ".name")).toBe(DEVICE_NAME);
    expect(button(card, "Speed 3").getAttribute("aria-pressed")).toBe("true");
    expect(button(card, "Speed 2").getAttribute("aria-pressed")).toBe("false");
    expect(card.shadowRoot.querySelectorAll(".column.start button")).toHaveLength(5);
  });

  it("takes the number of speeds from the fan's step", async () => {
    const card = await mount(running(1, { "fan.fan": fan(1, { percentage: 25, percentage_step: 25 }) }));
    expect(card.shadowRoot.querySelectorAll(".column.start button")).toHaveLength(4);
  });

  it("steps one speed faster or slower", async () => {
    const hass = running(3);
    const card = await mount(hass);
    button(card, "Speed up").click();
    expect(lastCall(hass)).toEqual(["fan", "set_percentage", { entity_id: id("fan.fan"), percentage: 80 }]);
    button(card, "Slow down").click();
    expect(lastCall(hass)).toEqual(["fan", "set_percentage", { entity_id: id("fan.fan"), percentage: 40 }]);
    button(card, "Speed 5").click();
    expect(lastCall(hass)).toEqual(["fan", "set_percentage", { entity_id: id("fan.fan"), percentage: 100 }]);
  });

  it("disables the key that would go past the fastest or slowest speed", async () => {
    const fastest = await mount(running(5));
    expect(button(fastest, "Speed up").disabled).toBe(true);
    expect(button(fastest, "Slow down").disabled).toBe(false);
    const slowest = await mount(running(1));
    expect(button(slowest, "Speed up").disabled).toBe(false);
    expect(button(slowest, "Slow down").disabled).toBe(true);
  });

  it("speaks the speed keys' longer name where the language has one", async () => {
    const card = await mount(makeHass({ language: "fi", states: { "fan.fan": fan(3), "select.boost_timer": BOOST } }));
    expect(button(card, "Lisää nopeutta").disabled).toBe(false);
    expect(status(card)).toBe("Nopeus 3");
  });
});

describe("away mode", () => {
  const away = () =>
    makeHass({
      states: {
        "fan.fan": { state: "off", attributes: { percentage: 0, percentage_step: 20, operating_mode: "away" } },
        "select.boost_timer": BOOST,
      },
    });

  it("shows away mode and no speed", async () => {
    const card = await mount(away());
    expect(status(card)).toBe("Away");
    expect(button(card, "Away").getAttribute("aria-pressed")).toBe("true");
    expect(card.shadowRoot.querySelector(".column.start .selected")).toBeNull();
  });

  it("turns the fan on from away mode with either speed key, and with the away key", async () => {
    const hass = away();
    const card = await mount(hass);
    for (const label of ["Speed up", "Slow down", "Away"]) {
      button(card, label).click();
      expect(lastCall(hass)).toEqual(["fan", "turn_on", { entity_id: id("fan.fan") }]);
    }
  });

  it("turns the fan off with the away key while it runs", async () => {
    const hass = running(3);
    const card = await mount(hass);
    button(card, "Away").click();
    expect(lastCall(hass)).toEqual(["fan", "turn_off", { entity_id: id("fan.fan") }]);
  });
});

describe("stops", () => {
  it("shows a stop by speed 0, keeping the speed keys and disabling away and boost", async () => {
    const card = await mount(
      running(0, {
        "fan.fan": { state: "off", attributes: { percentage: 0, percentage_step: 20, operating_mode: "stopped" } },
      })
    );
    expect(status(card)).toBe("Stopped");
    expect(card.shadowRoot.querySelector(".status.alert")).not.toBeNull();
    expect(button(card, "Away").disabled).toBe(true);
    expect(button(card, "Boost").disabled).toBe(true);
    expect(button(card, "Speed up").disabled).toBe(false);
    expect(button(card, "Speed 3").disabled).toBe(false);
  });

  it("shows no speed and no away mode while the fans stand, whatever the fan entity says", async () => {
    const card = await mount(running(3, { "fan.fan": fan(3, { operating_mode: "stopped" }) }));
    expect(status(card)).toBe("Stopped");
    expect(card.shadowRoot.querySelector(".column.start .selected")).toBeNull();
    expect(button(card, "Away").getAttribute("aria-pressed")).toBe("false");
  });

  it("disables the speed keys too while the emergency stop holds the fans", async () => {
    const card = await mount(running(3, { "binary_sensor.emergency_stop": "on" }));
    expect(status(card)).toBe("Stopped");
    for (const label of ["Speed up", "Slow down", "Speed 3", "Away", "Boost"]) {
      expect(button(card, label).disabled, label).toBe(true);
    }
  });

  it("shows a stop no command made from the running sensor", async () => {
    const card = await mount(running(3, { "binary_sensor.ventilation_running": "off" }));
    expect(status(card)).toBe("Stopped");
    expect(button(card, "Speed up").disabled).toBe(false);
  });

  it("does not take one fan's fault for a stop, and shows the fault instead", async () => {
    const card = await mount(
      running(3, {
        "binary_sensor.ventilation_running": "off",
        "binary_sensor.error_e3": "on",
        "binary_sensor.error_e4": "off",
      })
    );
    expect(status(card)).toBe("Fault E3");
    expect(card.shadowRoot.querySelector(".status.alert")).not.toBeNull();
    expect(button(card, "Speed 3").getAttribute("aria-pressed")).toBe("true");
  });

  it("takes both fans' faults with the running sensor off for a stop", async () => {
    const card = await mount(
      running(3, {
        "binary_sensor.ventilation_running": "off",
        "binary_sensor.error_e3": "on",
        "binary_sensor.error_e4": "on",
      })
    );
    expect(status(card)).toBe("Stopped");
  });
});

describe("status line", () => {
  it("shows the most serious fault with a code while the fans run", async () => {
    const card = await mount(running(3, { "binary_sensor.error_e2": "on", "binary_sensor.error_e6": "on" }));
    expect(status(card)).toBe("Fault E2");
  });

  it("keeps the usual status for a fault without a code", async () => {
    const card = await mount(running(3, { "binary_sensor.freezing_risk_alarm": "on" }));
    expect(status(card)).toBe("Speed 3");
    expect(card.shadowRoot.querySelector(".status.alert")).toBeNull();
  });

  it("adds the fireplace, the sauna and a running boost", async () => {
    const card = await mount(
      running(3, {
        "switch.fireplace_function": "on",
        "switch.sauna_function": "on",
        "select.boost_timer": { ...BOOST, state: "60" },
      })
    );
    expect(status(card)).toBe("Speed 3 · Fireplace · Sauna · Boost 60 min");
  });

  it("counts a boost down from its end time", async () => {
    vi.useFakeTimers({ toFake: ["Date", "setInterval", "clearInterval"] });
    vi.setSystemTime(new Date("2026-12-20T12:00:00Z"));
    const card = await mount(
      running(3, { "select.boost_timer": { ...BOOST, state: "30" }, "sensor.boost_end": "2026-12-20T12:25:30Z" })
    );
    expect(status(card)).toBe("Speed 3 · Boost 26 min");
    vi.advanceTimersByTime(60_000);
    await card.updateComplete;
    expect(status(card)).toBe("Speed 3 · Boost 25 min");
    expect(vi.getTimerCount()).toBe(1);

    card.hass = running(3);
    await card.updateComplete;
    expect(status(card)).toBe("Speed 3");
    expect(vi.getTimerCount()).toBe(0);
  });

  it("shows the fan's own state, marked, while it is unavailable", async () => {
    const card = await mount(makeHass({ states: { "fan.fan": "unavailable" } }));
    expect(status(card)).toBe("unavailable");
    expect(card.shadowRoot.querySelector(".status .unavailable")).not.toBeNull();
    expect(card.shadowRoot.querySelector(".status.alert")).toBeNull();
    for (const label of ["Speed up", "Slow down", "Speed 3", "Away", "Boost"]) {
      expect(button(card, label).disabled, label).toBe(true);
    }
  });

  it("shows an unknown fan's state below the keys when the status line is off", async () => {
    const card = await mount(makeHass({ states: { "fan.fan": "unknown" } }), { show_status: false });
    expect(status(card)).toBeUndefined();
    expect(text(card, ".panel > .note")).toBe("unknown");
    expect(card.shadowRoot.querySelector(".panel.state-note")).not.toBeNull();
  });

  it("can hide the name and show another", async () => {
    expect(text(await mount(running(3), { name: "Upstairs" }), ".name")).toBe("Upstairs");
    expect(text(await mount(running(3), { show_name: false }), ".name")).toBeUndefined();
  });
});

describe("boost", () => {
  it("steps to the next longer time, and off after the longest", async () => {
    const hass = running(3, { "select.boost_timer": { ...BOOST, state: "60" } });
    const card = await mount(hass);
    button(card, "Boost").click();
    expect(lastCall(hass)).toEqual(["select", "select_option", { entity_id: id("select.boost_timer"), option: "90" }]);

    hass.states[id("select.boost_timer")] = { ...BOOST, state: "120" };
    card.hass = { ...hass, states: { ...hass.states } };
    await card.updateComplete;
    button(card, "Boost").click();
    expect(lastCall(hass)).toEqual(["select", "select_option", { entity_id: id("select.boost_timer"), option: "0" }]);
  });

  it("starts a time from the column, and ends it when picked again", async () => {
    const hass = running(3, { "select.boost_timer": { ...BOOST, state: "60" } });
    const card = await mount(hass);
    expect(button(card, "Boost for 60 minutes").getAttribute("aria-pressed")).toBe("true");
    button(card, "Boost for 30 minutes").click();
    expect(lastCall(hass)).toEqual(["select", "select_option", { entity_id: id("select.boost_timer"), option: "30" }]);
    button(card, "Boost for 60 minutes").click();
    expect(lastCall(hass)).toEqual(["select", "select_option", { entity_id: id("select.boost_timer"), option: "0" }]);
  });

  it("says so and disables the keys on a unit without boost", async () => {
    const card = await mount(makeHass({ states: { "fan.fan": fan(3) } }));
    expect(text(card, ".panel > .note")).toBe("This device does not support boost");
    expect(button(card, "Boost").disabled).toBe(true);
    expect(button(card, "Boost for 120 minutes").disabled).toBe(true);
  });
});

describe("the notices", () => {
  it("names the corner key by the number of notices and colors its dot by the most serious", async () => {
    const quiet = await mount(running(3));
    expect(button(quiet, "More").querySelector(".badge")).toBeNull();

    const card = await mount(running(3, { "binary_sensor.filter_change_due": "on", "binary_sensor.error_e2": "on" }));
    const key = button(card, "More, 2 notices");
    expect(key.querySelector(".badge.fault")).not.toBeNull();
    expect(key.getAttribute("aria-expanded")).toBe("false");
  });

  it("opens the notices over the card, which the keys behind leave", async () => {
    const card = await mount(
      running(3, {
        "binary_sensor.filter_change_due": { state: "on", attributes: { friendly_name: "Filter change due" } },
        "update.firmware": "on",
      })
    );
    button(card, "More, 2 notices").click();
    await card.updateComplete;
    expect(button(card, "Close").getAttribute("aria-expanded")).toBe("true");
    expect(card.shadowRoot.querySelector(".panel")?.hasAttribute("inert")).toBe(true);
    expect([...card.shadowRoot.querySelectorAll(".sheet li")].map((li) => li.textContent?.trim())).toEqual([
      "Filter change due",
      "Update available",
    ]);
    expect(card.shadowRoot.querySelector(".sheet .notice.maintenance")).not.toBeNull();
  });

  it("opens an entity's dialog from its notice", async () => {
    const card = await mount(running(3, { "binary_sensor.error_e2": "on" }));
    button(card, "More, 1 notice").click();
    await card.updateComplete;
    const opened = vi.fn();
    card.addEventListener("hass-more-info", (event) => opened((event as CustomEvent).detail));
    card.shadowRoot.querySelector<HTMLButtonElement>(".sheet .notice")?.click();
    expect(opened).toHaveBeenCalledWith({ entityId: id("binary_sensor.error_e2") });
  });

  it("says when nothing needs attention", async () => {
    const card = await mount(running(3));
    button(card, "More").click();
    await card.updateComplete;
    expect(text(card, ".sheet .empty")).toBe("Nothing needs attention");
  });

  it("closes with the key or with Escape, returning the focus to the key", async () => {
    const card = await mount(running(3));
    button(card, "More").click();
    await card.updateComplete;
    button(card, "Close").click();
    await card.updateComplete;
    expect(card.shadowRoot.querySelector(".sheet")).toBeNull();

    button(card, "More").click();
    await card.updateComplete;
    const escape = new KeyboardEvent("keydown", { key: "Escape", bubbles: true, composed: true });
    card.shadowRoot.querySelector(".sheet")?.dispatchEvent(escape);
    await card.updateComplete;
    await card.updateComplete;
    expect(card.shadowRoot.querySelector(".sheet")).toBeNull();
    expect(card.shadowRoot.activeElement).toBe(button(card, "More"));
    expect(card.shadowRoot.querySelector(".panel")?.hasAttribute("inert")).toBe(false);
  });

  it("lets Escape through while the notices are closed", async () => {
    const card = await mount(running(3));
    const passed = vi.fn();
    card.addEventListener("keydown", passed);
    button(card, "Speed 3").dispatchEvent(
      new KeyboardEvent("keydown", { key: "Escape", bubbles: true, composed: true })
    );
    expect(passed).toHaveBeenCalledOnce();
  });

  it("closes when the card moves to another device", async () => {
    const card = await mount(running(3));
    button(card, "More").click();
    await card.updateComplete;
    card.setConfig({ type: `custom:${CARD_TYPE}`, device: "device-2" });
    card.setConfig({ type: `custom:${CARD_TYPE}`, device: DEVICE });
    await card.updateComplete;
    expect(card.shadowRoot.querySelector(".sheet")).toBeNull();
  });
});

describe("the middle column", () => {
  it("toggles a switch in a slot, named by the settings", async () => {
    const hass = running(3, {
      "switch.fireplace_function": { state: "on", attributes: { friendly_name: "Fireplace" } },
    });
    const card = await mount(hass, { top: id("switch.fireplace_function"), top_name: "Fire" });
    const key = button(card, "Fire");
    expect(key.getAttribute("aria-pressed")).toBe("true");
    expect(key.classList.contains("switch")).toBe(true);
    key.click();
    expect(lastCall(hass)).toEqual(["switch", "toggle", { entity_id: id("switch.fireplace_function") }]);
  });

  it("shows a sensor's value in a slot and opens its dialog", async () => {
    const hass = running(3, {
      "sensor.co2": { state: "640", attributes: { friendly_name: "CO2", unit_of_measurement: "ppm" } },
    });
    const card = await mount(hass, { bottom: "sensor.co2", labels: true });
    const key = button(card, "CO2: 640 ppm");
    expect(key.querySelector(".label")?.textContent).toBe("CO2");
    const opened = vi.fn();
    card.addEventListener("hass-more-info", (event) => opened((event as CustomEvent).detail));
    key.click();
    expect(opened).toHaveBeenCalledWith({ entityId: "sensor.co2" });
  });

  it("disables a slot whose entity is gone or unavailable", async () => {
    const card = await mount(running(3, { "switch.sauna_function": "unavailable" }), {
      top: "sensor.removed",
      bottom: id("switch.sauna_function"),
    });
    expect(button(card, "sensor.removed").disabled).toBe(true);
    expect(card.shadowRoot.querySelectorAll(".cell button:disabled")).toHaveLength(2);
  });

  it("shows the available readings", async () => {
    const card = await mount(
      running(3, {
        "sensor.humidity": { state: "41", attributes: { friendly_name: "Humidity", unit_of_measurement: "%" } },
        "sensor.co2": "unavailable",
      }),
      { readouts: [{ entity: "sensor.humidity", name: "RH" }, { entity: "sensor.co2" }] }
    );
    expect(text(card, ".readouts")).toBe("RH 41 %");
  });

  it("is left out when it has nothing to show, and the card takes half the width", async () => {
    const full = await mount(running(3));
    expect(full.getGridOptions().min_columns).toBe(12);
    const half = await mount(running(3), { show_name: false, show_status: false });
    expect(half.shadowRoot.querySelector(".card.two-col")).not.toBeNull();
    expect(half.shadowRoot.querySelector(".center")).toBeNull();
    expect(half.getGridOptions()).toEqual({ columns: 12, min_columns: 6, rows: 6, min_rows: 5 });
    expect(half.getCardSize()).toBe(6);
  });

  it("draws the minimal style on request", async () => {
    const card = await mount(running(3), { style: "minimal" });
    expect(card.shadowRoot.querySelector(".panel.minimal")).not.toBeNull();
  });
});

describe("updates", () => {
  it("renders again for the device's entities, not for another entity", async () => {
    const hass = running(3);
    const card = await mount(hass);
    const render = vi.spyOn(card as unknown as { render(): unknown }, "render");

    card.hass = { ...hass, states: { ...hass.states, "light.kitchen": { state: "on", attributes: {} } } };
    await card.updateComplete;
    expect(render).not.toHaveBeenCalled();

    card.hass = { ...hass, states: { ...hass.states, [id("fan.fan")]: fan(4) } };
    await card.updateComplete;
    expect(render).toHaveBeenCalledOnce();
    expect(status(card)).toBe("Speed 4");

    card.hass = { ...card.hass, language: "sv" };
    await card.updateComplete;
    expect(status(card)).toBe("Hastighet 4");
  });

  it("renders again for a reading's entity", async () => {
    const hass = running(3, { "sensor.humidity": "41" });
    const card = await mount(hass, { readouts: [{ entity: "sensor.humidity" }] });
    card.hass = { ...hass, states: { ...hass.states, "sensor.humidity": { state: "42", attributes: {} } } };
    await card.updateComplete;
    expect(text(card, ".readouts dd")).toBe("42");
  });
});

describe("the card picker", () => {
  const Card = customElements.get(CARD_TYPE) as unknown as {
    getStubConfig(hass: HomeAssistant): Record<string, unknown>;
    getConfigElement(): Promise<HTMLElement>;
  };

  it("offers a new card for the first device, with its enabled fireplace and sauna in the middle", () => {
    const hass = running(3, { "switch.fireplace_function": "off" });
    expect(Card.getStubConfig(hass)).toEqual({
      type: `custom:${CARD_TYPE}`,
      device: DEVICE,
      top: id("switch.fireplace_function"),
    });
  });

  it("offers the card for the device of one of its entities", () => {
    const entry = window.customCards?.find(({ type }) => type === CARD_TYPE);
    expect(entry).toMatchObject({ name: "Airfi", preview: true });
    const hass = running(3, { "switch.sauna_function": "off" });
    expect(entry?.getEntitySuggestion?.(hass, id("fan.fan"))).toEqual({
      config: { type: `custom:${CARD_TYPE}`, device: DEVICE, bottom: id("switch.sauna_function") },
    });
    expect(entry?.getEntitySuggestion?.(hass, "light.kitchen")).toBeNull();
  });

  it("gives Home Assistant the card's editor", async () => {
    const editor = await Card.getConfigElement();
    expect(editor.localName).toBe(`${CARD_TYPE}-editor`);
  });
});
