/** What the card reports as needing attention: the unit's faults, a stopped ventilation, a due filter change and a new firmware. */

import type { HassEntity } from "./hass";
import NOTICES from "./notices.json";

/** How serious a notice is, which sets its color. */
export type NoticeLevel = "fault" | "maintenance" | "update";

export type NoticeText = "ventilationStopped" | "updateAvailable";

export interface Notice {
  entityId: string;
  stateObj: HassEntity;
  level: NoticeLevel;
  /** The card's own text, where the entity's name does not say what is wrong. */
  text?: NoticeText;
  /** The unit's error code, such as "E3", for the notices of its error sensors. */
  code?: string;
}

/** The platform and translation key, such as "update.firmware", of every entity a notice comes from. */
export const NOTICE_ENTITY_KEYS: readonly string[] = NOTICES.map(({ entity }) => entity.join("."));

/**
 * The notices of the entities in the state that needs attention, on unless the list says otherwise, most serious first.
 *
 * One cause turns several of the unit's flags on, so a notice whose cause is already shown is left out.
 */
export function activeNotices(
  states: Record<string, HassEntity | undefined>,
  entityIds: ReadonlyMap<string, string>,
): Notice[] {
  const active = NOTICES.flatMap((notice) => {
    const entityId = entityIds.get(notice.entity.join("."));
    const stateObj = entityId ? states[entityId] : undefined;
    return entityId && stateObj?.state === (notice.state ?? "on") ? [{ ...notice, entityId, stateObj }] : [];
  });
  const keys = new Set(active.map(({ entity: [, key] }) => key));
  return active
    .filter(({ causes }) => !causes?.some((cause) => keys.has(cause)))
    .map(({ entity: [, key], entityId, stateObj, level, text }) => ({
      entityId,
      stateObj,
      level: level as NoticeLevel,
      text: text as NoticeText | undefined,
      code: /^error_(e\d+)$/.exec(key)?.[1].toUpperCase(),
    }));
}
