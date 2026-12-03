import type { LabelClass } from '@/lib/types';

/** Window geometry. Part of the feature spec (docs/FEATURE_SPEC.md), do not change without bumping it. */
export const FS = 50;
export const WINDOW_SIZE = 50;
export const STRIDE = 25;

/** One sample as the detector sees it. a* includes gravity, g* is the gravity estimate, m/s². */
export type WindowSample = {
  t_ms: number;
  ax: number;
  ay: number;
  az: number;
  gx: number;
  gy: number;
  gz: number;
  speed_mps: number | null;
  /** Rotation rate magnitude in rad/s, for detectors that use the gyroscope. */
  gyro_rads?: number | null;
  /** Vertical and horizontal acceleration already worked out (set by the resampler, which averages them like training). */
  vert?: number;
  horiz?: number;
};

/** Feature vector, in FEATURE_NAMES order. */
export type Features = number[];

export type DetectorOutput = { class: LabelClass | 'normal'; confidence: number };

export interface Detector {
  id: string;
  name: string;
  /** Samples per window when the detector was trained on something other than the default 50. */
  windowSize?: number;
  /** Own feature extraction, when the detector does not use the 13 shared features. */
  features?(window: WindowSample[]): Features;
  /** Rebuild the training signal (100 Hz grid, pairs averaged to 50 Hz) before windowing. */
  resample?: boolean;
  /** Skip windows known to be slower than this (m/s): the detector was trained without them. */
  minSpeedMps?: number;
  predict(window: WindowSample[], features: Features): DetectorOutput;
}

/** A detection ready to queue or upload. Never contains raw samples. */
export type Detection = {
  id: string;
  drive_id: string;
  t_ms: number;
  lat: number;
  lon: number;
  class: LabelClass;
  confidence: number;
  uploaded: boolean;
  /** The server refused it (422): kept on the phone, not sent again. */
  rejected?: boolean;
  /** Local only, never sent: whether it came from a manual Detect run or from Auto mode. */
  source?: 'manual' | 'auto';
  /** Local only: which detector made it. */
  detector?: string;
};
