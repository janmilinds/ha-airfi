import { afterEach, describe, expect, it, vi } from "vitest";

import "../src/airfi-home-panel-card";
import { CARD_TYPE } from "../src/config";
import type { HassEntity, HomeAssistant } from "../src/hass";
import { REPORT_TIMEOUT_MS, SEND_DELAY_MS } from "../src/pending";
import {
  DEVICE,
  DEVICE_NAME,
  OTHER_DEVICE,
  button,
  fan,
  id,
  makeHass,
  mount,
  text,
  type Card,
  type StateSpec,
} from "./hass";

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

function calls(hass: HomeAssistant): unknown[][] {
  return (hass.callService as ReturnType<typeof vi.fn>).mock.calls;
}

/** Fake the timers a chosen speed or boost waits on. */
function fakeTimers(): void {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
}

async function pass(card: Card, ms: number): Promise<void> {
  await vi.advanceTimersByTimeAsync(ms);
  await card.updateComplete;
}

async function press(card: Card, ...labels: string[]): Promise<void> {
  for (const label of labels) {
    button(card, label).click();
    await card.updateComplete;
  }
}

/** Home Assistant reports a new state of one of the device's entities. */
async function report(card: Card, key: string, state: HassEntity): Promise<void> {
  const hass = card.hass as HomeAssistant;
  card.hass = { ...hass, states: { ...hass.states, [id(key)]: state } };
  await card.updateComplete;
}

/** Leave every service call open until the test finishes it, in the order the calls were made. */
function openCalls(hass: HomeAssistant): { finish: () => void; fail: () => void }[] {
  const open: { finish: () => void; fail: () => void }[] = [];
  (hass.callService as ReturnType<typeof vi.fn>).mockImplementation(
    () =>
      new Promise<void>((resolve, reject) => {
        open.push({ finish: resolve, fail: () => reject(new Error("refused")) });
      })
  );
  return open;
}

const awayFan = { state: "off", attributes: { percentage: 0, percentage_step: 20, operating_mode: "away" } };
const turnOn = ["fan", "turn_on", { entity_id: id("fan.fan") }];
const turnOff = ["fan", "turn_off", { entity_id: id("fan.fan") }];
const setSpeed = (percentage: number) => ["fan", "set_percentage", { entity_id: id("fan.fan"), percentage }];
const selectBoost = (option: string) => ["select", "select_option", { entity_id: id("select.boost_timer"), option }];
const boost = (option: string) => ({ ...BOOST, state: option });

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

