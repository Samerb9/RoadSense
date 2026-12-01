import type { LabelClass } from '@/lib/types';
import type { Detector } from '../types';
import { RS_WINDOW, rsFeatures } from './features';
import raw from './model.json';

export type RoadsenseModel = {
  features: string[];
  log1p_features: string[];
  scaler_mean: number[];
  scaler_scale: number[];
  classes: string[];
  coef: number[][];
  intercept: number[];
};

export const ROADSENSE_MODEL = raw as RoadsenseModel;

/** Training dropped windows slower than 2 km/h, so a window known to be that slow is skipped. */
export const ROADSENSE_MIN_SPEED_MPS = 2 / 3.6;

/** log1p, standardise, three weighted sums, softmax: ml/inference/HANDOFF.md. Returns one probability per class. */
export function roadsenseProbabilities(x: number[], m: RoadsenseModel = ROADSENSE_MODEL): number[] {
  const logs = new Set(m.log1p_features);
  const s = x.map((f, i) => ((logs.has(m.features[i]) ? Math.log1p(f) : f) - m.scaler_mean[i]) / m.scaler_scale[i]);
  const score = m.coef.map((row, k) => m.intercept[k] + row.reduce((a, w, i) => a + w * s[i], 0));
  const top = Math.max(...score);
  const e = score.map((v) => Math.exp(v - top));
  const sum = e.reduce((a, b) => a + b, 0);
  return e.map((v) => v / sum);
}

/**
 * Sensitivity of the RoadSense model as a cut-off on the probability that a window is a hit (pothole plus speed bump).
 * On held-out recordings (ml/results/e13_threshold_sweep.md) a cut-off of 0.70 removes about a third of the false
 * alerts for about a sixth of the hits, and macro-F1 is highest there (the cut-off chosen from the other folds was 0.70
 * in four folds of five). Medium is that value; low and high are 0.1 either side.
 */
export const HIT_CUTOFF = { low: 0.8, medium: 0.7, high: 0.6 } as const;

/** The settings screen stores the sensitivity as the threshold detector's k (5, 3, 2 m/s2); map it to a cut-off. */
export function hitCutoffForK(k: number): number {
  return k >= 4 ? HIT_CUTOFF.low : k <= 2.5 ? HIT_CUTOFF.high : HIT_CUTOFF.medium;
}

/** With no cut-off the class is the most likely of the three, as in the model's own evaluation. */
export function createRoadsenseDetector(m: RoadsenseModel = ROADSENSE_MODEL, minHitScore?: number): Detector {
  return {
    id: 'roadsense',
    name: 'RoadSense model',
    windowSize: RS_WINDOW,
    resample: true,
    minSpeedMps: ROADSENSE_MIN_SPEED_MPS,
    features: rsFeatures,
    predict(_window, features) {
      const p = roadsenseProbabilities(features, m);
      if (minHitScore != null) {
        const hit = p[1] + p[2];
        if (hit < minHitScore) return { class: 'normal', confidence: 1 - hit };
        return p[1] >= p[2] ? { class: 'pothole', confidence: p[1] } : { class: 'speed_bump', confidence: p[2] };
      }
      let best = 0;
      for (let k = 1; k < p.length; k++) if (p[k] > p[best]) best = k;
      return { class: m.classes[best] as LabelClass | 'normal', confidence: p[best] };
    },
  };
}
