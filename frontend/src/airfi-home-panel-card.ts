import { LitElement, html, nothing, type TemplateResult } from "lit";

import type { EntityNameConfig, HassEntity, HomeAssistant, LovelaceCardConfig } from "./hass";
import { CENTER_ITEMS, type CenterItem, strings } from "./strings";
import { cardStyles } from "./styles";

const DOMAIN = "airfi_home";
const CARD_TYPE = "airfi-home-panel-card";
const BOOST_STEPS = [30, 60, 90, 120] as const;
const SPEEDS = [5, 4, 3, 2, 1] as const;

/** Entities the card drives or reads, found on the device by their translation key. */
const ROLES = {
  fan: ["fan", "fan"],
  fireplace: ["switch", "fireplace_function"],
  sauna: ["switch", "sauna_function"],
  boost: ["select", "boost_timer"],
  boostEnd: ["sensor", "boost_end"],
  supply: ["sensor", "supply_air_temperature"],
  setpoint: ["number", "supply_air_temperature_setting"],
  extract: ["sensor", "extract_air_temperature"],
  outdoor: ["sensor", "outdoor_air_temperature"],
  exhaust: ["sensor", "exhaust_air_temperature"],
  humidity: ["sensor", "relative_humidity"],
} as const;
type Role = keyof typeof ROLES;
type Readout = Exclude<CenterItem, "name" | "status">;
type Slot = "top" | "bottom";

/** What a middle-column slot may hold: a switch it turns on and off, or a sensor whose value it shows. */
const SLOT_DOMAINS = ["switch", "sensor"];

/** Colours a slot key takes when it holds the integration's own fireplace or sauna switch. */
const SLOT_TONES: Record<string, string> = { fireplace_function: "fireplace", sauna_function: "sauna" };

interface AirfiPanelCardConfig extends LovelaceCardConfig {
  device?: string;
  name?: string;
  top?: string;
  top_name?: EntityNameConfig;
  bottom?: string;
  bottom_name?: EntityNameConfig;
  labels?: boolean;
  center?: CenterItem[];
}

const DEFAULT_CENTER: CenterItem[] = ["name", "status"];

class AirfiPanelCard extends LitElement {
  static styles = cardStyles;

  static properties = {
    hass: { attribute: false },
    _config: { state: true },
  };

  hass?: HomeAssistant;
  private _config?: AirfiPanelCardConfig;
  private _ticker?: number;

  static getConfigForm() {
    const t = strings(document.documentElement.lang);
    return {
      schema: [
        { name: "device", required: true, selector: { device: { filter: { integration: DOMAIN } } } },
        { name: "name", selector: { text: {} } },
        { name: "top", selector: { entity: { filter: { integration: DOMAIN, domain: SLOT_DOMAINS } } } },
        { name: "top_name", selector: { entity_name: {} }, context: { entity: "top" } },
        { name: "bottom", selector: { entity: { filter: { integration: DOMAIN, domain: SLOT_DOMAINS } } } },
        { name: "bottom_name", selector: { entity_name: {} }, context: { entity: "bottom" } },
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
      ],
      computeLabel: (schema: { name: string }) =>
        (t.editor as Record<string, string>)[schema.name] ?? schema.name,
      computeHelper: (schema: { name: string }) =>
        schema.name === "top" ? t.editor.slotHelper : schema.name === "name" ? t.editor.nameHelper : undefined,
    };
  }

  /** A new card puts the fireplace and sauna switches in the middle column when those entities are enabled. */
  static getStubConfig(hass: HomeAssistant): AirfiPanelCardConfig {
    const device = Object.values(hass.entities).find((e) => e?.platform === DOMAIN && e.device_id)?.device_id;
    const enabledSwitch = (key: string) =>
      Object.values(hass.entities).find(
        (e) =>
          e !== undefined &&
          e.device_id === device &&
          e.platform === DOMAIN &&
          e.translation_key === key &&
          hass.states[e.entity_id] !== undefined,
      )?.entity_id;
    const top = enabledSwitch("fireplace_function");
    const bottom = enabledSwitch("sauna_function");
    return {
      type: `custom:${CARD_TYPE}`,
      device,
      ...(top ? { top } : {}),
      ...(bottom ? { bottom } : {}),
      center: DEFAULT_CENTER,
    };
  }

  setConfig(config: AirfiPanelCardConfig): void {
    this._config = { labels: false, center: DEFAULT_CENTER, ...config };
  }

  getCardSize(): number {
    return 6;
  }

  /** With the middle column the card takes the section's full width; without it, half is enough. */
  getGridOptions() {
    return { columns: 12, min_columns: this._hasMiddle ? 12 : 6, rows: 6, min_rows: 5 };
  }