describe("before Home Assistant has set the card up", () => {
  it("asks for a device while it has no hass object or no settings", async () => {
    const withoutHass = document.createElement(CARD_TYPE) as Card;
    withoutHass.setConfig({ type: `custom:${CARD_TYPE}`, device: DEVICE });
    const withoutSettings = document.createElement(CARD_TYPE) as Card;
    const hass = running(3);
    withoutSettings.hass = hass;
    document.body.append(withoutHass, withoutSettings);
    await withoutHass.updateComplete;
    await withoutSettings.updateComplete;
    withoutSettings.hass = { ...hass };
    await withoutSettings.updateComplete;
    for (const card of [withoutHass, withoutSettings]) {
      expect(text(card, ".note")).toBe("Choose an Airfi device in the card settings");
    }
    expect(withoutSettings.getGridOptions().min_columns).toBe(12);

    withoutHass.hass = hass;
    withoutSettings.setConfig({ type: `custom:${CARD_TYPE}`, device: DEVICE });
    await withoutHass.updateComplete;
    await withoutSettings.updateComplete;
    for (const card of [withoutHass, withoutSettings]) expect(status(card)).toBe("Speed 3");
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

  it("steps one speed faster or slower, and sets the speed picked from the column", async () => {
    fakeTimers();
    for (const [label, percentage] of [
      ["Speed up", 80],
      ["Slow down", 40],
      ["Speed 5", 100],
    ] as const) {
      const hass = running(3);
      const card = await mount(hass);
      await press(card, label);
      await pass(card, SEND_DELAY_MS);
      expect(calls(hass), label).toEqual([setSpeed(percentage)]);
    }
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

describe("a series of key presses", () => {
  it("steps from the last press and sends one speed", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Speed up");
    expect(status(card)).toBe("Speed 4");
    await pass(card, SEND_DELAY_MS - 1);
    await press(card, "Speed up");
    expect(status(card)).toBe("Speed 5");
    expect(button(card, "Speed up").disabled).toBe(true);
    await pass(card, SEND_DELAY_MS - 1);
    expect(calls(hass)).toEqual([]);
    await pass(card, 1);
    expect(calls(hass)).toEqual([setSpeed(100)]);
  });

  it("keeps showing the chosen speed over an old reading, until the fan has reported it", async () => {
    fakeTimers();
    const hass = running(3);
    const open = openCalls(hass);
    const card = await mount(hass);
    await press(card, "Speed up", "Speed up");
    await report(card, "fan.fan", fan(3, { friendly_name: "before sending" }));
    expect(status(card)).toBe("Speed 5");
    await pass(card, SEND_DELAY_MS);
    await report(card, "fan.fan", fan(3, { friendly_name: "before the write" }));
    expect(status(card)).toBe("Speed 5");

    await report(card, "fan.fan", fan(5));
    open[0].finish();
    await pass(card, 0);
    await report(card, "fan.fan", fan(2));
    expect(status(card)).toBe("Speed 2");
    expect(vi.getTimerCount()).toBe(0);
  });

  it("follows the fan again when it reports the speed after the call has finished", async () => {
    fakeTimers();
    const card = await mount(running(3));
    await press(card, "Speed up");
    await pass(card, SEND_DELAY_MS);
    expect(status(card)).toBe("Speed 4");
    await report(card, "fan.fan", fan(4));
    await report(card, "fan.fan", fan(1));
    expect(status(card)).toBe("Speed 1");
  });

  it("keeps the later choice when an earlier call finishes or fails", async () => {
    fakeTimers();
    const hass = running(3);
    const open = openCalls(hass);
    const card = await mount(hass);
    await press(card, "Speed up");
    await pass(card, SEND_DELAY_MS);
    await report(card, "fan.fan", fan(4));
    await press(card, "Speed up");
    open[0].finish();
    await pass(card, SEND_DELAY_MS);
    expect(status(card)).toBe("Speed 5");
    await press(card, "Speed 1");
    open[1].fail();
    await pass(card, SEND_DELAY_MS);
    expect(status(card)).toBe("Speed 1");
    expect(calls(hass)).toEqual([setSpeed(80), setSpeed(100), setSpeed(20)]);
  });

  it("shows the fan's speed again when the call fails", async () => {
    fakeTimers();
    const hass = running(3);
    const open = openCalls(hass);
    const card = await mount(hass);
    await press(card, "Speed up");
    await pass(card, SEND_DELAY_MS);
    open[0].fail();
    await pass(card, 0);
    expect(status(card)).toBe("Speed 3");
    expect(vi.getTimerCount()).toBe(0);
  });

  it("shows the fan's speed again when the fan never reports the chosen one", async () => {
    fakeTimers();
    const card = await mount(running(3));
    await press(card, "Speed up");
    await pass(card, SEND_DELAY_MS + REPORT_TIMEOUT_MS - 1);
    expect(status(card)).toBe("Speed 4");
    await pass(card, 1);
    expect(status(card)).toBe("Speed 3");
  });

  it("sends the chosen speed when the view closes before the delay is over, and only once", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Speed up");
    card.remove();
    expect(calls(hass)).toEqual([setSpeed(80)]);
    await pass(card, SEND_DELAY_MS);
    document.body.append(card);
    card.remove();
    expect(calls(hass)).toHaveLength(1);
  });

  it("sends the chosen speed when the page is hidden before the delay is over", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Speed up");
    const visibility = vi.spyOn(document, "visibilityState", "get");
    document.dispatchEvent(new Event("visibilitychange"));
    expect(calls(hass)).toEqual([]);
    visibility.mockReturnValue("hidden");
    document.dispatchEvent(new Event("visibilitychange"));
    expect(calls(hass)).toEqual([setSpeed(80)]);
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toHaveLength(1);
    visibility.mockRestore();
  });

  it("does not send a speed or boost after a stop that came later, but does send one chosen during the stop", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Speed up", "Boost");
    const stoppedFan = { state: "off", attributes: { percentage: 0, percentage_step: 20, operating_mode: "stopped" } };
    await report(card, "fan.fan", stoppedFan);
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([]);
    await press(card, "Speed 2");
    await report(card, "fan.fan", { ...stoppedFan });
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([setSpeed(40)]);
  });

  it("keeps showing the chosen speed while a slow command is under way", async () => {
    fakeTimers();
    const hass = running(3);
    const open = openCalls(hass);
    const card = await mount(hass);
    await press(card, "Speed up");
    await pass(card, SEND_DELAY_MS + 2 * REPORT_TIMEOUT_MS);
    expect(status(card)).toBe("Speed 4");
    open[0].finish();
    await pass(card, REPORT_TIMEOUT_MS);
    expect(status(card)).toBe("Speed 3");
  });

  it("shows the fan's speed again also when another entity changes in the same update", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Speed up");
    await pass(card, SEND_DELAY_MS);
    vi.advanceTimersByTime(REPORT_TIMEOUT_MS);
    card.hass = { ...hass, states: { ...hass.states, "light.kitchen": { state: "on", attributes: {} } } };
    await card.updateComplete;
    expect(status(card)).toBe("Speed 3");
  });

  it("does not send the chosen speed to another device", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Speed up", "Boost");
    card.setConfig({ type: `custom:${CARD_TYPE}`, device: OTHER_DEVICE });
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([]);
  });

  it("does not show the chosen speed or boost over a stop or an unavailable unit", async () => {
    fakeTimers();
    const card = await mount(running(3));
    await press(card, "Speed up", "Boost");
    await report(card, "fan.fan", fan(3, { operating_mode: "stopped" }));
    expect(status(card)).toBe("Stopped");
    expect(card.shadowRoot.querySelector(".column.start .selected")).toBeNull();
    await report(card, "select.boost_timer", { state: "unavailable", attributes: BOOST.attributes });
    await report(card, "fan.fan", { state: "unavailable", attributes: {} });
    expect(status(card)).toBe("unavailable");
    expect(card.shadowRoot.querySelector(".selected")).toBeNull();
  });

  it("steps the boost from the last press and sends one time", async () => {
    fakeTimers();
    const hass = running(3, { "sensor.boost_end": "unknown" });
    const card = await mount(hass);
    await press(card, "Boost", "Boost", "Boost");
    expect(status(card)).toBe("Speed 3 · Boost 90 min");
    expect(button(card, "Boost for 90 minutes").getAttribute("aria-pressed")).toBe("true");
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([selectBoost("90")]);
    await report(card, "select.boost_timer", boost("90"));
    await report(card, "select.boost_timer", boost("0"));
    expect(status(card)).toBe("Speed 3");
  });

  it("shows the chosen boost time over the end of the one still running", async () => {
    fakeTimers();
    const end = new Date(Date.now() + 10 * 60_000).toISOString();
    const hass = running(3, { "select.boost_timer": boost("30"), "sensor.boost_end": end });
    const card = await mount(hass);
    expect(status(card)).toBe("Speed 3 · Boost 10 min");
    await press(card, "Boost");
    expect(status(card)).toBe("Speed 3 · Boost 60 min");
    await press(card, "Boost for 60 minutes");
    expect(status(card)).toBe("Speed 3");
  });

  it("shows no boost once one still starting is cancelled, until its end time is gone", async () => {
    fakeTimers();
    const hass = running(3, { "sensor.boost_end": "unknown" });
    const open = openCalls(hass);
    const card = await mount(hass);
    await press(card, "Boost for 30 minutes");
    await pass(card, SEND_DELAY_MS);
    await press(card, "Boost for 30 minutes");
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([selectBoost("30"), selectBoost("0")]);
    await report(card, "fan.fan", fan(3, { friendly_name: "before the write" }));

    await report(card, "select.boost_timer", boost("30"));
    await report(card, "sensor.boost_end", {
      state: new Date(Date.now() + 30 * 60_000).toISOString(),
      attributes: {},
    });
    open[0].finish();
    await report(card, "select.boost_timer", boost("0"));
    open[1].finish();
    await pass(card, 0);
    expect(status(card)).toBe("Speed 3");
    await report(card, "sensor.boost_end", { state: "unknown", attributes: {} });
    expect(status(card)).toBe("Speed 3");
    expect(vi.getTimerCount()).toBe(0);
  });

  it("shows the chosen boost time until the end time has followed the select", async () => {
    fakeTimers();
    const endIn = (minutes: number) => ({
      state: new Date(Date.now() + minutes * 60_000).toISOString(),
      attributes: {},
    });
    const card = await mount(running(3, { "select.boost_timer": boost("30"), "sensor.boost_end": endIn(29) }));
    await press(card, "Boost");
    await pass(card, SEND_DELAY_MS);
    await report(card, "select.boost_timer", boost("60"));
    expect(status(card)).toBe("Speed 3 · Boost 60 min");
    await report(card, "sensor.boost_end", endIn(59));
    expect(status(card)).toBe("Speed 3 · Boost 59 min");
  });
});

