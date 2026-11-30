export const LABEL_CLASSES = ['pothole', 'speed_bump', 'manhole', 'rough', 'other'] as const;
export type LabelClass = (typeof LABEL_CLASSES)[number];

/** One accelerometer sample, already mapped to wall-clock milliseconds. */
export type Sample = {
  t_ms: number;
  /** Acceleration including gravity, m/s². */
  ax: number;
  ay: number;
  az: number;
  /** Gravity estimate (including − user acceleration), m/s². */
  gx: number;
  gy: number;
  gz: number;
  /** Rotation rate, rad/s (DeviceMotion alpha, beta, gamma). Absent in drives recorded before this was added. */
  wx?: number | null;
  wy?: number | null;
  wz?: number | null;
};

export type GpsFix = {
  t_ms: number;
  lat: number;
  lon: number;
  speed_mps: number | null;
  acc_m: number | null;
};

/** A row of data.csv: sample + forward-filled GPS + label (if a tap aligned to it). */
export type Row = Sample & {
  lat: number | null;
  lon: number | null;
  speed_mps: number | null;
  gps_acc_m: number | null;
  label: LabelClass | '';
};

/** A passenger tap. lat/lon = latest GPS fix at tap time (null if none in the last 5 s), so the map never parses data.csv. */
export type LabelEvent = { t_ms: number; label: LabelClass; lat?: number | null; lon?: number | null };

export type DriveMeta = {
  drive_id: string;
  route_name: string;
  car: string;
  mount: string;
  phone_model: string;
  os_version: string;
  app_version: string;
  started_at: string;
  ended_at: string | null;
  recovered: boolean;
  requested_hz: number;
  measured_hz: number | null;
  calib_gravity: [number, number, number] | null;
  calib_std: number | null;
  n_samples: number;
  n_gaps: number;
  n_labels_by_class: Record<LabelClass, number>;
  distance_km: number;
  /** True for a drive made by Auto mode: short clips around detections, labelled by the model. */
  auto?: boolean;
  detector?: string;
};

export type PointSource = 'label' | 'detection' | 'merged';

export type MapPoint = {
  id: string;
  lat: number;
  lon: number;
  class: LabelClass;
  confidence: number;
  confirmations: number;
  source: PointSource;
  first_seen: string;
  last_seen: string;
  drive_id?: string;
  /** True for made-up points shown before a server is set. */
  sample?: boolean;
};

export const emptyCounts = (): Record<LabelClass, number> => ({
  pothole: 0,
  speed_bump: 0,
  manhole: 0,
  rough: 0,
  other: 0,
});
