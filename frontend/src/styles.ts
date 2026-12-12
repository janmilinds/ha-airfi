import { css } from "lit";

export const cardStyles = css`
  :host {
    display: block;
    height: 100%;
  }
  ha-card {
    height: 100%;
  }
  ha-icon,
  ha-state-icon {
    --mdc-icon-size: 26px;
  }

  .card {
    color: var(--primary-text-color);
    --c-tile: var(--secondary-background-color, rgba(127, 127, 127, 0.1));
    --c-primary: var(--primary-color);
    --c-primary-soft: rgba(var(--rgb-primary-color, 3, 169, 244), 0.15);
    --c-switch-on: var(--state-switch-on-color, var(--state-switch-active-color, var(--amber-color, #ffc107)));
    --key-max-width: 176px;
    box-sizing: border-box;
    height: 100%;
    padding: 14px 12px;
  }
  .panel {
    display: grid;
    height: 100%;
    grid-template-columns: repeat(3, 1fr);
    grid-template-rows: minmax(min-content, 1fr) minmax(min-content, 3fr) minmax(min-content, 1fr);
    column-gap: 8px;
    row-gap: 10px;
    justify-items: center;
    align-items: center;
  }
  .panel.no-middle {
    grid-template-columns: repeat(2, 1fr);
  }
  .cell {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    width: 100%;
    align-self: stretch;
  }
  .cell .key {
    flex: 1;
  }
  .key {
    font: inherit;
    border: 0;
    cursor: pointer;
    color: inherit;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    width: 100%;
    max-width: var(--key-max-width);
    min-height: 56px;
    padding: 8px 4px;
    border-radius: 12px;
    background: var(--c-tile);
    -webkit-tap-highlight-color: transparent;
  }
  .key .main {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .key .value {
    font-size: 0.85rem;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
  }
  .key .label {
    font-size: 0.74rem;
  }
  .key:disabled {
    cursor: not-allowed;
    opacity: 0.35;
  }
  .key:focus-visible,
  .vseg button:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: 2px;
  }
  .center {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 4px;
    text-align: center;
  }
  .name {
    font-size: 1.05rem;
    font-weight: 500;
    letter-spacing: 0.02em;
  }
  .status {
    font-size: 0.78rem;
    line-height: 1.35;
  }
  .readouts {
    display: grid;
    grid-template-columns: auto auto;
    gap: 1px 8px;
    font-size: 0.74rem;
    margin: 4px 0 0;
    font-variant-numeric: tabular-nums;
  }
  .readouts dt {
    text-align: right;
  }
  .readouts dd {
    margin: 0;
    text-align: left;
    font-weight: 500;
  }
  .column {
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-self: stretch;
    width: 100%;
  }
  .dim {
    opacity: 0.35;
  }
  .note {
    grid-column: 1 / -1;
    font-size: 0.74rem;
    text-align: center;
  }

  .key.on {
    color: var(--c-primary);
  }
  .key.on,
  .minimal .key.on .icon {
    background: color-mix(in srgb, currentColor 15%, transparent);
  }
  .key.on.switch {
    color: var(--c-switch-on);
  }
  .key.on.switch .label {
    color: var(--primary-text-color);
  }
  .status,
  .readouts dt,
  .note {
    color: var(--secondary-text-color);
  }
  .vseg {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 4px;
    border-radius: 14px;
    background: var(--c-primary-soft);
    width: 100%;
    max-width: var(--key-max-width);
    height: 100%;
    margin: 0 auto;
    box-sizing: border-box;
  }
  .vseg button {
    font: inherit;
    font-size: 1rem;
    font-weight: 500;
    min-height: 28px;
    flex: 1;
    border: 0;
    border-radius: 10px;
    background: transparent;
    color: var(--primary-text-color);
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    font-variant-numeric: tabular-nums;
  }
  .vseg button small {
    font-size: 0.7rem;
    font-weight: 400;
    margin-left: 2px;
    opacity: 0.8;
  }
  .vseg button:hover:not(.selected):not(:disabled) {
    background: var(--c-primary-soft);
  }
  .vseg button.selected {
    background: var(--c-primary);
    color: var(--text-primary-color, #fff);
  }
  .vseg button:disabled {
    cursor: not-allowed;
  }

  .icon,
  .pip {
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .minimal {
    --c-active: var(--state-fan-on-color, var(--state-fan-active-color, var(--state-active-color, #00bcd4)));
    --c-hover: color-mix(in srgb, var(--primary-text-color) 6%, transparent);
  }
  .minimal .key,
  .minimal .key.on {
    background: transparent;
    color: inherit;
  }
  .minimal .key {
    min-height: 48px;
    padding: 2px;
  }
  .minimal .key .icon {
    width: 40px;
    height: 40px;
    border-radius: 50%;
  }
  .minimal .key.on .icon {
    color: var(--c-active);
  }
  .minimal .key.on.switch .icon {
    color: var(--c-switch-on);
  }
  .minimal .vseg {
    background: transparent;
  }
  .minimal .vseg button,
  .minimal .vseg button.selected {
    background: transparent;
    color: var(--primary-text-color);
  }
  .minimal .vseg .pip {
    box-sizing: border-box;
    align-self: stretch;
    padding: 0 10px;
    border-radius: 10px;
  }
  .minimal .vseg button.selected .pip {
    background: var(--c-primary);
    color: var(--text-primary-color, #fff);
  }
  .minimal .vseg button:hover:not(.selected):not(:disabled) {
    background: transparent;
  }
  @media (hover: hover) {
    .minimal .key:hover:not(:disabled):not(.on) .icon {
      background: var(--c-hover);
    }
    .minimal .vseg button:hover:not(.selected):not(:disabled) .pip {
      background: var(--c-hover);
    }
  }

  @media (prefers-reduced-motion: no-preference) {
    .key,
    .vseg button,
    .pip,
    .icon {
      transition:
        background-color 0.15s,
        transform 0.08s;
    }
    .key:active:not(:disabled) {
      transform: scale(0.96);
    }
  }
`;
