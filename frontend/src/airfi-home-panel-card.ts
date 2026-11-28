import { LitElement, html, nothing, type PropertyValues, type TemplateResult } from "lit";

import type { EntityNameConfig, HassEntity, HomeAssistant, LovelaceCardConfig } from "./hass";
import ROLES from "./roles.json";
import { CENTER_ITEMS, type CenterItem, strings } from "./strings";
import { cardStyles } from "./styles";

const DOMAIN = "airfi_home";
const CARD_TYPE = "airfi-home-panel-card";
const BOOST_OFF = "0";

/** What the unit's own panel shows, for keys whose entity cannot say: an unavailable fan, a unit without boost. */
const PANEL_SPEED_COUNT = 5;
const PANEL_BOOST_OPTIONS = [BOOST_OFF, "30", "60", "90", "120"];

/** Entities the card drives or reads, found on the device by their platform and translation key. */
type Role = keyof typeof ROLES;
type RoleIds = Partial<Record<Role, string>>;
const ROLE_BY_KEY = new Map(Object.entries(ROLES).map(([role, [domain, key]]) => [`${domain}.${key}`, role as Role]));

/** What a middle-column slot may hold: a switch it turns on and off, or a sensor whose value it shows. */
const SLOT_DOMAINS = ["switch", "sensor"];

/** What the middle can show as a reading. */
const READOUT_DOMAINS = ["sensor", "number"];

/** Colours a slot key takes when it holds the integration's own fireplace or sauna switch. */
const SLOT_TONES: Record<string, string> = { [ROLES.fireplace[1]]: "fireplace", [ROLES.sauna[1]]: "sauna" };

type Slot = "top" | "bottom";

interface AirfiPanelCardConfig extends LovelaceCardConfig {
  device?: string;
  name?: string;
  top?: string;
  top_name?: EntityNameConfig;
  bottom?: string;
  bottom_name?: EntityNameConfig;
  labels?: boolean;
  center?: CenterItem[];
  readouts?: ReadoutConfig[];
}

interface ReadoutConfig {
  entity: string;
  name?: EntityNameConfig;
}

const DEFAULT_CENTER: CenterItem[] = ["name", "status"];

/** How the card names a slot or a reading the settings leave unnamed; the name picker shows it as the default. */
const DEFAULT_ENTITY_NAME: EntityNameConfig = { type: "entity" };
const NAME_SELECTOR = { entity_name: { default_name: DEFAULT_ENTITY_NAME } };

/** The name to show; a name picker emptied by removing its parts stores "", which means the default. */
function nameOrDefault(name: EntityNameConfig | undefined): EntityNameConfig {
  return name || DEFAULT_ENTITY_NAME;
}

/** The readings in the settings, dropping any without an entity; YAML may list a bare entity ID. */
function readoutConfigs(value: unknown): ReadoutConfig[] {
  const items: unknown[] = Array.isArray(value) ? value : value === undefined ? [] : [value];
  return items.flatMap((item): ReadoutConfig[] => {
    if (typeof item === "string") return [{ entity: item }];
    const readout = item as Partial<ReadoutConfig> | null;
    return typeof readout?.entity === "string" ? [readout as ReadoutConfig] : [];
  });
}

/** The entity of each role on the device, in one pass over the entity registry. */
function findRoles(hass: HomeAssistant, device: string | undefined): RoleIds {
  const ids: RoleIds = {};
  if (!device) return ids;
  for (const entry of Object.values(hass.entities)) {
    if (entry?.device_id !== device || entry.platform !== DOMAIN) continue;
    const role = ROLE_BY_KEY.get(`${entry.entity_id.split(".")[0]}.${entry.translation_key}`);
    if (role) ids[role] = entry.entity_id;
  }
  return ids;
}

class AirfiPanelCard extends LitElement {
  static styles = cardStyles;

  static properties = {
    hass: { attribute: false },
    _config: { state: true },
  };

  hass?: HomeAssistant;
  private _config?: AirfiPanelCardConfig & { center: CenterItem[] };
  private _ticker?: number;
  private _roleIds: RoleIds = {};
  private _roleIdsFrom?: { entities: HomeAssistant["entities"]; device?: string };

