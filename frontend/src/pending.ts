import type { ReactiveController, ReactiveElement } from "lit";

/** How long after the last key press a chosen value is sent, so that a quick series of presses sends one. */
export const SEND_DELAY_MS = 400;

/** How long a value is shown after its command without the entity reporting it: longer than the unit's 10-second poll. */
export const REPORT_TIMEOUT_MS = 15_000;

interface Choice<T> {
  value: T;
  timer?: number;
  sent: boolean;
  finished: boolean;
}

/**
 * A value chosen on the card that its entity does not report yet.
 *
 * The card shows it and works out the next key press from it, as the entity can still report the old value, or an
 * earlier press's, until the unit has the new one. The value gives way to the entity's state once its command has
 * finished and the entity has reported it, when the command fails, or REPORT_TIMEOUT_MS after it finished.
 */
export class PendingValue<T> implements ReactiveController {
  private _choice?: Choice<T>;

  constructor(
    private readonly _host: ReactiveElement,
    private readonly _send: (value: T) => Promise<unknown>,
    private readonly _isReported: (value: T) => boolean
  ) {
    _host.addController(this);
  }

  get value(): T | undefined {
    return this._choice?.value;
  }

  /** Show the value at once and send it after the delay, unless another choice replaces it first. */
  choose(value: T): void {
    const choice = this._replace(value);
    choice.timer = window.setTimeout(() => void this._sendChoice(choice), SEND_DELAY_MS);
  }

  /** Show the value and send it without a delay. */
  chooseNow(value: T): void {
    void this._sendChoice(this._replace(value));
  }

  /** Go back to the entity's state. A value not sent yet is never sent. */
  drop(): void {
    window.clearTimeout(this._choice?.timer);
    this._choice = undefined;
    // Named, or shouldUpdate would not see it beside a new `hass` in the same update.
    this._host.requestUpdate("pending", null);
  }

  /** Send a value still waiting for the delay. */
  flush(): void {
    if (this._choice && !this._choice.sent) void this._sendChoice(this._choice);
  }

  hostConnected(): void {
    document.addEventListener("visibilitychange", this._onVisibilityChange);
  }

  /** Leaving the dashboard view right after a key press still sends it. */
  hostDisconnected(): void {
    document.removeEventListener("visibilitychange", this._onVisibilityChange);
    this.flush();
  }

  hostUpdate(): void {
    this._follow();
  }

  /** A hidden page's timers can stand still until it is opened again, such as on a locked phone. */
  private readonly _onVisibilityChange = (): void => {
    if (document.visibilityState === "hidden") this.flush();
  };

  private _replace(value: T): Choice<T> {
    this.drop();
    return (this._choice = { value, sent: false, finished: false });
  }

  private async _sendChoice(choice: Choice<T>): Promise<void> {
    window.clearTimeout(choice.timer);
    choice.sent = true;
    let failed = false;
    try {
      await this._send(choice.value);
    } catch {
      // Home Assistant's frontend has already shown the error.
      failed = true;
    }
    if (this._choice !== choice) return;
    if (failed) {
      this.drop();
      return;
    }
    choice.finished = true;
    choice.timer = window.setTimeout(() => this.drop(), REPORT_TIMEOUT_MS);
    this._follow();
  }

  /**
   * Drop the value once its command has finished and the entity reports it.
   *
   * A report before that can be an old reading that happens to equal the value, as when a boost is cancelled while
   * it is still starting.
   */
  private _follow(): void {
    if (this._choice?.finished && this._isReported(this._choice.value)) this.drop();
  }
}
