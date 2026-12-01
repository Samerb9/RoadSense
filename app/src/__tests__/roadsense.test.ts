import { describe, expect, it } from '@jest/globals';

import { createRoadsenseDetector, HIT_CUTOFF, hitCutoffForK, roadsenseProbabilities } from '../detection/roadsense/detector';
import { RS_FEATURES, RS_WINDOW, rsFeaturesFromSignals, windowSignals } from '../detection/roadsense/features';
import { SlidingWindow } from '../detection/windowing';
import type { WindowSample } from '../detection/types';
import windows from './fixtures/roadsense_windows.json';

type Fixture = {
  vert: number[];
  horiz: number[];
  gyro: number[];
  expected_features: Record<string, number>;
  expected_probabilities: { p_normal: number; p_pothole: number; p_speed_bump: number };
  expected_label: string;
};

describe('RoadSense model parity with ml/inference (windows_50hz.json)', () => {
  const fx = windows as Fixture[];

  it('has the 20 reference windows of 125 samples', () => {
    expect(fx).toHaveLength(20);
    expect(fx[0].vert).toHaveLength(RS_WINDOW);
  });

  it.each(fx.map((w, i) => [i, w] as const))('window %i: features, probabilities and label match', (_i, w) => {
    const f = rsFeaturesFromSignals(w.vert, w.horiz, w.gyro);
    RS_FEATURES.forEach((name, k) => expect(f[k]).toBeCloseTo(w.expected_features[name], 6));
    const p = roadsenseProbabilities(f);
    expect(p[0]).toBeCloseTo(w.expected_probabilities.p_normal, 6);
    expect(p[1]).toBeCloseTo(w.expected_probabilities.p_pothole, 6);
    expect(p[2]).toBeCloseTo(w.expected_probabilities.p_speed_bump, 6);
    expect(createRoadsenseDetector().predict([], f).class).toBe(w.expected_label);
  });
});

describe('RoadSense signals from app samples', () => {
  it('recovers the vertical signal and gyro magnitude from raw samples in any orientation', () => {
    const g = [3, -4, -8.5];
    const gn = Math.hypot(...g);
    const e = g.map((x) => x / gn);
    const vert = Array.from({ length: RS_WINDOW }, (_, i) => Math.sin(i / 5) * 2);
    const w: WindowSample[] = vert.map((v, i) => ({
      t_ms: i * 20,
      // Acceleration including gravity = gravity vector + user acceleration along it.
      ax: g[0] + v * e[0],
      ay: g[1] + v * e[1],
      az: g[2] + v * e[2],
      gx: g[0],
      gy: g[1],
      gz: g[2],
      speed_mps: 10,
      gyro_rads: 0.2,
    }));
    const s = windowSignals(w);
    s.v.forEach((x, i) => expect(x).toBeCloseTo(vert[i], 9));
    s.h.forEach((x) => expect(x).toBeCloseTo(0, 9));
    expect(s.g[0]).toBe(0.2);
  });

  it('is a 125-sample window slid every 25 samples', () => {
    const d = createRoadsenseDetector();
    expect(d.windowSize).toBe(125);
    const sw = new SlidingWindow(d.windowSize, 25);
    let emitted = 0;
    for (let i = 0; i < 125 + 50; i++) if (sw.push({ t_ms: i, ax: 0, ay: 0, az: 0, gx: 0, gy: 0, gz: 1, speed_mps: null })) emitted++;
    expect(emitted).toBe(3);
  });
});

describe('RoadSense sensitivity cut-off', () => {
  const fx = windows as { vert: number[]; horiz: number[]; gyro: number[] }[];
  const feats = fx.map((w) => rsFeaturesFromSignals(w.vert, w.horiz, w.gyro));

  it('maps the three sensitivity levels to the cut-offs from the held-out sweep', () => {
    expect([5, 3, 2].map(hitCutoffForK)).toEqual([0.75, 0.65, 0.55]);
    expect(HIT_CUTOFF.low).toBeGreaterThan(HIT_CUTOFF.medium);
    expect(HIT_CUTOFF.medium).toBeGreaterThan(HIT_CUTOFF.high);
  });

  it('a higher cut-off never flags more windows than a lower one', () => {
    const count = (c: number) => feats.filter((f) => createRoadsenseDetector(undefined, c).predict([], f).class !== 'normal').length;
    expect(count(0.75)).toBeLessThanOrEqual(count(0.65));
    expect(count(0.65)).toBeLessThanOrEqual(count(0.55));
  });

  it('keeps the most likely class when no cut-off is given, and reports hits only above the cut-off', () => {
    feats.forEach((f, i) => {
      const p = roadsenseProbabilities(f);
      const out = createRoadsenseDetector(undefined, 0.65).predict([], f);
      expect(out.class !== 'normal').toBe(p[1] + p[2] >= 0.65);
      expect(createRoadsenseDetector().predict([], f).class).toBe((windows as { expected_label: string }[])[i].expected_label);
    });
  });
});
