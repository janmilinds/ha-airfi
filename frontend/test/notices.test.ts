import { describe, expect, it } from "vitest";

import { activeNotices } from "../src/notices";
import NOTICES from "../src/notices.json";
import { CARD_KEYS, id, makeHass, type StateSpec } from "./hass";

const entityIds = new Map(CARD_KEYS.map((key) => [key, id(key)]));

function notices(states: Record<string, StateSpec>) {
  return activeNotices(makeHass({ states }).states, entityIds);
}

/** The running sensor while a fan stands, for the given cause. */
function stopped(stopCause: string | null): StateSpec {
  return { state: "off", attributes: { stop_cause: stopCause } };
}

describe("activeNotices", () => {
  it("lists nothing while every entity is in its normal state", () => {
    expect(notices({ "binary_sensor.error_e3": "off", "binary_sensor.ventilation_running": "on" })).toEqual([]);
  });

  it("lists an entity that is on, with its level, code and entity", () => {
    const [notice, ...rest] = notices({ "binary_sensor.error_e3": "on" });
    expect(rest).toEqual([]);
    expect(notice).toMatchObject({ entityId: id("binary_sensor.error_e3"), level: "fault", code: "E3" });
    expect(notice.stateObj.state).toBe("on");
    expect(notice.text).toBeUndefined();
  });

  it("lists an entity by the state the list names, with the card's own text", () => {
    expect(notices({ "binary_sensor.ventilation_running": "off" })).toMatchObject([
      { level: "fault", text: "ventilationStopped" },
    ]);
  });

  it("takes neither unavailable nor unknown for a state that needs attention", () => {
    expect(
      notices({ "binary_sensor.ventilation_running": "unavailable", "binary_sensor.error_e2": "unknown" })
    ).toEqual([]);
  });

  it("leaves out an entity the device does not have", () => {
    const states = makeHass({ states: { "binary_sensor.error_e3": "on" } }).states;
    expect(activeNotices(states, new Map())).toEqual([]);
  });

  it("keeps the list's order, most serious first", () => {
    const listed = notices({
      "update.firmware": "on",
      "binary_sensor.filter_change_due": "on",
      "binary_sensor.error_e2": "on",
      "binary_sensor.fire_risk_alarm": "on",
    });
    expect(listed.map(({ level }) => level)).toEqual(["fault", "fault", "maintenance", "update"]);
    expect(listed[0].entityId).toBe(id("binary_sensor.fire_risk_alarm"));
    expect(listed[3]).toMatchObject({ text: "updateAvailable" });
  });

  it("leaves out a notice whose cause is shown", () => {
    const listed = notices({
      "binary_sensor.fire_risk_alarm": "on",
      "binary_sensor.emergency_stop": "on",
      "binary_sensor.error_e1": "on",
      "binary_sensor.error_e0": "on",
      "binary_sensor.ventilation_running": "off",
    });
    expect(listed.map(({ entityId }) => entityId)).toEqual([id("binary_sensor.fire_risk_alarm")]);
  });

  it("shows a fan fault only while no fan's own error says more", () => {
    expect(notices({ "binary_sensor.fan_fault": "on" }).map(({ code }) => code)).toEqual([undefined]);
    expect(
      notices({ "binary_sensor.fan_fault": "on", "binary_sensor.error_e4": "on" }).map(({ code }) => code)
    ).toEqual(["E4"]);
  });

  it.each([
    ["fire_risk_alarm", "fireRiskStop"],
    ["freezing_risk", "freezeProtectionStop"],
  ])("shows only the alarm the unit still holds the stop for after it has ended: %s", (cause, text) => {
    const listed = notices({
      "binary_sensor.fire_risk_alarm": "off",
      "binary_sensor.freezing_risk_alarm": "off",
      "binary_sensor.emergency_stop": "on",
      "binary_sensor.error_e1": "on",
      "binary_sensor.ventilation_running": stopped(cause),
    });
    expect(listed).toMatchObject([{ entityId: id("binary_sensor.ventilation_running"), level: "fault", text }]);
    expect(listed).toHaveLength(1);
  });

  it("shows an alarm by its own sensor while that is on", () => {
    const listed = notices({
      "binary_sensor.freezing_risk_alarm": "on",
      "binary_sensor.error_e5": "on",
      "binary_sensor.ventilation_running": stopped("freezing_risk"),
    });
    expect(listed.map(({ entityId }) => entityId)).toEqual([id("binary_sensor.freezing_risk_alarm")]);
    expect(listed[0].text).toBeUndefined();
  });

  it("lists an emergency stop beside a freezing risk alarm, as it can be a stop of its own", () => {
    const listed = notices({
      "binary_sensor.freezing_risk_alarm": "on",
      "binary_sensor.emergency_stop": "on",
      "binary_sensor.error_e1": "on",
      "binary_sensor.ventilation_running": stopped("freezing_risk"),
    });
    expect(listed.map(({ entityId }) => entityId)).toEqual([
      id("binary_sensor.freezing_risk_alarm"),
      id("binary_sensor.emergency_stop"),
    ]);
  });

  it("names the freeze protection where its own sensor is disabled", () => {
    const listed = notices({ "binary_sensor.ventilation_running": stopped("freezing_risk") });
    expect(listed.map(({ text }) => text)).toEqual(["freezeProtectionStop"]);
  });

  it("says that a fan has a problem when it stands without an error code", () => {
    const listed = notices({ "binary_sensor.ventilation_running": stopped("fan_problem") });
    expect(listed.map(({ text }) => text)).toEqual(["fanProblem"]);
  });

  it.each(["speed_0", null])("shows a stop with no fault behind it as a stopped ventilation: %s", (cause) => {
    const listed = notices({ "binary_sensor.ventilation_running": stopped(cause) });
    expect(listed.map(({ text }) => text)).toEqual(["ventilationStopped"]);
  });

  it("does not go by the cause once the fans run", () => {
    const running = { state: "on", attributes: { stop_cause: "fire_risk_alarm" } };
    expect(notices({ "binary_sensor.ventilation_running": running })).toEqual([]);
  });

  it("names only causes that are entities or stop causes in the list", () => {
    const keys = new Set(NOTICES.flatMap(({ entity: [, key], stopCauses = {} }) => [key, ...Object.keys(stopCauses)]));
    for (const { causes = [] } of NOTICES) {
      for (const cause of causes) expect(keys).toContain(cause);
    }
  });
});