describe("away mode", () => {
  const away = () =>
    makeHass({
      states: {
        "fan.fan": awayFan,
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
    for (const label of ["Speed up", "Slow down", "Away"]) {
      const hass = away();
      const card = await mount(hass);
      await press(card, label);
      expect(calls(hass), label).toEqual([turnOn]);
    }
  });

  it("ignores the speed keys until the fan reports the speed it came back to", async () => {
    fakeTimers();
    const hass = away();
    openCalls(hass);
    const card = await mount(hass);
    await press(card, "Speed up", "Speed up", "Slow down");
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toHaveLength(1);
    expect(status(card)).toBe("Away");

    await report(card, "fan.fan", fan(3));
    await press(card, "Speed up");
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass).slice(1)).toEqual([setSpeed(80)]);
  });

  it("shows a speed picked in away mode at once, and the away key then goes back", async () => {
    fakeTimers();
    const hass = away();
    const card = await mount(hass);
    await press(card, "Speed 4");
    expect(status(card)).toBe("Speed 4");
    expect(button(card, "Away").getAttribute("aria-pressed")).toBe("false");
    await press(card, "Away");
    expect(status(card)).toBe("Away");
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([setSpeed(80), turnOff]);
  });

  it("turns the fan off with the away key while it runs", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Away");
    expect(status(card)).toBe("Away");
    expect(card.shadowRoot.querySelector(".column.start .selected")).toBeNull();
    expect(calls(hass)).toEqual([]);
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([turnOff]);
    await report(card, "fan.fan", awayFan);
    await report(card, "fan.fan", fan(2));
    expect(status(card)).toBe("Speed 2");
  });

  it("cancels a mistaken press with a second one before the unit changes", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Away", "Away");
    expect(status(card)).toBe("Speed 3");
    expect(button(card, "Away").getAttribute("aria-pressed")).toBe("false");
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([turnOn]);
  });

  it("keeps a speed chosen just before a mistaken press", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Speed up", "Away");
    await report(card, "fan.fan", fan(4));
    await press(card, "Away");
    expect(status(card)).toBe("Speed 4");
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([setSpeed(80), turnOn]);
  });

  it("turns the fan on again with a second press while away mode is still on its way", async () => {
    fakeTimers();
    const hass = running(3);
    const open = openCalls(hass);
    const card = await mount(hass);
    await press(card, "Away");
    await pass(card, SEND_DELAY_MS);
    await press(card, "Away");
    expect(calls(hass)).toEqual([turnOff, turnOn]);
    await report(card, "fan.fan", awayFan);
    expect(button(card, "Away").getAttribute("aria-pressed")).toBe("false");
    open[0].finish();
    await report(card, "fan.fan", fan(3));
    open[1].finish();
    await pass(card, 0);
    expect(status(card)).toBe("Speed 3");
    expect(vi.getTimerCount()).toBe(0);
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
    fakeTimers();
    for (const [option, next] of [
      ["60", "90"],
      ["120", "0"],
    ]) {
      const hass = running(3, { "select.boost_timer": boost(option) });
      const card = await mount(hass);
      await press(card, "Boost");
      await pass(card, SEND_DELAY_MS);
      expect(calls(hass)).toEqual([selectBoost(next)]);
    }
  });

  it("starts a time from the column, and ends it when picked again", async () => {
    fakeTimers();
    for (const [label, option] of [
      ["Boost for 30 minutes", "30"],
      ["Boost for 60 minutes", "0"],
    ]) {
      const hass = running(3, { "select.boost_timer": boost("60") });
      const card = await mount(hass);
      expect(button(card, "Boost for 60 minutes").getAttribute("aria-pressed")).toBe("true");
      await press(card, label);
      await pass(card, SEND_DELAY_MS);
      expect(calls(hass)).toEqual([selectBoost(option)]);
    }
  });

  it("says so and disables the keys on a unit without boost", async () => {
    const card = await mount(makeHass({ states: { "fan.fan": fan(3) } }));
    expect(text(card, ".panel > .note")).toBe("This device does not support boost");
    expect(button(card, "Boost").disabled).toBe(true);
    expect(button(card, "Boost for 120 minutes").disabled).toBe(true);
  });
});