  static getConfigForm() {
    const t = strings(document.documentElement.lang);
    const helpers: Record<string, string> = { top: t.editor.slotHelper, name: t.editor.nameHelper };
    return {
      schema: [
        { name: "device", required: true, selector: { device: { filter: { integration: DOMAIN } } } },
        { name: "name", selector: { text: {} } },
        { name: "top", selector: { entity: { filter: { integration: DOMAIN, domain: SLOT_DOMAINS } } } },
        { name: "top_name", selector: NAME_SELECTOR, context: { entity: "top" } },
        { name: "bottom", selector: { entity: { filter: { integration: DOMAIN, domain: SLOT_DOMAINS } } } },
        { name: "bottom_name", selector: NAME_SELECTOR, context: { entity: "bottom" } },
        { name: "labels", selector: { boolean: {} } },
        {
          name: "center",
          selector: {
            select: {
              multiple: true,
              mode: "list",
              options: CENTER_ITEMS.map((item) => ({ value: item, label: t.center[item] })),
            },
          },
        },
        {
          name: "readouts",
          selector: {
            object: {
              multiple: true,
              label_field: "entity",
              fields: {
                entity: {
                  label: t.editor.readoutEntity,
                  required: true,
                  selector: { entity: { filter: { integration: DOMAIN, domain: READOUT_DOMAINS } } },
                },
                name: { label: t.editor.readoutName, selector: NAME_SELECTOR },
              },
            },
          },
        },
      ],
      computeLabel: (schema: { name: string }) =>
        (t.editor as Record<string, string>)[schema.name] ?? schema.name,
      computeHelper: (schema: { name: string }) => helpers[schema.name],
    };
  }

  /** A new card puts the fireplace and sauna switches in the middle column when those entities are enabled. */
  static getStubConfig(hass: HomeAssistant): AirfiPanelCardConfig {
    const device = Object.values(hass.entities).find((e) => e?.platform === DOMAIN && e.device_id)?.device_id;
    const ids = findRoles(hass, device);
    const enabled = (role: Role) => {
      const id = ids[role];
      return id && hass.states[id] ? id : undefined;
    };
    const top = enabled("fireplace");
    const bottom = enabled("sauna");
    return {
      type: `custom:${CARD_TYPE}`,
      device,
      ...(top ? { top } : {}),
      ...(bottom ? { bottom } : {}),
      center: DEFAULT_CENTER,
    };
  }

  setConfig(config: AirfiPanelCardConfig): void {
    this._config = { center: DEFAULT_CENTER, ...config, readouts: readoutConfigs(config.readouts) };
  }

  getCardSize(): number {
    return 6;
  }

  /** With the middle column the card takes the section's full width; without it, half is enough. */
  getGridOptions() {
    return { columns: 12, min_columns: this._hasMiddle ? 12 : 6, rows: 6, min_rows: 5 };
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
      ...Object.values(this._ids),
      this._config?.top,
      this._config?.bottom,
      ...(this._config?.readouts ?? []).map((readout) => readout.entity),
    ];
    return watched.some((id) => id !== undefined && old.states[id] !== hass.states[id]);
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

