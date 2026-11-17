import { describe, expect, it } from '@jest/globals';
import { applyLabels, forwardFillGps, haversineKm, meanStd, nearestIndex, RateMeter, SensorClock } from '../recording/align';
import type { GpsFix, Sample } from '../lib/types';

const sample = (t: number): Sample => ({ t_ms: t, ax: 0, ay: 0, az: 9.8, gx: 0, gy: 0, gz: 9.8 });

describe('SensorClock', () => {
  it('maps second-based timestamps onto wall time', () => {
    const c = new SensorClock();
    expect(c.toWallMs(100.0, 1_000_000)).toBe(1_000_000);
    expect(c.toWallMs(100.02, 9_999_999)).toBeCloseTo(1_000_020, 3);
    expect(c.toWallMs(101.0, 0)).toBeCloseTo(1_001_000, 3);
  });
  it('detects millisecond timestamps', () => {
    const c = new SensorClock();
    c.toWallMs(5000, 1_000_000);
    expect(c.toWallMs(5020, 0)).toBe(1_000_020);
  });
  it('falls back to now when no timestamp', () => {
    expect(new SensorClock().toWallMs(undefined, 42)).toBe(42);
  });
});

describe('RateMeter', () => {
  it('measures 50 Hz', () => {
    const m = new RateMeter(5000);
    for (let i = 0; i <= 250; i++) m.tick(i * 20);
    expect(m.hz()).toBeCloseTo(50, 5);
  });
});

describe('forwardFillGps', () => {
  const fixes: GpsFix[] = [
    { t_ms: 1000, lat: 1, lon: 2, speed_mps: 10, acc_m: 5 },
    { t_ms: 2000, lat: 3, lon: 4, speed_mps: 11, acc_m: 6 },
  ];
  it('uses the latest fix not newer than the sample', () => {
    const rows = forwardFillGps([sample(500), sample(1000), sample(1999), sample(2500)], fixes);
    expect(rows.map((r) => r.lat)).toEqual([null, 1, 1, 3]);
    expect(rows[3].speed_mps).toBe(11);
  });
  it('drops stale fixes', () => {
    const rows = forwardFillGps([sample(9000)], fixes, 5000);
    expect(rows[0].lat).toBeNull();
  });
});

describe('labels', () => {
  it('nearestIndex picks the closest time', () => {
    const t = [0, 20, 40, 60];
    expect(nearestIndex(t, 29)).toBe(1);
    expect(nearestIndex(t, 31)).toBe(2);
    expect(nearestIndex(t, -5)).toBe(0);
    expect(nearestIndex(t, 999)).toBe(3);
    expect(nearestIndex([], 1)).toBe(-1);
  });
  it('applyLabels writes onto the nearest row within range only', () => {
    const rows = forwardFillGps([0, 20, 40].map(sample), []);
    applyLabels(rows, [
      { t_ms: 22, label: 'pothole' },
      { t_ms: 500, label: 'manhole' },
    ]);
    expect(rows.map((r) => r.label)).toEqual(['', 'pothole', '']);
  });
});

describe('geo + calibration', () => {
  it('haversine ~111 km per degree of latitude', () => {
    expect(haversineKm(33, 35, 34, 35)).toBeCloseTo(111.19, 1);
  });
  it('meanStd of a still phone', () => {
    const { mean, std } = meanStd([
      [0, 0, 9.8],
      [0, 0, 9.8],
    ]);
    expect(mean).toEqual([0, 0, 9.8]);
    expect(std).toBe(0);
  });
});
