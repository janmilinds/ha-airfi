import { describe, expect, it } from "vitest";

import { readoutConfigs } from "../src/config";

describe("readoutConfigs", () => {
  it("is empty without readings", () => {
    expect(readoutConfigs(undefined)).toEqual([]);
    expect(readoutConfigs([])).toEqual([]);
  });

  it("takes a bare entity ID, alone or in a list, and only the entity of a reading", () => {
    expect(readoutConfigs("sensor.co2")).toEqual([{ entity: "sensor.co2" }]);
    expect(readoutConfigs(["sensor.co2", { entity: "sensor.humidity", name: "RH" }])).toEqual([
      { entity: "sensor.co2" },
      { entity: "sensor.humidity" },
    ]);
  });

  it("drops a reading without an entity", () => {
    expect(readoutConfigs([null, 42, {}, { name: "No entity" }, { entity: 7 }, { entity: "sensor.co2" }])).toEqual([
      { entity: "sensor.co2" },
    ]);
  });
});
