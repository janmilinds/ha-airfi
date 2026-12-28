/** The integration's entities on a device, found by platform and translation key. */

import { DOMAIN } from "./config";
import type { HassEntityRegistryEntry, HomeAssistant } from "./hass";
import { NOTICE_ENTITY_KEYS } from "./notices";
import ROLES from "./roles.json";

/** Entities the card drives or reads. */
export type Role = keyof typeof ROLES;

/** The platform and translation key, such as "fan.fan", of every entity with a role on the card or a notice. */
export const CARD_ENTITY_KEYS: ReadonlySet<string> = new Set([
  ...Object.values(ROLES).map((entity) => entity.join(".")),
  ...NOTICE_ENTITY_KEYS,
]);

/** Entity IDs by platform and translation key. */
export type EntityIds = ReadonlyMap<string, string>;

export function entityDomain(entityId: string): string {
  return entityId.split(".")[0];
}

export function entityKey(entry: HassEntityRegistryEntry): string {
  return `${entityDomain(entry.entity_id)}.${entry.translation_key}`;
}

export function deviceEntries(hass: HomeAssistant, device: string): HassEntityRegistryEntry[] {
  return Object.values(hass.entities).filter(
    (entry): entry is HassEntityRegistryEntry => entry?.device_id === device && entry.platform === DOMAIN
  );
}

/** The device's entities that have a role on the card or a notice. */
export function findEntities(hass: HomeAssistant, device: string | undefined): EntityIds {
  const entries = device ? deviceEntries(hass, device) : [];
  return new Map(
    entries.map((entry) => [entityKey(entry), entry.entity_id] as const).filter(([key]) => CARD_ENTITY_KEYS.has(key))
  );
}

export function roleId(ids: EntityIds, role: Role): string | undefined {
  return ids.get(ROLES[role].join("."));
}
