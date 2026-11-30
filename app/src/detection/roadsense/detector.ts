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

export function createRoadsenseDetector(m: RoadsenseModel = ROADSENSE_MODEL): Detector {
  return {
    id: 'roadsense',
    name: 'RoadSense model',
    windowSize: RS_WINDOW,
    resample: true,
    minSpeedMps: ROADSENSE_MIN_SPEED_MPS,
    features: rsFeatures,
    predict(_window, features) {
      const p = roadsenseProbabilities(features, m);
      let best = 0;
      for (let k = 1; k < p.length; k++) if (p[k] > p[best]) best = k;
      return { class: m.classes[best] as LabelClass | 'normal', confidence: p[best] };
    },
  };
}