  /** Count a running boost down on screen between the unit's whole-minute updates; idle otherwise. */
  private _syncTicker(): void {
    const running = this._boostEndsAt() !== null;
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

  /** The device's entities by role, looked up again only when the entity registry or the device changes. */
  private get _ids(): RoleIds {
    const hass = this.hass;
    if (!hass) return {};
    const device = this._config?.device;
    if (this._roleIdsFrom?.entities !== hass.entities || this._roleIdsFrom.device !== device) {
      this._roleIds = findRoles(hass, device);
      this._roleIdsFrom = { entities: hass.entities, device };
    }
    return this._roleIds;
  }

  /** The entity's state, unless it has none or is unavailable. */
  private _available(entityId: string | undefined): HassEntity | undefined {
    const stateObj = entityId ? this.hass?.states[entityId] : undefined;
    return stateObj && stateObj.state !== "unavailable" ? stateObj : undefined;
  }

  private _state(role: Role): HassEntity | undefined {
    return this._available(this._ids[role]);
  }

  private _isOn(role: Role): boolean {
    return this._state(role)?.state === "on";
  }

  private get _away(): boolean {
    return this._state("fan")?.state === "off";
  }

  private get _speedCount(): number {
    const step = Number(this._state("fan")?.attributes.percentage_step);
    return step ? Math.round(100 / step) : PANEL_SPEED_COUNT;
  }

  /** The speed step the fan runs at, or null in away mode or while the fan cannot say. */
  private get _speed(): number | null {
    const fan = this._state("fan");
    const percentage = Number(fan?.attributes.percentage);
    const step = Number(fan?.attributes.percentage_step);
    if (fan?.state !== "on" || !percentage || !step) return null;
    return Math.max(1, Math.round(percentage / step));
  }

  /** The boost select's options, 0 (off) first; the select keeps them while it is unavailable. */
  private get _boostOptions(): string[] {
    const id = this._ids.boost;
    const options = id ? this.hass?.states[id]?.attributes.options : undefined;
    return Array.isArray(options) ? options.map(String) : PANEL_BOOST_OPTIONS;
  }

  private get _boostOption(): string {
    return this._state("boost")?.state ?? BOOST_OFF;
  }

  private _boostEndsAt(): number | null {
    const end = this._state("boostEnd");
    const time = end ? Date.parse(end.state) : NaN;
    return Number.isNaN(time) ? null : time;
  }

  /** Minutes left in a running boost: from the end time when it is known, otherwise from the selected option. */
  private get _boostLeft(): number {
    const endsAt = this._boostEndsAt();
    if (endsAt !== null) return Math.max(0, Math.ceil((endsAt - Date.now()) / 60_000));
    return Number(this._boostOption) || 0;
  }

  private _call(service: string, role: Role, data: Record<string, unknown> = {}): void {
    const entityId = this._ids[role];
    if (!this.hass || !entityId) return;
    void this.hass.callService(ROLES[role][0], service, { entity_id: entityId, ...data });
  }

  private _setSpeed(speed: number): void {
    this._call("set_percentage", "fan", { percentage: Math.round((speed * 100) / this._speedCount) });
  }

  /**
   * One step faster or slower; from away mode, either key returns to at-home mode.
   *
   * The target is clamped here rather than left to `decrease_speed`, which turns the fan off below the lowest speed.
   */
  private _step(delta: 1 | -1): void {
    const speed = this._speed;
    if (speed === null) this._call("turn_on", "fan");
    else this._setSpeed(Math.min(this._speedCount, Math.max(1, speed + delta)));
  }

  private _setBoost(option: string): void {
    this._call("select_option", "boost", { option });
  }

  /** The panel's boost key: the next longer time, and off after the longest. */
  private _cycleBoost(): void {
    const options = this._boostOptions;
    const index = Math.max(0, options.indexOf(this._boostOption));
    this._setBoost(options[(index + 1) % options.length]);
  }

  private _statusText(): string {
    const t = this._t;
    const speed = this._speed;
    const parts = [this._away ? t.away : speed !== null ? t.speed(speed) : ""];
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
    options: { cls?: string; on?: boolean; pressed?: boolean; disabled?: boolean; value?: string; spoken?: string } = {},
  ): TemplateResult {
    return html`<button
      type="button"
      class="key ${options.cls ?? ""} ${options.on ? "on" : ""}"
      aria-label=${options.value === undefined ? (options.spoken ?? label) : `${label}: ${options.value}`}
      aria-pressed=${options.pressed === undefined ? nothing : String(options.pressed)}
      ?disabled=${options.disabled ?? false}
      @click=${action}
    >
      <span class="main">
        ${typeof icon === "string" ? html`<ha-icon .icon=${icon}></ha-icon>` : icon}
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
    disabled: boolean,
  ): TemplateResult {
    return html`<div class="vseg" role="group" aria-label=${groupLabel}>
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
            ${content(value)}
          </button>`,
      )}
    </div>`;
  }

  /** The device's name, as shown in the middle unless the card settings give another. */
  private get _deviceName(): string {
    const id = this._ids.fan;
    const fan = id ? this.hass?.states[id] : undefined;
    return (fan && this.hass?.formatEntityName(fan, { type: "device" })) || "Airfi";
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
    const label = stateObj
      ? hass.formatEntityName(stateObj, nameOrDefault(name))
      : typeof name === "string" && name
        ? name
        : entityId;
    const icon = html`<ha-state-icon .hass=${hass} .stateObj=${stateObj}></ha-state-icon>`;
    const [domain] = entityId.split(".");
    if (domain === "sensor") {
      const openMoreInfo = () =>
        this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
      return this._key(openMoreInfo, icon, label, {
        disabled: !stateObj,
        value: stateObj ? hass.formatEntityState(stateObj) : undefined,
      });
    }
    const on = stateObj?.state === "on";
    return this._key(() => void hass.callService(domain, "toggle", { entity_id: entityId }), icon, label, {
      cls: SLOT_TONES[hass.entities[entityId]?.translation_key ?? ""],
      on,
      pressed: on,
      disabled: !this._available(entityId),
    });
  }

  /** The readings chosen for the middle whose entity is available. */
  private get _readouts(): [ReadoutConfig, HassEntity][] {
    return (this._config?.readouts ?? []).flatMap((readout) => {
      const stateObj = this._available(readout.entity);
      return stateObj ? [[readout, stateObj] as [ReadoutConfig, HassEntity]] : [];
    });
  }

  /** Whether the middle column has anything to show: a slot key, the name, the status or a readout. */
  private get _hasMiddle(): boolean {
    const items = new Set(this._config?.center);
    return (
      Boolean(this._config?.top || this._config?.bottom) ||
      items.has("name") ||
      items.has("status") ||
      this._readouts.length > 0
    );
  }

  private _center(): TemplateResult {
    const items = new Set(this._config?.center);
    const hass = this.hass;
    const readouts = this._readouts;
    return html`<div class="center">
      ${items.has("name") ? html`<span class="name">${this._config?.name || this._deviceName}</span>` : nothing}
      ${items.has("status") ? html`<span class="status">${this._statusText()}</span>` : nothing}
      ${readouts.length
        ? html`<dl class="readouts">
            ${readouts.map(
              ([readout, stateObj]) =>
                html`<dt>${hass?.formatEntityName(stateObj, nameOrDefault(readout.name))}</dt>
                  <dd>${hass?.formatEntityState(stateObj)}</dd>`,
            )}
          </dl>`
        : nothing}
    </div>`;
  }

  protected render(): TemplateResult {
    const t = this._t;
    if (!this.hass || !this._config?.device || !this._ids.fan) {
      return html`<ha-card><div class="card note">${t.noDevice}</div></ha-card>`;
    }
    const fan = this._state("fan");
    const speed = this._speed;
    const speedCount = this._speedCount;
    const away = this._away;
    const boostSupported = this._state("boost") !== undefined;
    const boostOption = this._boostOption;
    const boostTimes = this._boostOptions.filter((option) => option !== BOOST_OFF).reverse();
    const speeds = Array.from({ length: speedCount }, (_, i) => speedCount - i);
    const middle = this._hasMiddle;

    return html`<ha-card>
      <div class="card">
        <div class="panel ${middle ? "" : "no-middle"}">
          <div class="cell">
            ${this._key(() => this._step(1), "mdi:fan-plus", t.faster, {
              spoken: t.fasterSpoken,
              disabled: !fan || speed === speedCount,
            })}
          </div>
          ${middle ? html`<div class="cell">${this._slotKey("top")}</div>` : nothing}
          <div class="cell">
            ${this._key(() => this._call(away ? "turn_on" : "turn_off", "fan"), "mdi:briefcase", t.away, {
              cls: "away",
              on: away,
              pressed: away,
              disabled: !fan,
            })}
          </div>

          <div class="column">
            ${this._segment(
              speeds,
              speed,
              t.speedGroup,
              t.speed,
              String,
              (n) => this._setSpeed(n),
              !fan,
            )}
          </div>
          ${middle ? this._center() : nothing}
          <div class="column ${boostSupported ? "" : "dim"}">
            ${this._segment(
              boostTimes,
              boostOption,
              t.boost,
              (m) => t.boostMinutes(Number(m)),
              (m) => html`${m}<small>min</small>`,
              (m) => this._setBoost(boostOption === m ? BOOST_OFF : m),
              !boostSupported,
            )}
          </div>

          <div class="cell">
            ${this._key(() => this._step(-1), "mdi:fan-minus", t.slower, {
              spoken: t.slowerSpoken,
              disabled: !fan || speed === 1,
            })}
          </div>
          ${middle ? html`<div class="cell">${this._slotKey("bottom")}</div>` : nothing}
          <div class="cell ${boostSupported ? "" : "dim"}">
            ${this._key(() => this._cycleBoost(), "mdi:chevron-double-up", t.boost, {
              on: Number(boostOption) > 0,
              disabled: !boostSupported,
            })}
          </div>
          ${boostSupported ? nothing : html`<div class="note">${t.noBoost}</div>`}
        </div>
      </div>
    </ha-card>`;
  }
}

customElements.define(CARD_TYPE, AirfiPanelCard);

declare global {
  interface Window {
    customCards?: { type: string; name: string; description: string; preview?: boolean }[];
  }
}

window.customCards = window.customCards ?? [];
window.customCards.push({
  type: CARD_TYPE,
  name: "Airfi",
  description: strings(document.documentElement.lang).cardDescription,
  preview: true,
});
