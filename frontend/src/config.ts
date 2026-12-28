/** The card's settings and the constants the card and its editor share. */

import type { EntityNameConfig, LovelaceCardConfig } from "./hass";

export const DOMAIN = "airfi_home";
export const CARD_TYPE = "airfi-home-panel-card";

/** What a middle-column slot may hold: a switch it turns on and off, or a sensor whose value it shows. */
export const SLOT_DOMAINS = ["switch", "sensor"];

/** What the middle can show as a reading. */
export const READOUT_DOMAINS = ["sensor", "number"];

/** The card's look: the unit's panel with visible keys, or keys without shapes like Home Assistant's tile cards. */
export const STYLES = ["panel", "minimal"] as const;
export type Style = (typeof STYLES)[number];

export type Slot = "top" | "bottom";
export const SLOTS: readonly Slot[] = ["top", "bottom"];

export interface AirfiPanelCardConfig extends LovelaceCardConfig {
  device?: string;
  name?: string;
  style?: Style;
  top?: string;
  top_name?: EntityNameConfig;
  bottom?: string;
  bottom_name?: EntityNameConfig;
  labels?: boolean;
  show_name?: boolean;
  show_status?: boolean;
  readouts?: ReadoutConfig[];
}

export interface ReadoutConfig {
  entity: string;
}

/** How the card names a slot the settings leave unnamed; the name picker shows it as the default. */
export const DEFAULT_ENTITY_NAME: EntityNameConfig = { type: "entity" };

/**
 * The readings in the settings, dropping any without an entity; YAML may list a bare entity ID.
 *
 * Only the entity is taken: settings saved while a reading could have a name still give one.
 */
export function readoutConfigs(value: unknown): ReadoutConfig[] {
  const items: unknown[] = Array.isArray(value) ? value : value === undefined ? [] : [value];
  return items.flatMap((item): ReadoutConfig[] => {
    if (typeof item === "string") return [{ entity: item }];
    const readout = item as Partial<ReadoutConfig> | null;
    return typeof readout?.entity === "string" ? [{ entity: readout.entity }] : [];
  });
}
