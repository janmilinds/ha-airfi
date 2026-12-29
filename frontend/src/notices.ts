/** What the card reports as needing attention: the unit's faults, a stopped ventilation, a due filter change and a new firmware. */

import type { HassEntity } from "./hass";
import NOTICES from "./notices.json";
import ROLES from "./roles.json";

/** How serious a notice is, which sets its color. */
export type NoticeLevel = "fault" | "maintenance" | "update";

export type NoticeText =
  "ventilationStopped" | "fireRiskStop" | "freezeProtectionStop" | "fanProblem" | "updateAvailable";

/** One entry of notices.json, which the frontend rules describe. */
interface NoticeRule {
  entity: string[];
  state?: string;
  level: NoticeLevel;
  /** The card's own text, where the entity's name does not say what is wrong. */
  text?: NoticeText;
  /** The unit's error code, such as "E3", for the notices of its error sensors. */
  code?: string;
  /** The entities, or the stop causes, whose notice makes this one redundant. */
  causes?: string[];
  /** The card's text for each stop cause this notice also stands for. */
  stopCauses?: Record<string, NoticeText>;
}

export interface Notice extends NoticeRule {
  entityId: string;
  stateObj: HassEntity;
}

const RULES = NOTICES as NoticeRule[];

/** The sensor whose `stop_cause` attribute names why the fans stand. */
const RUNNING_KEY = ROLES.ventilationRunning.join(".");

/** The platform and translation key, such as "update.firmware", of every entity a notice comes from. */
export const NOTICE_ENTITY_KEYS: readonly string[] = RULES.map(({ entity }) => entity.join("."));

/**
 * The notices of the entities in the state that needs attention, on unless the list says otherwise, most serious first.
 *
 * One cause turns several of the unit's flags on, so a notice whose cause is already shown is left out. The unit can
 * hold the stop of an alarm that has ended until someone resets it, so an alarm the running sensor names as the cause
 * is shown also while its own sensor is off or disabled. The notice then opens the running sensor.
 */
export function activeNotices(
  states: Record<string, HassEntity | undefined>,
  entityIds: ReadonlyMap<string, string>
): Notice[] {
  const find = (key: string, state: string) => {
    const entityId = entityIds.get(key);
    const stateObj = entityId ? states[entityId] : undefined;
    return entityId && stateObj?.state === state ? { entityId, stateObj } : undefined;
  };
  const stopped = find(RUNNING_KEY, "off");
  const stopCause = String(stopped?.stateObj.attributes.stop_cause);
  const active = new Map<string, Notice>();
  for (const notice of RULES) {
    const own = find(notice.entity.join("."), notice.state ?? "on");
    const text = notice.stopCauses?.[stopCause];
    if (stopped && text && (!own || own.entityId === stopped.entityId)) {
      active.set(stopCause, { ...notice, ...stopped, text });
    } else if (own) {
      active.set(notice.entity[1], { ...notice, ...own });
    }
  }
  return [...active.values()].filter(({ causes }) => !causes?.some((cause) => active.has(cause)));
}