  connectedCallback(): void {
    super.connectedCallback();
    this._ticker = window.setInterval(() => {
      if (this._boostEndsAt() !== null) this.requestUpdate();
    }, 30_000);
  }

  disconnectedCallback(): void {
    super.disconnectedCallback();
    window.clearInterval(this._ticker);
  }

  private get _t() {
    return strings(this.hass?.language);
  }

  private _entityId(role: Role): string | undefined {
    const device = this._config?.device;
    if (!this.hass || !device) return undefined;
    const [domain, key] = ROLES[role];
    return Object.values(this.hass.entities).find(
      (e) =>
        e?.device_id === device &&
        e.platform === DOMAIN &&
        e.translation_key === key &&
        e.entity_id.startsWith(`${domain}.`),
    )?.entity_id;
  }

  private _state(role: Role): HassEntity | undefined {
    const id = this._entityId(role);
    const stateObj = id ? this.hass?.states[id] : undefined;
    return stateObj && stateObj.state !== "unavailable" ? stateObj : undefined;
  }

  private _isOn(role: Role): boolean {
    return this._state(role)?.state === "on";
  }

  private get _away(): boolean {
    return this._state("fan")?.state === "off";
  }

  private get _speed(): number | null {
    const fan = this._state("fan");
    const percentage = Number(fan?.attributes.percentage);
    if (!fan || fan.state !== "on" || !percentage) return null;
    return Math.min(5, Math.max(1, Math.round(percentage / 20)));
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
    return this._boostOption;
  }

  private get _boostOption(): number {
    return Number.parseInt(this._state("boost")?.state ?? "", 10) || 0;
  }

  private _call(domain: string, service: string, role: Role, data: Record<string, unknown> = {}): void {
    const entityId = this._entityId(role);
    if (!this.hass || !entityId) return;
    void this.hass.callService(domain, service, { entity_id: entityId, ...data });
  }

  private _setSpeed(speed: number): void {
    this._call("fan", "set_percentage", "fan", { percentage: speed * 20 });
  }

  private _step(delta: 1 | -1): void {
    const speed = this._speed;
    if (this._away || speed === null) {
      this._call("fan", "turn_on", "fan");
      return;
    }
    this._setSpeed(Math.min(5, Math.max(1, speed + delta)));
  }

  private _toggleAway(): void {
    this._call("fan", this._away ? "turn_on" : "turn_off", "fan");
  }

  private _setBoost(minutes: number): void {
    this._call("select", "select_option", "boost", { option: String(minutes) });
  }

  private _cycleBoost(): void {
    const current = this._boostOption;
    const index = BOOST_STEPS.indexOf(current as (typeof BOOST_STEPS)[number]);
    this._setBoost(index === BOOST_STEPS.length - 1 ? 0 : BOOST_STEPS[index + 1]);
  }

