/** A Home Assistant frontend object for the tests: one Airfi device with every entity the card looks for. */

import { vi } from "vitest";

import { CARD_TYPE, DOMAIN, type AirfiPanelCardConfig } from "../src/config";
import type { EntityNameConfig, HassEntity, HassEntityRegistryEntry, HomeAssistant } from "../src/hass";
import { NOTICE_ENTITY_KEYS } from "../src/notices";
import ROLES from "../src/roles.json";

export const DEVICE = "device-1";
export const OTHER_DEVICE = "device-2";
export const DEVICE_NAME = "Airfi Home";

/** The entity ID of a platform and translation key on the test device, such as "fan.airfi_fan". */
export function id(key: string, device = DEVICE): string {
  const [platform, translationKey] = key.split(".");
  return `${platform}.airfi_${device === DEVICE ? "" : "other_"}${translationKey}`;
}

/** Every entity the card drives, reads or shows a notice for, on the device. */
export const CARD_KEYS = [
  ...new Set([...Object.values(ROLES).map((entity) => entity.join(".")), ...NOTICE_ENTITY_KEYS]),
];

function registry(device: string, keys: string[]): Record<string, HassEntityRegistryEntry> {
  return Object.fromEntries(
    keys.map((key) => {
      const [, translationKey] = key.split(".");
      const entityId = id(key, device);
      return [entityId, { entity_id: entityId, device_id: device, platform: DOMAIN, translation_key: translationKey }];
    })
  );
}

export type StateSpec = string | HassEntity;

/** A running fan at the given step of five, as the fan entity reports it. */
export function fan(speed: number, attributes: Record<string, unknown> = {}): HassEntity {
  return {
    state: "on",
    attributes: { percentage: speed * 20, percentage_step: 20, operating_mode: "normal", ...attributes },
  };
}

export interface HassOptions {
  /** States by platform and translation key of the device's entities, such as "fan.fan", and by entity ID otherwise. */
  states?: Record<string, StateSpec>;
  /** Extra registry keys on the device beyond the card's own, such as "sensor.co2". */
  extraKeys?: string[];
  language?: string;
}

/** The test device's registry and the given states, with services recorded instead of called. */
export function makeHass({ states = {}, extraKeys = [], language = "en" }: HassOptions = {}): HomeAssistant & {
  callService: ReturnType<typeof vi.fn>;
} {
  const keys = [...CARD_KEYS, ...extraKeys];
  return {
    states: Object.fromEntries(
      Object.entries(states).map(([key, spec]) => [
        keys.includes(key) ? id(key) : key,
        typeof spec === "string" ? { state: spec, attributes: {} } : spec,
      ])
    ),
    entities: { ...registry(DEVICE, keys), ...registry(OTHER_DEVICE, keys) },
    devices: {},
    language,
    locale: {},
    callService: vi.fn(async () => undefined),
    formatEntityState: (stateObj: HassEntity) => {
      const unit = stateObj.attributes.unit_of_measurement;
      return unit ? `${stateObj.state} ${String(unit)}` : stateObj.state;
    },
    formatEntityName: (stateObj: HassEntity, name: EntityNameConfig) => {
      const part = (p: EntityNameConfig): string => {
        if (typeof p === "string") return p;
        if (Array.isArray(p)) return p.map(part).filter(Boolean).join(" ");
        if (p.type === "device") return DEVICE_NAME;
        if (p.type === "entity") return String(stateObj.attributes.friendly_name ?? "");
        return p.text ?? "";
      };
      return part(name);
    },
  };
}

/** The card element as the tests reach it: what Home Assistant calls, and its rendered shadow root. */
export interface Card extends HTMLElement {
  hass?: HomeAssistant;
  setConfig(config: AirfiPanelCardConfig): void;
  getCardSize(): number;
  getGridOptions(): { columns: number; min_columns: number; rows: number; min_rows: number };
  updateComplete: Promise<boolean>;
  shadowRoot: ShadowRoot;
}

/** The card for the test device on the page, rendered. */
export async function mount(hass: HomeAssistant, config: Partial<AirfiPanelCardConfig> = {}): Promise<Card> {
  const card = document.createElement(CARD_TYPE) as Card;
  card.setConfig({ type: `custom:${CARD_TYPE}`, device: DEVICE, ...config });
  card.hass = hass;
  document.body.append(card);
  await card.updateComplete;
  return card;
}

/** The button whose accessible name is the given text. */
export function button(card: Card, label: string): HTMLButtonElement {
  const found = card.shadowRoot.querySelector<HTMLButtonElement>(`button[aria-label="${label}"]`);
  if (!found) throw new Error(`No button labelled "${label}"`);
  return found;
}

export function text(card: Card, selector: string): string | undefined {
  return card.shadowRoot.querySelector(selector)?.textContent?.replace(/\s+/g, " ").trim();
}
