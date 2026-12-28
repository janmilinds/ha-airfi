import { LitElement, html, nothing, type PropertyValues, type TemplateResult } from "lit";

import {
  CARD_TYPE,
  DEFAULT_ENTITY_NAME,
  DOMAIN,
  SLOTS,
  readoutConfigs,
  type AirfiPanelCardConfig,
  type ReadoutConfig,
  type Slot,
} from "./config";
import { EDITOR_TYPE, loadHaForm } from "./editor";
import type { EntityNameConfig, HassEntity, HomeAssistant } from "./hass";
import ICONS from "./icons.json";
import { NOTICE_ENTITY_KEYS, activeNotices, type Notice } from "./notices";
import { PendingValue } from "./pending";
import ROLES from "./roles.json";
import { strings } from "./strings";
import { cardStyles } from "./styles";

const BOOST_OFF = "0";

/** How far a new boost's end time can be from its option: the unit reports whole minutes, the sensor evens them out. */
const BOOST_END_TOLERANCE_MS = 120_000;

/** What the unit's own panel shows, for keys whose entity cannot say: an unavailable fan, a unit without boost. */
const PANEL_SPEED_COUNT = 5;
const PANEL_BOOST_OPTIONS = [BOOST_OFF, "30", "60", "90", "120"];

const NO_STATE = new Set(["unavailable", "unknown"]);

/** Entities the card drives or reads, found on the device by their platform and translation key. */
type Role = keyof typeof ROLES;
const CARD_ENTITY_KEYS = new Set([...Object.values(ROLES).map((entity) => entity.join(".")), ...NOTICE_ENTITY_KEYS]);

/**
 * The card's icons for sensors that differ too little by their own, by translation key.
 *
 * A turned one is drawn a quarter turn clockwise, so that its arrow points down or up instead of right or left.
 */
const CARD_ICONS: Record<string, { icon: string; turned?: boolean } | undefined> = ICONS;

/** What a key requests of the fan: a speed step, away mode, or to turn on at the speed the unit then reports. */
type FanTarget = number | "away" | "on";

/** Entity IDs by platform and translation key, such as "fan.fan". */
type EntityIds = ReadonlyMap<string, string>;

function roleId(ids: EntityIds, role: Role): string | undefined {
  return ids.get(ROLES[role].join("."));
}

/**
 * The entity's name as the settings chose it, or its own name when that comes out empty.
 *
 * An emptied name picker stores "", and a name of parts the entity lacks, such as an area, formats to "".
 */
function entityLabel(hass: HomeAssistant, stateObj: HassEntity, name: EntityNameConfig | undefined): string {
  return (name && hass.formatEntityName(stateObj, name)) || hass.formatEntityName(stateObj, DEFAULT_ENTITY_NAME);
}

/** The entity's icon: the one the user chose, else the card's own for it, else the integration's. */
function entityIcon(hass: HomeAssistant, entityId: string, stateObj: HassEntity | undefined): TemplateResult {
  const entry = hass.entities[entityId];
  const chosen = entry?.icon || stateObj?.attributes.icon;
  const own = !chosen && entry?.platform === DOMAIN ? CARD_ICONS[`${entry.translation_key}`] : undefined;
  return html`<ha-state-icon
    class=${own?.turned ? "turned" : nothing}
    .hass=${hass}
    .stateObj=${stateObj}
    .icon=${own?.icon}
  ></ha-state-icon>`;
}

/** Minutes as "45 min", "2 h" or "1 h 25 min"; the symbols are the same in every language of the card. */
function duration(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return [hours && `${hours} h`, rest && `${rest} min`].filter(Boolean).join(" ");
}

/** The entities on the device that have a role on the card or a notice, in one pass over the entity registry. */
function findEntities(hass: HomeAssistant, device: string | undefined): EntityIds {
  const ids = new Map<string, string>();
  if (!device) return ids;
  for (const entry of Object.values(hass.entities)) {
    if (entry?.device_id !== device || entry.platform !== DOMAIN) continue;
    const key = `${entry.entity_id.split(".")[0]}.${entry.translation_key}`;
    if (CARD_ENTITY_KEYS.has(key)) ids.set(key, entry.entity_id);
  }
  return ids;
}

