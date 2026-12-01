import type { GpsFix } from '@/lib/types';

/**
 * Recent GPS fixes, so an alert can be placed where the jolt happened and not where the car was when the window ended.
 * A window is 2.5 s long, so the end of it can be 35 to 40 m past the jolt at driving speed, and the server only merges
 * detections within 15 m. Between two fixes (about 1 s apart) the position is interpolated along the line between them.
 */
export class FixTrack {
  private fixes: GpsFix[] = [];

  constructor(private keepMs = 15_000) {}

  push(f: GpsFix) {
    const last = this.fixes[this.fixes.length - 1];
    if (last && f.t_ms <= last.t_ms) return;
    this.fixes.push(f);
    while (this.fixes.length > 1 && f.t_ms - this.fixes[0].t_ms > this.keepMs) this.fixes.shift();
  }

  reset() {
    this.fixes = [];
  }

  /** Position at time `t`: interpolated between the two fixes around it, or the nearest fix outside the known range. */
  at(t: number): { lat: number; lon: number } | null {
    const fx = this.fixes;
    if (!fx.length) return null;
    if (t <= fx[0].t_ms) return { lat: fx[0].lat, lon: fx[0].lon };
    const last = fx[fx.length - 1];
    if (t >= last.t_ms) return { lat: last.lat, lon: last.lon };
    for (let i = 1; i < fx.length; i++) {
      if (t <= fx[i].t_ms) {
        const a = fx[i - 1];
        const b = fx[i];
        const k = (t - a.t_ms) / (b.t_ms - a.t_ms);
        return { lat: a.lat + (b.lat - a.lat) * k, lon: a.lon + (b.lon - a.lon) * k };
      }
    }
    return { lat: last.lat, lon: last.lon };
  }
}
