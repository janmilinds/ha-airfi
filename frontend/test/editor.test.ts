import { afterEach, describe, expect, it, vi } from "vitest";

import { CARD_TYPE, type AirfiPanelCardConfig } from "../src/config";
import { EDITOR_TYPE, loadHaForm, moveToDevice } from "../src/editor";
import type { HomeAssistant } from "../src/hass";
import { DEVICE, OTHER_DEVICE, id, makeHass } from "./hass";

const TYPE = `custom:${CARD_TYPE}`;

describe("moveToDevice", () => {
  const hass = makeHass({ extraKeys: ["sensor.co2", "sensor.humidity"] });
  // The other device lacks a CO2 sensor.
  delete hass.entities[id("sensor.co2", OTHER_DEVICE)];

  it("moves each slot and reading to its counterpart on the other device", () => {
    const config: AirfiPanelCardConfig = {
      type: TYPE,
      device: DEVICE,
      top: id("switch.fireplace_function"),
      top_name: "Fire",
      bottom: id("switch.sauna_function"),
      readouts: [{ entity: id("sensor.humidity") }],
    };
    expect(moveToDevice(hass, config, OTHER_DEVICE)).toEqual({
      type: TYPE,
      device: OTHER_DEVICE,
      top: id("switch.fireplace_function", OTHER_DEVICE),
      top_name: "Fire",
      bottom: id("switch.sauna_function", OTHER_DEVICE),
      readouts: [{ entity: id("sensor.humidity", OTHER_DEVICE) }],
    });
  });

  it("drops a slot, its name and a reading without a counterpart", () => {
    const config: AirfiPanelCardConfig = {
      type: TYPE,
      device: DEVICE,
      top: id("sensor.co2"),
      top_name: "CO2",
      readouts: [{ entity: id("sensor.co2") }],
    };
    expect(moveToDevice(hass, config, OTHER_DEVICE)).toEqual({ type: TYPE, device: OTHER_DEVICE, readouts: [] });
  });

  it("keeps an entity already on the device and drops another integration's", () => {
    const config: AirfiPanelCardConfig = {
      type: TYPE,
      device: DEVICE,
      top: id("switch.sauna_function", OTHER_DEVICE),
      bottom: "switch.kitchen_light",
    };
    expect(moveToDevice(hass, config, OTHER_DEVICE)).toEqual({
      type: TYPE,
      device: OTHER_DEVICE,
      top: id("switch.sauna_function", OTHER_DEVICE),
    });
  });
});

describe("moveToDevice with a carbon dioxide sensor", () => {
  it("moves it by its device class, as Home Assistant names it and it has no translation key", () => {
    const co2 = { state: "640", attributes: { device_class: "carbon_dioxide" } };
    const [here, there] = [id("sensor.co2"), id("sensor.co2", OTHER_DEVICE)];
    const other = id("sensor.unnamed", OTHER_DEVICE);
    const hass = makeHass({
      states: { [other]: { state: "1", attributes: {} }, "sensor.co2": co2, [there]: co2 },
      extraKeys: ["sensor.unnamed", "sensor.co2"],
    });
    for (const entityId of [here, there, other]) delete hass.entities[entityId]?.translation_key;
    const config: AirfiPanelCardConfig = { type: TYPE, device: DEVICE, top: here, top_name: "CO2" };
    expect(moveToDevice(hass, config, OTHER_DEVICE)).toEqual({ ...config, device: OTHER_DEVICE, top: there });
  });
});

describe("loadHaForm", () => {
  it("loads Home Assistant's form through the editor of one of its own cards", async () => {
    const getConfigElement = vi.fn(async () => {
      customElements.define("ha-form", class extends HTMLElement {});
    });
    customElements.define("hui-tile-card", class extends HTMLElement {});
    customElements.define(
      "hui-button-card",
      class extends HTMLElement {
        static getConfigElement = getConfigElement;
      }
    );
    await loadHaForm();
    expect(getConfigElement).toHaveBeenCalledOnce();
    await loadHaForm();
    expect(getConfigElement).toHaveBeenCalledOnce();
  });
});

