/** The parts of Home Assistant's frontend objects this card reads. */

export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

export interface HassEntityRegistryEntry {
  entity_id: string;
  device_id?: string;
  platform?: string;
  translation_key?: string;
}

export interface HassDevice {
  id: string;
  name?: string | null;
  name_by_user?: string | null;
}

/** What the entity name selector stores: free text, or the parts the name is built from. */
export type EntityNameConfig = string | EntityNamePart | EntityNamePart[];

/** One part of an entity's display name, as Home Assistant builds it. */
export interface EntityNamePart {
  type: "entity" | "device" | "area" | "floor" | "text";
  text?: string;
}

export interface HomeAssistant {
  states: Record<string, HassEntity | undefined>;
  entities: Record<string, HassEntityRegistryEntry | undefined>;
  devices: Record<string, HassDevice | undefined>;
  language: string;
  themes?: { darkMode?: boolean };
  callService(domain: string, service: string, data?: Record<string, unknown>): Promise<unknown>;
  formatEntityState?(stateObj: HassEntity): string;
  formatEntityName?(stateObj: HassEntity, name?: EntityNameConfig): string;
}

export interface LovelaceCardConfig {
  type: string;
  [key: string]: unknown;
}
