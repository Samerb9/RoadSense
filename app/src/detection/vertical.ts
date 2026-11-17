import type { WindowSample } from './types';

/**
 * Vertical acceleration per sample, m/s², gravity removed: v = (a . g) / |g| - |g|.
 * A phone at rest gives 0 whatever its orientation. Must match spec/features_ref.py.
 */
export function verticalAccel(samples: WindowSample[]): number[] {
  const out = new Array<number>(samples.length);
  for (let i = 0; i < samples.length; i++) {
    const s = samples[i];
    const gn = Math.sqrt(s.gx * s.gx + s.gy * s.gy + s.gz * s.gz);
    out[i] = gn > 0 ? (s.ax * s.gx + s.ay * s.gy + s.az * s.gz) / gn - gn : 0;
  }
  return out;
}

/** Vertical acceleration of a single sample, same formula as `verticalAccel`. */
export function verticalOne(s: { ax: number; ay: number; az: number; gx: number; gy: number; gz: number }): number {
  const gn = Math.sqrt(s.gx * s.gx + s.gy * s.gy + s.gz * s.gz);
  return gn > 0 ? (s.ax * s.gx + s.ay * s.gy + s.az * s.gz) / gn - gn : 0;
}
