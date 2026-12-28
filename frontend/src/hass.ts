/** The parts of Home Assistant's frontend objects this card reads. */

export interface HassEntity {
  state: string;
  attributes: Record<string, unknown>;
}

export interface HassEntityRegistryEntry {
  entity_id: string;
  device_id?: string;
  platform?: string;
  translation_key?: string;
  /** Only an icon the user chose; the integration's own is not here. */
  icon?: string;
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
  /** Read only for its identity: a renamed device replaces it, and the names the card shows change with it. */
  devices: Record<string, unknown>;
  language: string;
  locale: unknown;
  callService(domain: string, service: string, data?: Record<string, unknown>): Promise<unknown>;
  formatEntityState(stateObj: HassEntity): string;
  formatEntityName(stateObj: HassEntity, name: EntityNameConfig): string;
}

export interface LovelaceCardConfig {
  type: string;
  [key: string]: unknown;
}
