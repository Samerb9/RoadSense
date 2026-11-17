import { describe, expect, it } from '@jest/globals';

import { decimate, windowRange } from '../review/decimate';
import { addLabel, locate, moveLabel, removeLabel, retypeLabel } from '../review/edit';
import type { LabelEvent, Row } from '../lib/types';

const row = (t: number, lat: number | null): Row => ({ t_ms: t, ax: 0, ay: 0, az: 9.8, gx: 0, gy: 0, gz: 9.8, lat, lon: lat, speed_mps: null, gps_acc_m: null, label: '' });

describe('decimate', () => {
  it('keeps the spike of every bucket', () => {
    const v = new Array(1000).fill(0);
    v[137] = 9;
    v[802] = -7;
    const d = decimate(v, 10);
    expect(d.min).toHaveLength(10);
    expect(Math.max(...d.max)).toBe(9);
    expect(Math.min(...d.min)).toBe(-7);
  });

  it('handles short and empty input', () => {
    expect(decimate([], 10)).toEqual({ min: [0], max: [0] });
    const d = decimate([1, 2, 3], 10);
    expect(d.max).toEqual([1, 2, 3]);
  });
});

describe('windowRange', () => {
  const times = Array.from({ length: 1000 }, (_, i) => i * 20); // 20 s at 50 Hz
  it('centres a 10 s window and clamps at the ends', () => {
    const mid = windowRange(times, 10_000, 10_000);
    expect(times[mid.from]).toBe(5000);
    expect(times[mid.to - 1]).toBeLessThanOrEqual(15_000);
    const start = windowRange(times, 0, 10_000);
    expect(start.from).toBe(0);
    expect(times[start.to - 1]).toBeLessThanOrEqual(10_000);
    const end = windowRange(times, 19_980, 10_000);
    expect(times[end.to - 1]).toBe(19_980);
    expect(times[end.from]).toBeGreaterThanOrEqual(9_980);
  });
});

describe('label edits', () => {
  const base: LabelEvent[] = [
    { t_ms: 1000, label: 'pothole', lat: 1, lon: 1 },
    { t_ms: 3000, label: 'manhole', lat: 2, lon: 2 },
  ];

  it('adds in time order', () => {
    expect(addLabel(base, { t_ms: 2000, label: 'rough' }).map((l) => l.t_ms)).toEqual([1000, 2000, 3000]);
  });
  it('removes by index and retypes by index', () => {
    expect(removeLabel(base, 0).map((l) => l.label)).toEqual(['manhole']);
    expect(retypeLabel(base, 1, 'speed_bump')[1].label).toBe('speed_bump');
    expect(base[1].label).toBe('manhole'); // the original list is untouched
  });
  it('moves a label past another and reports its new index', () => {
    const r = moveLabel(base, 0, { ...base[0], t_ms: 4000 });
    expect(r.list.map((l) => l.t_ms)).toEqual([3000, 4000]);
    expect(r.index).toBe(1);
  });
  it('takes the position from the nearest sample', () => {
    const rows = [row(0, 10), row(20, 11), row(40, 12)];
    expect(locate(rows, { t_ms: 33, label: 'pothole' })).toMatchObject({ lat: 12, lon: 12 });
    expect(locate([], { t_ms: 1, label: 'pothole' })).toMatchObject({ lat: null, lon: null });
  });
});
