/** The card's visual editor: Home Assistant's form, limited to the chosen device's entities. */

import { LitElement, html, nothing, type PropertyValues, type TemplateResult } from "lit";

import {
  CARD_TYPE,
  DEFAULT_ENTITY_NAME,
  DOMAIN,
  READOUT_DOMAINS,
  SLOT_DOMAINS,
  SLOTS,
  STYLES,
  readoutConfigs,
  type AirfiPanelCardConfig,
} from "./config";
import { deviceEntries, entityDomain, entityKey } from "./entities";
import type { HomeAssistant } from "./hass";
import { strings } from "./strings";

export const EDITOR_TYPE = `${CARD_TYPE}-editor`;

const NAME_SELECTOR = { entity_name: { default_name: DEFAULT_ENTITY_NAME } };

type Strings = ReturnType<typeof strings>;

/** This integration's entities on the device, in the given domains. */
function deviceEntities(hass: HomeAssistant, device: string, domains: string[]): string[] {
  return deviceEntries(hass, device)
    .map((entry) => entry.entity_id)
    .filter((entityId) => domains.includes(entityDomain(entityId)));
}

/** An entity picker for this integration's entities in the domains, on the device once one is chosen. */
function entitySelector(hass: HomeAssistant, device: string | undefined, domains: string[]) {
  return {
    entity: {
      filter: { integration: DOMAIN, domain: domains },
      ...(device ? { include_entities: deviceEntities(hass, device, domains) } : {}),
    },
  };
}

function editorSchema(hass: HomeAssistant, device: string | undefined, t: Strings) {
  const slotSelector = entitySelector(hass, device, SLOT_DOMAINS);
  return [
    { name: "device", required: true, selector: { device: { filter: { integration: DOMAIN } } } },
    { name: "name", selector: { text: {} } },
    {
      name: "style",
      selector: {
        select: { mode: "dropdown", options: STYLES.map((value) => ({ value, label: t.editor.styles[value] })) },
      },
    },
    { name: "top", selector: slotSelector },
    { name: "top_name", selector: NAME_SELECTOR, context: { entity: "top" } },
    { name: "bottom", selector: slotSelector },
    { name: "bottom_name", selector: NAME_SELECTOR, context: { entity: "bottom" } },
    { name: "labels", selector: { boolean: {} } },
    { name: "show_name", default: true, selector: { boolean: {} } },
    { name: "show_status", default: true, selector: { boolean: {} } },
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
              selector: entitySelector(hass, device, READOUT_DOMAINS),
            },
          },
        },
      },
    },
  ];
}

/**
 * The entity on the device that does what the given one does on its own: the same platform and translation key, or the
 * same device class for one that Home Assistant names by it and has no translation key.
 *
 * Undefined when the device has no such entity, or the given one is not this integration's.
 */
function counterpart(hass: HomeAssistant, entityId: string, device: string): string | undefined {
  const entry = hass.entities[entityId];
  if (entry?.platform !== DOMAIN) return undefined;
  if (entry.device_id === device) return entityId;
  const deviceClass = (id: string) => hass.states[id]?.attributes.device_class;
  return deviceEntries(hass, device).find(
    (other) =>
      entityKey(other) === entityKey(entry) &&
      (entry.translation_key !== undefined || deviceClass(other.entity_id) === deviceClass(entityId))
  )?.entity_id;
}

/** The settings moved to another device: each slot and reading to its counterpart there, or dropped without one. */
export function moveToDevice(hass: HomeAssistant, config: AirfiPanelCardConfig, device: string): AirfiPanelCardConfig {
  const moved: AirfiPanelCardConfig = { ...config, device };
  for (const slot of SLOTS) {
    const entityId = config[slot];
    if (!entityId) continue;
    const target = counterpart(hass, entityId, device);
    if (target) {
      moved[slot] = target;
    } else {
      delete moved[slot];
      delete moved[`${slot}_name`];
    }
  }
  if (config.readouts !== undefined) {
    moved.readouts = readoutConfigs(config.readouts).flatMap((readout) => {
      const target = counterpart(hass, readout.entity, device);
      return target ? [{ ...readout, entity: target }] : [];
    });
  }
  return moved;
}

/**
 * Have Home Assistant define its form element, which it loads with the editors of its own cards.
 *
 * An editor rendered before then still works: the element upgrades and takes its properties once defined.
 */
export async function loadHaForm(): Promise<void> {
  if (customElements.get("ha-form")) return;
  for (const card of ["hui-tile-card", "hui-button-card"]) {
    const element = customElements.get(card) as unknown as { getConfigElement?: () => Promise<unknown> } | undefined;
    if (element?.getConfigElement) {
      await element.getConfigElement();
      return;
    }
  }
}

export class AirfiPanelCardEditor extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
  };

  hass?: HomeAssistant;
  private _config?: AirfiPanelCardConfig;
  private _schema: ReturnType<typeof editorSchema> = [];

  setConfig(config: AirfiPanelCardConfig): void {
    this._config = config;
  }

  /** Rebuild the form only for a change it shows: `hass` is replaced on every state change in Home Assistant. */
  protected willUpdate(changed: PropertyValues<{ hass: HomeAssistant; _config: AirfiPanelCardConfig }>): void {
    if (!this.hass || !this._config) return;
    const { entities, language } = this.hass;
    const old = changed.get("hass");
    if (changed.has("_config") || !old || old.entities !== entities || old.language !== language) {
      this._schema = editorSchema(this.hass, this._config.device, strings(language));
    }
  }

  protected render(): TemplateResult | typeof nothing {
    if (!this.hass || !this._config) return nothing;
    const t = strings(this.hass.language);
    const { style = "panel", readouts } = this._config;
    const helpers: Record<string, string> = {
      top: t.editor.slotHelper,
      name: t.editor.nameHelper,
    };
    return html`<ha-form
      .hass=${this.hass}
      .data=${{ ...this._config, style, ...(readouts === undefined ? {} : { readouts: readoutConfigs(readouts) }) }}
      .schema=${this._schema}
      .computeLabel=${(schema: { name: string }) => {
        const label = (t.editor as Record<string, unknown>)[schema.name];
        return typeof label === "string" ? label : schema.name;
      }}
      .computeHelper=${(schema: { name: string }) => helpers[schema.name]}
      @value-changed=${this._valueChanged}
    ></ha-form>`;
  }

  private _valueChanged(event: CustomEvent<{ value: AirfiPanelCardConfig }>): void {
    event.stopPropagation();
    let config = event.detail.value;
    if (this.hass && config.device && config.device !== this._config?.device) {
      config = moveToDevice(this.hass, config, config.device);
    }
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
  }
}

customElements.define(EDITOR_TYPE, AirfiPanelCardEditor);
