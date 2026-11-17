import { describe, expect, it } from '@jest/globals';

import { buildRoute, regionFor } from '../storage/route';

/** About 11 m of latitude per 0.0001 degree. */
const along = (n: number, stepDeg = 0.0001) => Array.from({ length: n }, (_, i) => ({ lat: 33.9 + i * stepDeg, lon: 35.5 }));

describe('buildRoute', () => {
  it('keeps a point only when the car moved far enough', () => {
    // Positions 1 m apart: only about every sixth one is kept.
    const rows = along(61, 0.000009);
    const r = buildRoute(rows, 6);
    expect(r.length).toBeGreaterThan(5);
    expect(r.length).toBeLessThan(15);
  });

  it('skips samples without a position', () => {
    const r = buildRoute([{ lat: null, lon: null }, ...along(3), { lat: null, lon: 35.5 }]);
    expect(r).toHaveLength(3);
  });

  it('thins a long path evenly and keeps both ends', () => {
    const rows = along(2000);
    const r = buildRoute(rows, 1, 100);
    expect(r).toHaveLength(100);
    expect(r[0]).toEqual([rows[0].lat, rows[0].lon]);
    expect(r[99]).toEqual([rows[1999].lat, rows[1999].lon]);
  });
});

describe('regionFor', () => {
  it('centres on the path with padding and a minimum size', () => {
    const reg = regionFor([[33.9, 35.5], [34.0, 35.6]])!;
    expect(reg.latitude).toBeCloseTo(33.95, 6);
    expect(reg.longitude).toBeCloseTo(35.55, 6);
    expect(reg.latitudeDelta).toBeCloseTo(0.1 * 1.35, 6);
    expect(regionFor([[33.9, 35.5]])!.latitudeDelta).toBe(0.003);
    expect(regionFor([])).toBeNull();
  });
});