interface Editor extends HTMLElement {
  hass?: HomeAssistant;
  setConfig(config: AirfiPanelCardConfig): void;
  updateComplete: Promise<boolean>;
  shadowRoot: ShadowRoot;
}

interface Form extends HTMLElement {
  data: Record<string, unknown>;
  schema: { name: string; selector: Record<string, { include_entities?: string[] }> }[];
  computeLabel(schema: { name: string }): string;
  computeHelper(schema: { name: string }): string | undefined;
}

async function editor(config: AirfiPanelCardConfig, hass: HomeAssistant | null = makeHass()) {
  const element = document.createElement(EDITOR_TYPE) as Editor;
  element.setConfig(config);
  if (hass) element.hass = hass;
  document.body.append(element);
  await element.updateComplete;
  return { element, form: element.shadowRoot.querySelector("ha-form") as Form | null };
}

describe("the editor", () => {
  afterEach(() => document.body.replaceChildren());

  it("renders nothing before Home Assistant hands it the state", async () => {
    expect((await editor({ type: TYPE }, null)).form).toBeNull();
  });

  it("shows the panel style by default and the device's entities in the slot pickers", async () => {
    const { form } = await editor({ type: TYPE, device: DEVICE });
    expect(form?.data.style).toBe("panel");
    const top = form?.schema.find(({ name }) => name === "top");
    expect(top?.selector.entity.include_entities).toContain(id("switch.sauna_function"));
    expect(top?.selector.entity.include_entities).not.toContain(id("switch.sauna_function", OTHER_DEVICE));
    expect(top?.selector.entity.include_entities).not.toContain(id("fan.fan"));
  });

  it("offers every entity of the integration before a device is chosen", async () => {
    const { form } = await editor({ type: TYPE });
    expect(form?.schema.find(({ name }) => name === "top")?.selector.entity.include_entities).toBeUndefined();
  });

  it("labels the fields in the user's language, with help where a field needs it", async () => {
    const { form } = await editor({ type: TYPE, device: DEVICE }, makeHass({ language: "fi" }));
    expect(form?.computeLabel({ name: "device" })).toBe("Airfi-laite");
    expect(form?.computeLabel({ name: "unknown_field" })).toBe("unknown_field");
    expect(form?.computeHelper({ name: "name" })).toBe("Jätä tyhjäksi, niin kortti näyttää laitteen nimen.");
    expect(form?.computeHelper({ name: "labels" })).toBeUndefined();
  });

  it("shows readings written as bare entity IDs like any other", async () => {
    const readouts = [id("sensor.boost_end")] as unknown as AirfiPanelCardConfig["readouts"];
    const { form } = await editor({ type: TYPE, device: DEVICE, readouts });
    expect(form?.data.readouts).toEqual([{ entity: id("sensor.boost_end") }]);
  });

  it("keeps the form as it is while other entities change, and follows a new language", async () => {
    const hass = makeHass();
    const { element, form } = await editor({ type: TYPE, device: DEVICE }, hass);
    const schema = form?.schema;
    element.hass = { ...hass, states: { ...hass.states, "light.kitchen": { state: "on", attributes: {} } } };
    await element.updateComplete;
    expect(form?.schema).toBe(schema);
    element.hass = { ...hass, language: "fi" };
    await element.updateComplete;
    expect(form?.schema).not.toBe(schema);
  });

  it("reports a change, moving the slots along when the device changes", async () => {
    const { element, form } = await editor({ type: TYPE, device: DEVICE, top: id("switch.sauna_function") });
    const changed = vi.fn();
    element.addEventListener("config-changed", (event) => changed((event as CustomEvent).detail.config));

    form?.dispatchEvent(
      new CustomEvent("value-changed", { detail: { value: { type: TYPE, device: DEVICE, labels: true } } })
    );
    expect(changed).toHaveBeenLastCalledWith({ type: TYPE, device: DEVICE, labels: true });

    form?.dispatchEvent(
      new CustomEvent("value-changed", {
        detail: { value: { type: TYPE, device: OTHER_DEVICE, top: id("switch.sauna_function") } },
      })
    );
    expect(changed).toHaveBeenLastCalledWith({
      type: TYPE,
      device: OTHER_DEVICE,
      top: id("switch.sauna_function", OTHER_DEVICE),
    });
  });
});