describe("a boost timer removed from Home Assistant", () => {
  function withoutBoost(hass: HomeAssistant): HomeAssistant {
    const { [id("select.boost_timer")]: _removed, ...entities } = hass.entities;
    return { ...hass, entities };
  }

  it("leaves the panel's boost times in the column, disabled", async () => {
    const card = await mount(withoutBoost(running(3)));
    const times = [...card.shadowRoot.querySelectorAll<HTMLButtonElement>(".column.end button")];
    expect(times.map((key) => key.getAttribute("aria-label"))).toEqual([
      "Boost for 120 minutes",
      "Boost for 90 minutes",
      "Boost for 60 minutes",
      "Boost for 30 minutes",
    ]);
    expect(times.every((key) => key.disabled)).toBe(true);
  });

  it("drops a boost time chosen just before", async () => {
    fakeTimers();
    const hass = running(3);
    const card = await mount(hass);
    await press(card, "Boost");
    card.hass = withoutBoost(hass);
    await pass(card, SEND_DELAY_MS);
    expect(calls(hass)).toEqual([]);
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

  it("keeps the name from the settings for a slot whose entity is gone", async () => {
    const card = await mount(running(3), { top: "sensor.removed", top_name: "Attic" });
    expect(button(card, "Attic").disabled).toBe(true);
  });

  it("toggles an entity of another domain that the YAML settings put in a slot", async () => {
    const hass = running(3, { "light.kitchen": { state: "off", attributes: { friendly_name: "Kitchen" } } });
    const card = await mount(hass, { top: "light.kitchen" });
    const key = button(card, "Kitchen");
    expect(key.classList.contains("switch")).toBe(false);
    key.click();
    expect(lastCall(hass)).toEqual(["light", "toggle", { entity_id: "light.kitchen" }]);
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

  it("does not render again for an entity of the device that is not on the card", async () => {
    const hass = makeHass({ states: { "fan.fan": fan(3), "sensor.humidity": "41" }, extraKeys: ["sensor.humidity"] });
    const card = await mount(hass);
    const render = vi.spyOn(card as unknown as { render(): unknown }, "render");
    card.hass = { ...hass, states: { ...hass.states, [id("sensor.humidity")]: { state: "42", attributes: {} } } };
    await card.updateComplete;
    expect(render).not.toHaveBeenCalled();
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