/** A new card for the device puts the fireplace and sauna switches in the middle column when those are enabled. */
function newCardConfig(hass: HomeAssistant, device: string | undefined): AirfiPanelCardConfig {
  const ids = findEntities(hass, device);
  const enabled = (role: Role) => {
    const id = roleId(ids, role);
    return id && hass.states[id] ? id : undefined;
  };
  const top = enabled("fireplace");
  const bottom = enabled("sauna");
  return {
    type: `custom:${CARD_TYPE}`,
    device,
    ...(top ? { top } : {}),
    ...(bottom ? { bottom } : {}),
  };
}

/** The card for the device of the integration's entity, offered when the card picker searches by entity. */
function entitySuggestion(hass: HomeAssistant, entityId: string): { config: AirfiPanelCardConfig } | null {
  const entry = hass.entities[entityId];
  return entry?.platform === DOMAIN && entry.device_id ? { config: newCardConfig(hass, entry.device_id) } : null;
}

class AirfiPanelCard extends LitElement {
  static styles = cardStyles;

  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _menuOpen: { state: true },
  };

  hass?: HomeAssistant;
  private _config?: AirfiPanelCardConfig;
  private _menuOpen = false;
  private _ticker?: number;
  private _wasStopped = false;
  private _entityIds: EntityIds = new Map();
  private _entityIdsFrom?: { entities: HomeAssistant["entities"]; device?: string };
  private readonly _fanTarget = new PendingValue<FanTarget>(
    this,
    (target) => this._sendFanTarget(target),
    (target) => {
      if (target === "away") return this._reportedAway;
      return target === "on" ? this._state("fan")?.state === "on" : this._reportedSpeed === target;
    }
  );
  private readonly _boostTarget = new PendingValue<string>(
    this,
    (option) => this._call("select_option", "boost", { option }),
    (option) => this._state("boost")?.state === option && this._boostEndFits(option)
  );

  static async getConfigElement(): Promise<HTMLElement> {
    await loadHaForm();
    return document.createElement(EDITOR_TYPE);
  }

  static getStubConfig(hass: HomeAssistant): AirfiPanelCardConfig {
    const device = Object.values(hass.entities).find((e) => e?.platform === DOMAIN && e.device_id)?.device_id;
    return newCardConfig(hass, device);
  }

  setConfig(config: AirfiPanelCardConfig): void {
    for (const slot of SLOTS) {
      if (config[slot] && typeof config[slot] !== "string") {
        throw new Error(`${slot} must be an entity ID, such as switch.fireplace_function`);
      }
    }
    if (config.device !== this._config?.device) {
      this._menuOpen = false;
      this._fanTarget.drop();
      this._boostTarget.drop();
    }
    this._config = { ...config, readouts: readoutConfigs(config.readouts) };
  }

  getCardSize(): number {
    return 6;
  }

  /**
   * With the middle column the card takes the section's full width; without it, half is enough.
   *
   * Every two readings beyond the first two need a row more, or the keys below them would leave the card where the name
   * and the status take two lines each. Names under the keys need one more, as they wrap as well.
   */
  getGridOptions() {
    const forReadings = Math.ceil(Math.max(0, this._readoutConfigs.length - 2) / 2);
    const forLabels = this._config?.labels ? 1 : 0;
    const minRows = 5 + forReadings + forLabels;
    return { columns: 12, min_columns: this._hasMiddle ? 12 : 6, rows: Math.max(6, minRows), min_rows: minRows };
  }

  /**
   * Render again only for a change the card shows.
   *
   * `hass` is replaced on every state change in Home Assistant, which is far more often than this device changes.
   */
  protected shouldUpdate(changed: PropertyValues): boolean {
    const old = changed.get("hass") as HomeAssistant | undefined;
    const hass = this.hass;
    if (changed.size !== 1 || !old || !hass) return true;
    if (
      old.entities !== hass.entities ||
      old.devices !== hass.devices ||
      old.language !== hass.language ||
      old.locale !== hass.locale ||
      old.formatEntityState !== hass.formatEntityState ||
      old.formatEntityName !== hass.formatEntityName
    ) {
      return true;
    }
    const watched = [
      ...this._ids.values(),
      this._config?.top,
      this._config?.bottom,
      ...this._readoutConfigs.map((readout) => readout.entity),
    ];
    return watched.some((id) => id !== undefined && old.states[id] !== hass.states[id]);
  }

  /** A speed or boost chosen before the fans stopped must not follow the stop and start them again. */
  protected willUpdate(): void {
    const stopped = this._stopped;
    if (stopped && !this._wasStopped) {
      this._fanTarget.drop();
      this._boostTarget.drop();
    }
    this._wasStopped = stopped;
  }

  connectedCallback(): void {
    super.connectedCallback();
    this._syncTicker();
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this._ticker);
    this._ticker = undefined;
  }

  protected updated(): void {
    this._syncTicker();
  }

  /**
   * Count a running boost down on screen between the unit's whole-minute updates; idle otherwise.
   *
   * A card that has left the page still updates when a chosen value gives way, and must not start counting again.
   */
  private _syncTicker(): void {
    const running = this.isConnected && this._boostEndsAt() !== null;
    if (running && this._ticker === undefined) {
      this._ticker = window.setInterval(() => this.requestUpdate(), 30_000);
    } else if (!running && this._ticker !== undefined) {
      window.clearInterval(this._ticker);
      this._ticker = undefined;
    }
  }

  private get _t() {
    return strings(this.hass?.language);
  }

  /** The device's entities, looked up again only when the entity registry or the device changes. */
  private get _ids(): EntityIds {
    const hass = this.hass;
    if (!hass) return new Map();
    const device = this._config?.device;
    if (this._entityIdsFrom?.entities !== hass.entities || this._entityIdsFrom.device !== device) {
      this._entityIds = findEntities(hass, device);
      this._entityIdsFrom = { entities: hass.entities, device };
    }
    return this._entityIds;
  }

  /** The entity's state, unless it has none or is unavailable. */
  private _available(entityId: string | undefined): HassEntity | undefined {
    const stateObj = entityId ? this.hass?.states[entityId] : undefined;
    return stateObj && stateObj.state !== "unavailable" ? stateObj : undefined;
  }

  private _state(role: Role): HassEntity | undefined {
    return this._available(roleId(this._ids, role));
  }

  /** The entity's state also while it is unavailable. */
  private _anyState(role: Role): HassEntity | undefined {
    const id = roleId(this._ids, role);
    return id ? this.hass?.states[id] : undefined;
  }

  private _isOn(role: Role): boolean {
    return this._state(role)?.state === "on";
  }

  /**
   * Whether the fans stand, which the fan entity's state does not show.
   *
   * The fan's operating mode shows speed 0 and the unit's emergency stop. The emergency stop alarm and the running
   * sensor show the other stops; the running sensor is also off while the unit reports a fault in one fan and runs the
   * other at the set speed.
   */
  private get _stopped(): boolean {
    const oneFanFault = this._isOn("supplyFanFault") !== this._isOn("extractFanFault");
    return (
      this._state("fan")?.attributes.operating_mode === "stopped" ||
      this._isOn("emergencyStop") ||
      (this._state("ventilationRunning")?.state === "off" && !oneFanFault)
    );
  }

  /** Whether the unit holds the fans stopped, which no speed releases: its emergency stop, hardwired or by command. */
  private get _held(): boolean {
    return this._isOn("emergencyStop");
  }

  private get _reportedAway(): boolean {
    return this._state("fan")?.attributes.operating_mode === "away";
  }

  /** Away mode as last chosen on the card until the fan has it, otherwise as the fan reports it. */
  private get _away(): boolean {
    if (this._stopped || !this._state("fan")) return false;
    const target = this._fanTarget.value;
    return target === undefined ? this._reportedAway : target === "away";
  }

  private get _speedCount(): number {
    const step = Number(this._state("fan")?.attributes.percentage_step);
    return step ? Math.round(100 / step) : PANEL_SPEED_COUNT;
  }

  /**
   * The speed step the fan reports, also while a fault or the emergency stop holds the fans, or null in away mode,
   * after a stop by speed 0 or without a speed.
   */
  private get _reportedSpeed(): number | null {
    const fan = this._state("fan");
    const percentage = Number(fan?.attributes.percentage);
    const step = Number(fan?.attributes.percentage_step);
    if (fan?.state !== "on" || !percentage || !step) return null;
    return Math.max(1, Math.round(percentage / step));
  }

  /** The speed step last chosen on the card until the fan has it, otherwise the one the fan reports. */
  private get _speedSetting(): number | null {
    const target = this._fanTarget.value;
    if (target === "away") return null;
    return typeof target === "number" && this._state("fan") ? target : this._reportedSpeed;
  }

  /** The speed step the fan runs at, or null in away mode, with the fans stopped or without a speed. */
  private get _speed(): number | null {
    return this._stopped ? null : this._speedSetting;
  }

  /** The boost select's options, 0 (off) first; the select keeps them while it is unavailable. */
  private get _boostOptions(): string[] {
    const options = this._anyState("boost")?.attributes.options;
    return Array.isArray(options) ? options.map(String) : PANEL_BOOST_OPTIONS;
  }

  /** The option last chosen on the card until the select has it, otherwise the one the select reports. */
  private get _boostOption(): string {
    const boost = this._state("boost");
    return boost ? (this._boostTarget.value ?? boost.state) : BOOST_OFF;
  }

  private _boostEndsAt(): number | null {
    const end = this._state("boostEnd");
    const time = end ? Date.parse(end.state) : NaN;
    return Number.isNaN(time) ? null : time;
  }

  /** Whether the end time belongs to the option: the new states of the select and the end time arrive one by one. */
  private _boostEndFits(option: string): boolean {
    const endsAt = this._boostEndsAt();
    return endsAt === null || Math.abs(endsAt - Date.now() - Number(option) * 60_000) <= BOOST_END_TOLERANCE_MS;
  }

  /**
   * Minutes left in a running boost: from the end time when it is known, otherwise from the selected option, whose
   * end time a boost just chosen on the card does not have yet.
   */
  private get _boostLeft(): number {
    const endsAt = this._boostTarget.value === undefined ? this._boostEndsAt() : null;
    if (endsAt !== null) return Math.max(0, Math.ceil((endsAt - Date.now()) / 60_000));
    return Number(this._boostOption) || 0;
  }

  /**
   * The entity's state as shown beside its icon, and as spoken.
   *
   * The end of a boost shows as the time left, as in the status line, and a missing state as a dash that is spoken in
   * words: a date and the words are too long there. The end time of a boost that is over, or just turned off on the
   * card, counts as missing.
   */
  private _shortState(hass: HomeAssistant, entityId: string, stateObj: HassEntity): { shown: string; spoken: string } {
    const state = hass.formatEntityState(stateObj);
    if (entityId === roleId(this._ids, "boostEnd") && stateObj.state !== "unavailable") {
      const left = this._boostLeft;
      if (left > 0) return { shown: duration(left), spoken: duration(left) };
      return { shown: "–", spoken: hass.formatEntityState({ ...stateObj, state: "unknown" }) };
    }
    return { shown: NO_STATE.has(stateObj.state) ? "–" : state, spoken: state };
  }

  private async _call(service: string, role: Role, data: Record<string, unknown> = {}): Promise<void> {
    const entityId = roleId(this._ids, role);
    if (!this.hass || !entityId) return;
    await this.hass.callService(ROLES[role][0], service, { entity_id: entityId, ...data });
  }

  private _sendFanTarget(target: FanTarget): Promise<void> {
    if (target === "on") return this._call("turn_on", "fan");
    if (target === "away") return this._call("turn_off", "fan");
    return this._call("set_percentage", "fan", { percentage: Math.round((target * 100) / this._speedCount) });
  }

  /**
   * One step faster or slower; from away mode or a stop by speed 0, either key turns the fan on, at the speed the
   * unit had before away mode or at the fan's default speed after a stop. Until the fan reports that speed, there is
   * nothing to step from, and further presses do nothing.
   *
   * The target is clamped here rather than left to `decrease_speed`, which turns the fan off below the lowest speed.
   */
  private _step(delta: 1 | -1): void {
    const speed = this._speedSetting;
    if (speed !== null) this._fanTarget.choose(Math.min(this._speedCount, Math.max(1, speed + delta)));
    else if (this._fanTarget.value !== "on") this._fanTarget.chooseNow("on");
  }

  /**
   * The opposite of what the card shows; the key is disabled while the card shows the fans stopped, for any cause.
   *
   * Only away mode waits for the delay: a second press within it cancels a mistaken one before the unit changes. A
   * speed still waiting is sent first, as it is the speed the unit returns to.
   */
  private _toggleAway(): void {
    if (this._away) {
      this._fanTarget.chooseNow("on");
      return;
    }
    if (typeof this._fanTarget.value === "number") this._fanTarget.flush();
    this._fanTarget.choose("away");
  }

  /** The panel's boost key: the next longer time, and off after the longest. */
  private _cycleBoost(): void {
    const options = this._boostOptions;
    const index = Math.max(0, options.indexOf(this._boostOption));
    this._boostTarget.choose(options[(index + 1) % options.length]);
  }

  /**
   * The fan while it is unavailable or unknown, as then the card cannot tell what the unit does or supports.
   *
   * The unit is then usually out of reach, and every other entity of it is unavailable as well.
   */
  private get _fanWithoutState(): HassEntity | undefined {
    const fan = this._anyState("fan");
    return fan && NO_STATE.has(fan.state) ? fan : undefined;
  }

  /** The fan's state in Home Assistant's words, with the badge its tile card puts on an unavailable entity. */
  private _noState(fan: HassEntity): TemplateResult {
    return html`${
      fan.state === "unavailable"
        ? html`<span class="unavailable"><ha-icon .icon=${"mdi:exclamation-thick"}></ha-icon></span>`
        : nothing
    }${this.hass?.formatEntityState(fan)}`;
  }

  private _status(faultCode: string | undefined): TemplateResult | string {
    const t = this._t;
    const fanWithoutState = this._fanWithoutState;
    if (fanWithoutState) return this._noState(fanWithoutState);
    if (this._stopped) return html`<ha-icon .icon=${"mdi:fan-alert"}></ha-icon>${t.stopped}`;
    if (faultCode) return html`<ha-icon .icon=${"mdi:alert-circle"}></ha-icon>${t.fault(faultCode)}`;
    const speed = this._speed;
    const parts = [speed !== null ? t.speed(speed) : this._away || this._reportedAway ? t.away : ""];
    if (this._isOn("fireplace")) parts.push(t.fireplace);
    if (this._isOn("sauna")) parts.push(t.sauna);
    const left = this._boostLeft;
    if (left > 0) parts.push(t.boostLeft(left));
    return parts.filter(Boolean).join(" · ");
  }

  private _key(
    action: () => void,
    icon: string | TemplateResult,
    label: string,
    options: { cls?: string; on?: boolean; pressed?: boolean; disabled?: boolean; value?: string; spoken?: string } = {}
  ): TemplateResult {
    return html`<button
      type="button"
      class="key ${options.cls ?? ""} ${options.on ? "on" : ""}"
      aria-label=${options.spoken ?? label}
      aria-pressed=${options.pressed === undefined ? nothing : String(options.pressed)}
      ?disabled=${options.disabled}
      @click=${action}
    >
      <span class="main">
        <span class="icon">${typeof icon === "string" ? html`<ha-icon .icon=${icon}></ha-icon>` : icon}</span>
        ${options.value === undefined ? nothing : html`<span class="value">${options.value}</span>`}
      </span>
      ${this._config?.labels ? html`<span class="label">${label}</span>` : nothing}
    </button>`;
  }

  /** An upright group of buttons with one selected, like the panel's LED rows. */
  private _segment<T>(
    values: readonly T[],
    selected: T | null,
    groupLabel: string,
    label: (value: T) => string,
    content: (value: T) => TemplateResult | string,
    pick: (value: T) => void,
    disabled: boolean
  ): TemplateResult {
    return html`<div class="vseg ${disabled ? "dim" : ""}" role="group" aria-label=${groupLabel}>
      ${values.map(
        (value) =>
          html`<button
            type="button"
            class=${value === selected ? "selected" : ""}
            aria-pressed=${String(value === selected)}
            aria-label=${label(value)}
            ?disabled=${disabled}
            @click=${() => pick(value)}
          >
            <span class="pip">${content(value)}</span>
          </button>`
      )}
    </div>`;
  }

  /** The device's name, as shown in the middle unless the card settings give another. */
  private get _deviceName(): string {
    const fan = this._anyState("fan");
    return (fan && this.hass?.formatEntityName(fan, { type: "device" })) || "Airfi";
  }

  private _openMoreInfo(entityId: string): void {
    this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
  }

  /** The unit's error code of the most serious fault while the fans run, which the status line shows instead of the status. */
  private _faultCode(notices: Notice[]): string | undefined {
    if (this._stopped) return undefined;
    return notices.find(({ level, code }) => level === "fault" && code)?.code;
  }

  private _noticeRow({ entityId, stateObj, level, text: ownText }: Notice): TemplateResult {
    const text = ownText ? this._t[ownText] : this.hass && entityLabel(this.hass, stateObj, undefined);
    return html`<li>
      <button type="button" class="notice ${level}" @click=${() => this._openMoreInfo(entityId)}>
        <ha-state-icon .hass=${this.hass} .stateObj=${stateObj}></ha-state-icon>
        <span class="text">${text}</span>
        <ha-icon class="go" .icon=${"mdi:chevron-right"}></ha-icon>
      </button>
    </li>`;
  }

  private _closeMenu(): void {
    this._menuOpen = false;
    void this.updateComplete.then(() => this.renderRoot.querySelector<HTMLElement>(".menu-key")?.focus());
  }

  /** Escape closes the notices wherever the focus is on the card, also on the corner key, and goes no further. */
  private _onKeydown(event: KeyboardEvent): void {
    if (event.key !== "Escape" || !this._menuOpen) return;
    event.stopPropagation();
    this._closeMenu();
  }

  /** The key in the top corner, with a dot in the color of the most serious notice. */
  private _menuKey(notices: Notice[]): TemplateResult {
    const t = this._t;
    const open = this._menuOpen;
    const label = open ? t.close : notices.length ? t.moreWith(notices.length) : t.more;
    return html`<button
      type="button"
      class="menu-key"
      aria-expanded=${String(open)}
      aria-controls=${open ? "sheet" : nothing}
      aria-label=${label}
      title=${label}
      @click=${() => (open ? this._closeMenu() : (this._menuOpen = true))}
    >
      <ha-icon .icon=${open ? "mdi:close" : "mdi:dots-vertical"}></ha-icon>
      ${!open && notices.length ? html`<span class="badge ${notices[0].level}"></span>` : nothing}
    </button>`;
  }

  /** What the corner key opens over the card: the notices. */
  private _sheet(notices: Notice[]): TemplateResult | typeof nothing {
    if (!this._menuOpen) return nothing;
    const t = this._t;
    const fanWithoutState = this._fanWithoutState;
    return html`<section id="sheet" class="sheet" aria-labelledby="sheet-title">
      <h2 id="sheet-title">${t.noticesTitle}</h2>
      ${
        notices.length
          ? html`<ul class="list">
              ${notices.map((notice) => this._noticeRow(notice))}
            </ul>`
          : html`<p class="empty">
              ${
                fanWithoutState
                  ? this._noState(fanWithoutState)
                  : html`<ha-icon .icon=${"mdi:check-circle-outline"}></ha-icon>${t.noNotices}`
              }
            </p>`
      }
    </section>`;
  }

  /**
   * The entity chosen for a middle-column slot, named as the card settings chose, by default the entity's own name.
   *
   * A switch toggles; a sensor shows its value and opens its more-info dialog.
   */
  private _slotKey(slot: Slot): TemplateResult | typeof nothing {
    const entityId = this._config?.[slot];
    const hass = this.hass;
    if (!entityId || !hass) return nothing;
    const stateObj = hass.states[entityId];
    const name = this._config?.[`${slot}_name`];
    const label = stateObj ? entityLabel(hass, stateObj, name) : typeof name === "string" && name ? name : entityId;
    const icon = entityIcon(hass, entityId, stateObj);
    const [domain] = entityId.split(".");
    if (domain === "sensor") {
      const state = stateObj && this._shortState(hass, entityId, stateObj);
      return this._key(() => this._openMoreInfo(entityId), icon, label, {
        disabled: !stateObj,
        value: state?.shown,
        spoken: state && `${label}: ${state.spoken}`,
      });
    }
    const on = stateObj?.state === "on";
    return this._key(() => void hass.callService(domain, "toggle", { entity_id: entityId }), icon, label, {
      cls: domain === "switch" ? "switch" : undefined,
      on,
      pressed: on,
      disabled: !this._available(entityId),
    });
  }

  private get _readoutConfigs(): ReadoutConfig[] {
    return this._config?.readouts ?? [];
  }

  /** The readings chosen for the middle whose entity is available. */
  private get _readouts(): [string, HassEntity][] {
    return this._readoutConfigs.flatMap(({ entity }): [string, HassEntity][] => {
      const stateObj = this._available(entity);
      return stateObj ? [[entity, stateObj]] : [];
    });
  }

  /** Whether the middle column has anything to show: a slot key, the name, the status or a readout. */
  private get _hasMiddle(): boolean {
    return (
      Boolean(this._config?.top || this._config?.bottom) ||
      this._config?.show_name !== false ||
      this._config?.show_status !== false ||
      this._readouts.length > 0
    );
  }

  /** An entity's icon and state; its name is only spoken and in the tooltip, and pressing it opens its dialog. */
  private _reading(hass: HomeAssistant, entityId: string, stateObj: HassEntity): TemplateResult {
    const name = entityLabel(hass, stateObj, undefined);
    const { shown, spoken } = this._shortState(hass, entityId, stateObj);
    return html`<li>
      <button
        type="button"
        class="reading"
        aria-label=${`${name}: ${spoken}`}
        title=${name}
        @click=${() => this._openMoreInfo(entityId)}
      >
        ${entityIcon(hass, entityId, stateObj)}<span class="state">${shown}</span>
      </button>
    </li>`;
  }

  private _center(hass: HomeAssistant, faultCode: string | undefined): TemplateResult {
    const readouts = this._readouts;
    const alert = !this._fanWithoutState && (this._stopped || faultCode);
    return html`<div class="center">
      ${
        this._config?.show_name !== false
          ? html`<span class="name">${this._config?.name || this._deviceName}</span>`
          : nothing
      }
      ${
        this._config?.show_status !== false
          ? html`<span class="status ${alert ? "alert" : ""}">${this._status(faultCode)}</span>`
          : nothing
      }
      ${
        readouts.length
          ? html`<ul class="readouts">
              ${readouts.map(([entityId, stateObj]) => this._reading(hass, entityId, stateObj))}
            </ul>`
          : nothing
      }
    </div>`;
  }

  protected render(): TemplateResult {
    const t = this._t;
    if (!this.hass || !this._config?.device || !roleId(this._ids, "fan")) {
      const text = this.hass && this._config?.device ? t.noFan : t.noDevice;
      return html`<ha-card><div class="card note">${text}</div></ha-card>`;
    }
    const fan = this._state("fan");
    const speed = this._speed;
    const speedSetting = this._speedSetting;
    const speedCount = this._speedCount;
    const away = this._away;
    const boostSupported = this._state("boost") !== undefined;
    const boostOption = this._boostOption;
    const boostTimes = this._boostOptions.filter((option) => option !== BOOST_OFF).reverse();
    const speeds = Array.from({ length: speedCount }, (_, i) => speedCount - i);
    const middle = this._hasMiddle;
    const notices = activeNotices(this.hass.states, this._ids);
    const fanWithoutState = this._fanWithoutState;
    const note = fanWithoutState
      ? this._config.show_status === false
        ? this._noState(fanWithoutState)
        : undefined
      : boostSupported
        ? undefined
        : t.noBoost;
    const panelClasses = [
      "panel",
      this._config.style === "minimal" ? "minimal" : "",
      note ? "compact" : "",
      note && fanWithoutState ? "state-note" : "",
    ];

    return html`<ha-card>
      <div class="card ${middle ? "" : "two-col"}" @keydown=${this._onKeydown}>
        <div class=${panelClasses.filter(Boolean).join(" ")} ?inert=${this._menuOpen}>
          <div class="cell start">
            ${this._key(() => this._step(1), "mdi:fan-chevron-up", t.faster, {
              spoken: t.fasterSpoken,
              disabled: !fan || this._held || speedSetting === speedCount,
            })}
          </div>
          ${middle ? html`<div class="cell">${this._slotKey("top")}</div>` : nothing}
          <div class="cell end">
            ${this._key(() => this._toggleAway(), "mdi:home-export-outline", t.away, {
              on: away,
              pressed: away,
              disabled: !fan || this._stopped,
            })}
          </div>

          <div class="column start">
            ${this._segment(speeds, speed, t.speedGroup, t.speed, String, (n) => this._fanTarget.choose(n), !fan || this._held)}
          </div>
          ${middle ? this._center(this.hass, this._faultCode(notices)) : nothing}
          <div class="column end">
            ${this._segment(
              boostTimes,
              boostOption,
              t.boost,
              (m) => t.boostMinutes(Number(m)),
              (m) => html`${m}<small>min</small>`,
              (m) => this._boostTarget.choose(boostOption === m ? BOOST_OFF : m),
              !boostSupported || this._stopped
            )}
          </div>

          <div class="cell start">
            ${this._key(() => this._step(-1), "mdi:fan-chevron-down", t.slower, {
              spoken: t.slowerSpoken,
              disabled: !fan || this._held || speedSetting === 1,
            })}
          </div>
          ${middle ? html`<div class="cell">${this._slotKey("bottom")}</div>` : nothing}
          <div class="cell end">
            ${this._key(() => this._cycleBoost(), "mdi:fan-plus", t.boost, {
              on: Number(boostOption) > 0,
              disabled: !boostSupported || this._stopped,
            })}
          </div>
          ${note ? html`<div class="note"><span>${note}</span></div>` : nothing}
        </div>
        ${this._menuKey(notices)} ${this._sheet(notices)}
      </div>
    </ha-card>`;
  }
}

customElements.define(CARD_TYPE, AirfiPanelCard);

declare global {
  interface Window {
    customCards?: {
      type: string;
      name: string;
      description: string;
      preview?: boolean;
      getEntitySuggestion?: typeof entitySuggestion;
    }[];
  }
}

window.customCards = window.customCards ?? [];
window.customCards.push({
  type: CARD_TYPE,
  name: "Airfi",
  /** Read when the card picker opens: Home Assistant sets the page's language only after this module has loaded. */
  get description() {
    return strings(document.documentElement.lang).cardDescription;
  },
  preview: true,
  getEntitySuggestion: entitySuggestion,
});
