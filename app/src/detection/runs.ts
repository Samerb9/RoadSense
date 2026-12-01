/**
 * Windows overlap, so one jolt is flagged by every window that still contains it, and a rough stretch is flagged by
 * a long train of windows. A run of flagged windows is one alert: the first flagged window starts it and later
 * flagged windows less than `gapMs` after the previous one belong to it. This is how the false alerts per minute
 * in the model's evaluation are counted (runs of flagged windows, gaps up to 1.5 s merged).
 */
export const RUN_GAP_MS = 1500;

export class RunMerger {
  private last = -Infinity;

  constructor(private gapMs = RUN_GAP_MS) {}

  /** Call for every flagged window, in time order. True when this window starts a new run, so it should be reported. */
  push(tMs: number): boolean {
    const startsRun = tMs - this.last >= this.gapMs;
    this.last = tMs;
    return startsRun;
  }

  reset() {
    this.last = -Infinity;
  }
}
