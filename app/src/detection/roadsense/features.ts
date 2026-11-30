import type { Features, WindowSample } from '../types';

/**
 * The 16 window features of Samer's final model (ml/inference/features.py). The model was trained on
 * 2.5 s windows (125 samples at 50 Hz), so the constants below must not change.
 */
export const RS_FS = 50;
export const RS_WINDOW = 125;
export const RS_STRIDE = 25;

export const RS_FEATURES = [
  'v_std', 'v_max', 'v_min', 'v_absmax', 'v_kurt', 'v_skew', 'v_jerk_max', 'v_first_sign',
  'v_e_0_3', 'v_e_3_10', 'v_e_10_25', 'peak_gap_s', 'h_std', 'h_max', 'gyro_std', 'gyro_max',
] as const;

const std = (x: number[], mean: number) => Math.sqrt(x.reduce((a, b) => a + (b - mean) ** 2, 0) / x.length);

/** Vertical and horizontal acceleration of one sample (gravity removed), m/s². */
export function verticalHorizontal(s: WindowSample): { v: number; h: number } {
  const gn = Math.hypot(s.gx, s.gy, s.gz);
  // User acceleration = acceleration including gravity minus the gravity vector.
  const ux = s.ax - s.gx;
  const uy = s.ay - s.gy;
  const uz = s.az - s.gz;
  if (gn <= 0) return { v: 0, h: Math.hypot(ux, uy, uz) };
  const ex = s.gx / gn;
  const ey = s.gy / gn;
  const ez = s.gz / gn;
  const v = ux * ex + uy * ey + uz * ez;
  return { v, h: Math.hypot(ux - v * ex, uy - v * ey, uz - v * ez) };
}

/** Vertical, horizontal and rotation-rate signals of a window of app samples. */
export function windowSignals(window: WindowSample[]) {
  const n = window.length;
  const v = new Array<number>(n);
  const h = new Array<number>(n);
  const g = new Array<number>(n);
  for (let i = 0; i < n; i++) {
    const s = window[i];
    if (s.vert != null && s.horiz != null) {
      v[i] = s.vert;
      h[i] = s.horiz;
    } else {
      const r = verticalHorizontal(s);
      v[i] = r.v;
      h[i] = r.h;
    }
    g[i] = s.gyro_rads ?? 0;
  }
  return { v, h, g };
}

/** The 16 features from one window's vertical, horizontal and gyro-magnitude signals. */
export function rsFeaturesFromSignals(v: number[], h: number[], g: number[]): Features {
  const n = v.length;
  const mean = v.reduce((a, b) => a + b, 0) / n;
  let m2 = 0;
  let m3 = 0;
  let m4 = 0;
  let vmax = -Infinity;
  let vmin = Infinity;
  let absMax = 0;
  for (const x of v) {
    const d = x - mean;
    m2 += d * d;
    m3 += d * d * d;
    m4 += d * d * d * d;
    if (x > vmax) vmax = x;
    if (x < vmin) vmin = x;
    if (Math.abs(x) > absMax) absMax = Math.abs(x);
  }
  m2 /= n;
  m3 /= n;
  m4 /= n;
  // scipy.stats.skew / kurtosis (biased, Fisher): 0 when there is no spread.
  const skew = m2 > 0 ? m3 / Math.pow(m2, 1.5) : 0;
  const kurt = m2 > 0 ? m4 / (m2 * m2) - 3 : 0;

  let jerk = 0;
  for (let i = 0; i < n - 1; i++) jerk = Math.max(jerk, Math.abs(v[i + 1] - v[i]) * RS_FS);

  // Band power from the DFT of the mean-removed signal, bins at k * (1 / (n * dt)) like numpy.rfftfreq.
  const unit = 1.0 / (n * (1 / RS_FS));
  let e03 = 0;
  let e310 = 0;
  let e1025 = 0;
  for (let k = 0; k <= Math.floor(n / 2); k++) {
    const f = k * unit;
    if (f < 0.3 || f >= 25.1) continue;
    let re = 0;
    let im = 0;
    const w = (-2 * Math.PI * k) / n;
    for (let t = 0; t < n; t++) {
      const d = v[t] - mean;
      re += d * Math.cos(w * t);
      im += d * Math.sin(w * t);
    }
    const p = (re * re + im * im) / n;
    if (f < 3) e03 += p;
    else if (f < 10) e310 += p;
    else e1025 += p;
  }

  let p1 = 0;
  for (let i = 1; i < n; i++) if (Math.abs(v[i]) > Math.abs(v[p1])) p1 = i;
  const minGap = Math.floor(0.25 * RS_FS);
  let p2 = -1;
  for (let i = 0; i < n; i++) {
    if (Math.abs(i - p1) > minGap && (p2 < 0 || Math.abs(v[i]) > Math.abs(v[p2]))) p2 = i;
  }
  const gap = p2 < 0 ? 0 : Math.abs(p2 - p1) / RS_FS;

  let firstSign = 0;
  for (let i = 0; i < n; i++) {
    if (Math.abs(v[i]) > 0.5 * absMax) {
      firstSign = Math.sign(v[i]);
      break;
    }
  }

  const hMean = h.reduce((a, b) => a + b, 0) / n;
  const gMean = g.reduce((a, b) => a + b, 0) / n;
  return [
    std(v, mean), vmax, vmin, absMax, kurt, skew, jerk, firstSign,
    e03, e310, e1025, gap,
    std(h, hMean), Math.max(...h), std(g, gMean), Math.max(...g),
  ];
}

export function rsFeatures(window: WindowSample[]): Features {
  const { v, h, g } = windowSignals(window);
  return rsFeaturesFromSignals(v, h, g);
}
