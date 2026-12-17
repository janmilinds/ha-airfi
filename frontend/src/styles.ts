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
    position: relative;
    container-type: inline-size;
    box-sizing: border-box;
    height: 100%;
    padding: 14px 12px;
  }
  .panel {
    display: grid;
    height: 100%;
    --gutter: 32px;
    --seg-min: 4.25rem;
    --side: minmax(calc(var(--gutter) + var(--seg-min)), 1fr);
    grid-template-columns: var(--side) minmax(0, 1fr) var(--side);
    grid-template-rows: minmax(min-content, 1fr) minmax(min-content, 3fr) minmax(min-content, 1fr);
    column-gap: 8px;
    row-gap: 10px;
    justify-items: center;
    align-items: center;
  }
  .panel.no-middle {
    grid-template-columns: var(--side) var(--side);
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
  .notice:focus-visible,
  .toggle:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: -2px;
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
  .status ha-icon {
    --mdc-icon-size: 16px;
    vertical-align: text-bottom;
    margin-inline-end: 3px;
  }
  .unavailable {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    vertical-align: text-bottom;
    margin-inline-end: 4px;
    color: var(--white-color, #fff);
    background: var(--orange-color, #ff9800);
  }
  .status .unavailable ha-icon,
  .note .unavailable ha-icon {
    --mdc-icon-size: 12px;
    margin: 0;
    vertical-align: baseline;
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

  .cell,
  .column {
    box-sizing: border-box;
  }
  .panel .start {
    padding-inline-start: var(--gutter);
  }
  .panel .end {
    padding-inline-end: var(--gutter);
  }
  @container (max-width: 325px) {
    .panel:not(.no-middle) {
      --seg-min: 2.5rem;
    }
    .panel:not(.no-middle) .vseg small {
      display: none;
    }
  }
  @container (max-width: 231px) {
    .panel:not(.no-middle) {
      --side: minmax(var(--seg-min), 1fr);
      padding-inline-end: var(--gutter);
    }
    .panel:not(.no-middle) .start,
    .panel:not(.no-middle) .end {
      padding-inline: 0;
    }
  }
  @container (max-width: 207px) {
    .two-col .panel {
      --dots-row: 28px;
      --side: minmax(var(--seg-min), 1fr);
      box-sizing: border-box;
      padding-top: var(--dots-row);
      padding-inline-end: 0;
      grid-template-rows:
        calc((100% + var(--dots-row) - 20px) / 5 - var(--dots-row) / 2)
        minmax(min-content, 1fr)
        calc((100% + var(--dots-row) - 20px) / 5 - var(--dots-row) / 2);
    }
    .two-col .panel .start,
    .two-col .panel .end {
      padding-inline: 0;
    }
    .two-col .panel .key {
      min-height: 40px;
    }
    .two-col .menu-key {
      top: 2px;
      width: 40px;
      height: 36px;
    }
    .two-col .badge {
      top: 5px;
    }
    .two-col .state-note .note {
      position: absolute;
      top: 2px;
      inset-inline: 12px;
      height: 36px;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .two-col .state-note .note::before,
    .two-col .state-note .note::after {
      content: "";
      flex: 0 0 32px;
    }
    .two-col .state-note .note::before {
      flex-shrink: 1;
    }
    .two-col .state-note .note > span {
      flex: none;
      max-width: calc(100% - 32px);
    }
    .two-col .state-note {
      row-gap: 10px;
    }
    .two-col .state-note .key {
      gap: 4px;
      padding: 8px 4px;
    }
    .two-col .state-note .key .label,
    .two-col .state-note .vseg button {
      line-height: inherit;
    }
    .two-col .state-note .vseg button {
      min-height: 28px;
      padding-block: revert;
    }
    .two-col .state-note.minimal .key {
      padding: 2px;
    }
    .two-col .state-note.minimal .key .icon {
      width: 40px;
      height: 40px;
    }
  }
  @container (max-width: 143px) {
    .two-col .panel {
      --seg-min: 2.5rem;
    }
    .two-col .panel .vseg small {
      display: none;
    }
  }

  .menu-key {
    position: absolute;
    top: 4px;
    inset-inline-end: 4px;
    z-index: 2;
    width: 40px;
    height: 40px;
    border: 0;
    border-radius: 50%;
    padding: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    color: var(--secondary-text-color);
    background: transparent;
    -webkit-tap-highlight-color: transparent;
  }
  .menu-key ha-icon {
    --mdc-icon-size: 24px;
  }
  .menu-key:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: -2px;
  }
  @media (hover: hover) {
    .menu-key:hover {
      background: color-mix(in srgb, var(--primary-text-color) 8%, transparent);
    }
  }
  .badge {
    position: absolute;
    top: 7px;
    inset-inline-end: 9px;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: var(--c-notice);
    box-shadow: 0 0 0 2px var(--card-background-color, #fff);
  }

  .sheet {
    position: absolute;
    inset: 0;
    z-index: 1;
    display: flex;
    flex-direction: column;
    padding: 4px 12px 12px;
    border-radius: var(--ha-card-border-radius, 12px);
    background: var(--card-background-color, #fff);
    color: var(--primary-text-color);
  }
  .sheet h2 {
    margin: 0;
    padding: 6px 48px 12px 4px;
    overflow-wrap: break-word;
    hyphens: auto;
    font-size: 1.05rem;
    font-weight: 500;
    line-height: 28px;
  }
  .list {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 4px;
    margin: 0;
    padding: 0;
    list-style: none;
    overflow-y: auto;
  }
  .empty {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 0;
    padding: 4px;
    color: var(--secondary-text-color);
  }
  .empty ha-icon {
    --mdc-icon-size: 20px;
  }
  .notice,
  .badge {
    --c-notice: var(--error-color, #db4437);
  }
  .maintenance {
    --c-notice: var(--warning-color, #ffa600);
  }
  .update {
    --c-notice: var(--info-color, #039be5);
  }
  .notice {
    font: inherit;
    font-size: 0.88rem;
    font-weight: 500;
    line-height: 20px;
    text-align: start;
    border: 0;
    cursor: pointer;
    color: var(--primary-text-color);
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 10px 8px 10px 12px;
    border-radius: 12px;
    background: color-mix(in srgb, var(--c-notice) 16%, transparent);
    -webkit-tap-highlight-color: transparent;
  }
  .notice ha-state-icon {
    --mdc-icon-size: 20px;
    flex: none;
    color: var(--c-notice);
  }
  .notice .text {
    flex: 1;
    min-width: 0;
    overflow-wrap: break-word;
    hyphens: auto;
  }
  .notice .go {
    --mdc-icon-size: 20px;
    flex: none;
    color: var(--secondary-text-color);
  }
  .notice:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: -2px;
  }
  @media (prefers-reduced-motion: no-preference) {
    .sheet {
      animation: sheet-in 0.14s ease-out;
    }
    @keyframes sheet-in {
      from {
        opacity: 0;
        transform: scale(0.98);
      }
    }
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
  .status.alert {
    color: var(--error-color, #db4437);
    font-weight: 500;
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

  .compact {
    row-gap: 8px;
  }
  .compact .key {
    gap: 1px;
    min-height: 44px;
    padding: 3px 4px;
  }
  .compact .key .label {
    line-height: 1.2;
  }
  .compact .vseg button {
    min-height: 20px;
    padding-block: 0;
    line-height: 1.2;
  }
  .compact.minimal .key {
    padding: 1px 2px;
  }
  .compact.minimal .key .icon {
    width: 34px;
    height: 34px;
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
