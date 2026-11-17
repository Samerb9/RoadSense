/// <reference types="node" />
import { describe, expect, it } from '@jest/globals';
import fs from 'fs';
import path from 'path';

import { computeFeatures, FEATURE_NAMES } from '../detection/features';
import { verticalAccel } from '../detection/vertical';
import type { WindowSample } from '../detection/types';

// spec/test_vectors.json is written by spec/features_ref.py. The app must match it.
const vectors = JSON.parse(fs.readFileSync(path.join(__dirname, '../../../spec/test_vectors.json'), 'utf8')) as {
  feature_names: string[];
  n: number;
  windows: { kind: string; samples: (number | null)[][]; features: number[] }[];
};

const toWindow = (rows: (number | null)[][]): WindowSample[] =>
  rows.map((r, i) => ({
    t_ms: i * 20,
    ax: r[0]!,
    ay: r[1]!,
    az: r[2]!,
    gx: r[3]!,
    gy: r[4]!,
    gz: r[5]!,
    speed_mps: r[6],
  }));

describe('feature spec', () => {
  it('uses the same feature names and order as the Python reference', () => {
    expect([...FEATURE_NAMES]).toEqual(vectors.feature_names);
  });

  it('matches every test vector within 1e-6', () => {
    expect(vectors.windows.length).toBeGreaterThanOrEqual(30);
    for (const w of vectors.windows) {
      const got = computeFeatures(toWindow(w.samples));
      expect(got).toHaveLength(w.features.length);
      got.forEach((value, i) => {
        const tol = 1e-6 * Math.max(1, Math.abs(w.features[i]));
        expect(Math.abs(value - w.features[i])).toBeLessThanOrEqual(tol);
      });
    }
  });

  it('gives zero vertical acceleration for a phone at rest in any orientation', () => {
    const g = [3.1, -4.2, 8.0];
    const mag = Math.hypot(g[0], g[1], g[2]);
    const rest: WindowSample[] = Array.from({ length: 50 }, (_, i) => ({
      t_ms: i * 20,
      ax: g[0],
      ay: g[1],
      az: g[2],
      gx: g[0],
      gy: g[1],
      gz: g[2],
      speed_mps: null,
    }));
    expect(mag).toBeGreaterThan(0);
    for (const v of verticalAccel(rest)) expect(Math.abs(v)).toBeLessThan(1e-9);
    const f = computeFeatures(rest);
    expect(f[1]).toBeCloseTo(0, 9); // std
    expect(f[10]).toBe(0); // skew falls back to 0 for a flat signal
    expect(f[12]).toBe(0); // no speed
  });
});
