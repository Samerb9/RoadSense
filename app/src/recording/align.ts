import type { GpsFix, LabelEvent, Row, Sample } from '@/lib/types';

/**
 * Maps sensor timestamps to wall-clock ms. The first sample anchors the clock to Date.now().
 * Expo reports DeviceMotion timestamps in seconds on iOS. We detect the unit from the first
 * step so a platform that reports ms still works.
 */
export class SensorClock {
  private ts0: number | null = null;
  private wall0 = 0;
  private scale: number | null = null;
  private prevTs: number | null = null;

  toWallMs(sensorTs: number | undefined, nowMs: number): number {
    if (sensorTs == null || !Number.isFinite(sensorTs)) return nowMs;
    if (this.ts0 == null) {
      this.ts0 = sensorTs;
      this.wall0 = nowMs;
      this.prevTs = sensorTs;
      return nowMs;
    }
    if (this.scale == null && this.prevTs != null && sensorTs !== this.prevTs) {
      const step = sensorTs - this.prevTs;
      // ~0.02 for seconds at 50 Hz, ~20 for ms.
      this.scale = step < 1 ? 1000 : 1;
    }
    this.prevTs = sensorTs;
    return this.wall0 + (sensorTs - this.ts0) * (this.scale ?? 1000);
  }
}

/** Rolling sample-rate meter over the last `windowMs`. */
export class RateMeter {
  private times: number[] = [];
  constructor(private windowMs = 5000) {}
  tick(t: number) {
    this.times.push(t);
    const cutoff = t - this.windowMs;
    while (this.times.length && this.times[0] < cutoff) this.times.shift();
  }
  hz(): number {
    const n = this.times.length;
    if (n < 2) return 0;
    const span = this.times[n - 1] - this.times[0];
    return span > 0 ? ((n - 1) * 1000) / span : 0;
  }
}

/** Attach the most recent GPS fix (not newer than the sample) to each sample. Fixes sorted by time. */
export function forwardFillGps(samples: Sample[], fixes: GpsFix[], maxAgeMs = 5000): Row[] {
  let j = -1;
  return samples.map((s) => {
    while (j + 1 < fixes.length && fixes[j + 1].t_ms <= s.t_ms) j++;
    const f = j >= 0 && s.t_ms - fixes[j].t_ms <= maxAgeMs ? fixes[j] : null;
    return {
      ...s,
      lat: f?.lat ?? null,
      lon: f?.lon ?? null,
      speed_mps: f?.speed_mps ?? null,
      gps_acc_m: f?.acc_m ?? null,
      label: '',
    };
  });
}

/** Index of the sample closest in time to t (samples sorted). -1 if empty. */
export function nearestIndex(times: number[], t: number): number {
  if (!times.length) return -1;
  let lo = 0;
  let hi = times.length - 1;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (times[mid] < t) lo = mid + 1;
    else hi = mid;
  }
  if (lo > 0 && Math.abs(times[lo - 1] - t) <= Math.abs(times[lo] - t)) return lo - 1;
  return lo;
}

/** Write each label onto its nearest row, but only if that row is within maxDistMs. Mutates rows. */
export function applyLabels(rows: Row[], labels: LabelEvent[], maxDistMs = 100): Row[] {
  const times = rows.map((r) => r.t_ms);
  for (const l of labels) {
    const i = nearestIndex(times, l.t_ms);
    if (i >= 0 && Math.abs(times[i] - l.t_ms) <= maxDistMs) rows[i].label = l.label;
  }
  return rows;
}

const R_EARTH_KM = 6371;
export function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const toRad = (d: number) => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * R_EARTH_KM * Math.asin(Math.sqrt(a));
}

/** Mean and overall std (averaged per axis) of a set of 3-vectors, used for calibration. */
export function meanStd(vs: [number, number, number][]): { mean: [number, number, number]; std: number } {
  const n = vs.length || 1;
  const mean: [number, number, number] = [0, 0, 0];
  for (const v of vs) for (let k = 0; k < 3; k++) mean[k] += v[k] / n;
  let varSum = 0;
  for (const v of vs) for (let k = 0; k < 3; k++) varSum += (v[k] - mean[k]) ** 2;
  return { mean, std: Math.sqrt(varSum / (3 * n)) };
}