  private _pickBoost(minutes: number): void {
    this._setBoost(this._boostOption === minutes ? 0 : minutes);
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

  /** The device's name, as shown in the middle unless the card settings give another. */
  private get _deviceName(): string {
    const device = this._config?.device ? this.hass?.devices[this._config.device] : undefined;
    return device?.name_by_user || device?.name || "Airfi";
  }

  /** The slot's name as the card settings chose it; by default the entity's own name without the device's. */
  private _slotLabel(entityId: string, stateObj: HassEntity | undefined, name: EntityNameConfig | undefined): string {
    if (stateObj && this.hass?.formatEntityName) return this.hass.formatEntityName(stateObj, name ?? { type: "entity" });
    if (typeof name === "string") return name;
    const friendly = String(stateObj?.attributes.friendly_name ?? entityId);
    const prefix = `${this._deviceName} `;
    return friendly.startsWith(prefix) ? friendly.slice(prefix.length) : friendly;
  }

  /**
   * The entity chosen for a middle-column slot, named after the entity without the device's name.
   *
   * A switch toggles; a sensor shows its value and opens its more-info dialog.
   */
  private _slotKey(slot: Slot): TemplateResult | typeof nothing {
    const entityId = this._config?.[slot];
    const hass = this.hass;
    if (!entityId || !hass) return nothing;
    const stateObj = hass.states[entityId];
    const on = stateObj?.state === "on";
    const label = this._slotLabel(entityId, stateObj, this._config?.[`${slot}_name`]);
    const icon = html`<ha-state-icon .hass=${hass} .stateObj=${stateObj}></ha-state-icon>`;
    const [domain] = entityId.split(".");
    if (domain === "sensor") {
      const openMoreInfo = () =>
        this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));
      return this._key(openMoreInfo, icon, label, {
        cls: "readout",
        disabled: !stateObj,
        value: stateObj ? (hass.formatEntityState?.(stateObj) ?? stateObj.state) : undefined,
      });
    }
    return this._key(() => void hass.callService(domain, "toggle", { entity_id: entityId }), icon, label, {
      cls: SLOT_TONES[hass.entities[entityId]?.translation_key ?? ""],
      on,
      pressed: on,
      disabled: !stateObj || stateObj.state === "unavailable",
    });
  }

  private _center(): TemplateResult {
    const items = new Set(this._config?.center ?? DEFAULT_CENTER);
    const t = this._t;
    const readouts = CENTER_ITEMS.filter((item): item is Readout => item !== "name" && item !== "status" && items.has(item))
      .map((item) => [item, this._state(item)] as const)
      .filter(([, stateObj]) => stateObj !== undefined);
    return html`<div class="center">
      ${items.has("name") ? html`<span class="name">${this._config?.name || this._deviceName}</span>` : nothing}
      ${items.has("status") ? html`<span class="status">${this._statusText()}</span>` : nothing}
      ${readouts.length
        ? html`<dl class="readouts">
            ${readouts.map(
              ([item, stateObj]) =>
                html`<dt>${t.readout[item]}</dt>
                  <dd>${this.hass?.formatEntityState?.(stateObj!) ?? stateObj!.state}</dd>`,
            )}
          </dl>`
        : nothing}
    </div>`;
  }

  private _speedColumn(): TemplateResult {
    const speed = this._away ? null : this._speed;
    const t = this._t;
    return html`<div class="column">
      <div class="vseg ${this._away ? "away" : ""}" role="group" aria-label=${t.speedGroup}>
        ${SPEEDS.map(
          (n) =>
            html`<button
              type="button"
              class=${n === speed ? "selected" : ""}
              aria-pressed=${String(n === speed)}
              aria-label=${t.speed(n)}
              ?disabled=${!this._state("fan")}
              @click=${() => this._setSpeed(n)}
            >
              ${n}
            </button>`,
        )}
      </div>
    </div>`;
  }

  private _boostColumn(supported: boolean): TemplateResult {
    const option = this._boostOption;
    const steps = [...BOOST_STEPS].reverse();
    const t = this._t;
    return html`<div class="column ${supported ? "" : "dim"}">
      <div class="vseg" role="group" aria-label=${t.boost}>
        ${steps.map(
          (m) =>
            html`<button
              type="button"
              class=${m === option ? "selected" : ""}
              aria-pressed=${String(m === option)}
              aria-label=${t.boostMinutes(m)}
              ?disabled=${!supported}
              @click=${() => this._pickBoost(m)}
            >
              ${m}<small>min</small>
            </button>`,
        )}
      </div>
    </div>`;
  }

  /** Whether the middle column has anything to show: a slot key, the name, the status or a readout. */
  private get _hasMiddle(): boolean {
    const items = new Set(this._config?.center ?? DEFAULT_CENTER);
    return (
      Boolean(this._config?.top || this._config?.bottom) ||
      items.has("name") ||
      items.has("status") ||
      CENTER_ITEMS.some((item) => item !== "name" && item !== "status" && items.has(item) && this._state(item))
    );
  }

  protected render(): TemplateResult {
    const t = this._t;
    if (!this.hass || !this._config?.device || !this._entityId("fan")) {
      return html`<ha-card><div class="card note">${t.noDevice}</div></ha-card>`;
    }
    const fan = this._state("fan");
    const speed = this._speed;
    const away = this._away;
    const boostSupported = this._state("boost") !== undefined;
    const middle = this._hasMiddle;

    return html`<ha-card>
      <div class="card">
        <div class="panel ${middle ? "" : "no-middle"}">
          <div class="cell top">
            ${this._key(() => this._step(1), "mdi:fan-plus", t.faster, {
              spoken: t.fasterSpoken,
              disabled: !fan || (!away && speed === 5),
            })}
          </div>
          ${middle ? html`<div class="cell top">${this._slotKey("top")}</div>` : nothing}
          <div class="cell top">
            ${this._key(() => this._toggleAway(), "mdi:briefcase", t.away, {
              cls: "away",
              on: away,
              pressed: away,
              disabled: !fan,
            })}
          </div>

          ${this._speedColumn()} ${middle ? this._center() : nothing} ${this._boostColumn(boostSupported)}

          <div class="cell bottom">
            ${this._key(() => this._step(-1), "mdi:fan-minus", t.slower, {
              spoken: t.slowerSpoken,
              disabled: !fan || (!away && speed === 1),
            })}
          </div>
          ${middle ? html`<div class="cell bottom">${this._slotKey("bottom")}</div>` : nothing}
          <div class="cell bottom ${boostSupported ? "" : "dim"}">
            ${this._key(() => this._cycleBoost(), "mdi:chevron-double-up", t.boost, {
              on: this._boostOption > 0,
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
