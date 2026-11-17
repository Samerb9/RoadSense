import type { Features, WindowSample } from './types';
import { FS } from './types';
import { verticalAccel } from './vertical';

/** Order matters: it is the column order of the model's input. Must match spec/features_ref.py. */
export const FEATURE_NAMES = [
  'mean',
  'std',
  'min',
  'max',
  'ptp',
  'rms',
  'abs_max',
  'zero_crossings',
  'max_jerk',
  'energy',
  'skew',
  'kurtosis',
  'mean_speed',
] as const;

export const FEATURE_INDEX = Object.fromEntries(FEATURE_NAMES.map((n, i) => [n, i])) as Record<(typeof FEATURE_NAMES)[number], number>;

/** The 13 features of one window (docs/FEATURE_SPEC.md). */
export function computeFeatures(window: WindowSample[]): Features {
  const v = verticalAccel(window);
  const n = v.length;

  let sum = 0;
  let min = Infinity;
  let max = -Infinity;
  let absMax = 0;
  let sumSq = 0;
  for (const x of v) {
    sum += x;
    if (x < min) min = x;
    if (x > max) max = x;
    const ax = Math.abs(x);
    if (ax > absMax) absMax = ax;
    sumSq += x * x;
  }
  const mean = sum / n;

  let m2 = 0;
  let m3 = 0;
  let m4 = 0;
  for (const x of v) {
    const d = x - mean;
    const d2 = d * d;
    m2 += d2;
    m3 += d2 * d;
    m4 += d2 * d2;
  }
  m2 /= n;
  m3 /= n;
  m4 /= n;
  const skew = m2 > 1e-12 ? m3 / Math.pow(m2, 1.5) : 0;
  const kurt = m2 > 1e-12 ? m4 / (m2 * m2) : 0;

  let zc = 0;
  let maxDiff = 0;
  for (let i = 0; i < n - 1; i++) {
    if (v[i] * v[i + 1] < 0) zc++;
    const dv = Math.abs(v[i + 1] - v[i]);
    if (dv > maxDiff) maxDiff = dv;
  }

  let spSum = 0;
  let spN = 0;
  for (const s of window) {
    if (s.speed_mps != null && !Number.isNaN(s.speed_mps)) {
      spSum += s.speed_mps;
      spN++;
    }
  }

  return [mean, Math.sqrt(m2), min, max, max - min, Math.sqrt(sumSq / n), absMax, zc, maxDiff * FS, sumSq / FS, skew, kurt, spN ? spSum / spN : 0];
}
