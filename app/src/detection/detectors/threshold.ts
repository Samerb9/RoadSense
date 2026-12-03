import { FEATURE_INDEX } from '../features';
import type { Detector } from '../types';

export type ThresholdOptions = {
  /** Vertical acceleration (m/s²) a window's peak must pass. */
  k?: number;
  /** Scale the threshold with speed: faster driving makes bigger spikes from the same road. */
  speedAdjusted?: boolean;
  /** Speed (m/s) at which the scale is 1. 8.33 m/s is 30 km/h. */
  refSpeed?: number;
  minScale?: number;
  maxScale?: number;
};

export const DEFAULT_THRESHOLD = 3.0;

/**
 * The baseline from the proposal: flag a pothole when the vertical acceleration peak passes a
 * fixed value, optionally scaled by speed. It cannot tell a pothole from a speed bump.
 * The fold-tuned rule in the report (ml/reproduce.py) is a different, evaluated one; the default here is an untuned starting point.
 */
export function createThresholdDetector(opts: ThresholdOptions = {}): Detector {
  const { k = DEFAULT_THRESHOLD, speedAdjusted = false, refSpeed = 8.33, minScale = 0.5, maxScale = 2 } = opts;
  return {
    id: speedAdjusted ? 'threshold-speed' : 'threshold',
    name: speedAdjusted ? 'Speed-adjusted threshold' : 'Threshold',
    predict(_window, features) {
      const peak = features[FEATURE_INDEX.abs_max];
      const speed = features[FEATURE_INDEX.mean_speed];
      const scale = speedAdjusted && speed > 0 ? Math.min(maxScale, Math.max(minScale, speed / refSpeed)) : 1;
      const kEff = k * scale;
      if (peak <= kEff) return { class: 'normal', confidence: Math.max(0, 1 - peak / kEff) };
      // Confidence grows from 0.5 at the threshold to 1 at twice the threshold.
      return { class: 'pothole', confidence: Math.min(1, 0.5 + (peak - kEff) / (2 * kEff)) };
    },
  };
}
