/**
 * Decides when Auto mode starts and stops, from location fixes alone. No Expo imports, so it can be
 * tested with plain numbers. off -> armed (watching speed) -> driving -> armed again after a stop.
 */
export const AUTO = {
  /** About 14 km/h. Above this for `driveHoldMs` counts as driving, so slow traffic still starts a trip. */
  driveSpeedMps: 4,
  driveHoldMs: 10_000,
  /** About 5 km/h. Below this for `stopHoldMs` ends the trip. Five minutes, so a jam or a long light does not end it. */
  stopSpeedMps: 1.5,
  stopHoldMs: 300_000,
  /** A fix with a worse accuracy than this is ignored. */
  maxAccuracyM: 50,
  /** Below this, and not charging, Auto stops and switches itself off. */
  minBattery: 0.15,
} as const;

export type AutoState = 'off' | 'armed' | 'driving';
export type AutoAction = 'start' | 'stop' | null;
export type Fix = { t_ms: number; speed_mps: number | null; acc_m: number | null };
export type BatteryInfo = { level: number; charging: boolean };

export class AutoController {
  state: AutoState = 'off';
  /** True when the last stop happened because the battery was low. */
  stoppedForBattery = false;
  private fastSince: number | null = null;
  private slowSince: number | null = null;
  private lastT = -Infinity;

  arm() {
    if (this.state === 'off') this.state = 'armed';
    this.reset();
  }

  /** Switch off. Returns 'stop' if a trip was running, so the caller can end it. */
  disarm(): AutoAction {
    const was = this.state;
    this.state = 'off';
    this.reset();
    return was === 'driving' ? 'stop' : null;
  }

  private reset() {
    this.fastSince = null;
    this.slowSince = null;
    this.lastT = -Infinity;
  }

  /** Feed one location fix. Returns 'start' or 'stop' when the state changes, otherwise null. */
  onFix(fix: Fix, battery?: BatteryInfo): AutoAction {
    if (this.state === 'off') return null;
    // Fixes that arrive out of order or without a usable speed are ignored.
    if (fix.t_ms < this.lastT) return null;
    this.lastT = fix.t_ms;

    if (this.state === 'driving' && battery && !battery.charging && battery.level < AUTO.minBattery) {
      this.state = 'off';
      this.stoppedForBattery = true;
      this.reset();
      return 'stop';
    }

    const usable = fix.speed_mps != null && fix.speed_mps >= 0 && (fix.acc_m == null || fix.acc_m <= AUTO.maxAccuracyM);
    if (!usable) return null;
    const v = fix.speed_mps as number;

    if (this.state === 'armed') {
      if (v >= AUTO.driveSpeedMps) {
        this.fastSince ??= fix.t_ms;
        if (fix.t_ms - this.fastSince >= AUTO.driveHoldMs) {
          this.state = 'driving';
          this.fastSince = null;
          this.slowSince = null;
          this.stoppedForBattery = false;
          return 'start';
        }
      } else {
        this.fastSince = null;
      }
      return null;
    }

    // driving
    if (v < AUTO.stopSpeedMps) {
      this.slowSince ??= fix.t_ms;
      if (fix.t_ms - this.slowSince >= AUTO.stopHoldMs) {
        this.state = 'armed';
        this.slowSince = null;
        this.fastSince = null;
        return 'stop';
      }
    } else {
      this.slowSince = null;
    }
    return null;
  }
}
