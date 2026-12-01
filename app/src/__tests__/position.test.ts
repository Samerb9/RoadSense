import { describe, expect, it } from '@jest/globals';

import { FixTrack } from '../detection/position';

const fix = (t: number, lat: number, lon = 35.5) => ({ t_ms: t, lat, lon, speed_mps: 15, acc_m: 5 });

describe('FixTrack', () => {
  it('interpolates the position between the two fixes around a time', () => {
    const tr = new FixTrack();
    tr.push(fix(0, 33.9));
    tr.push(fix(1000, 33.9 + 0.0002)); // about 22 m north in 1 s
    const p = tr.at(500)!;
    expect(p.lat).toBeCloseTo(33.9 + 0.0001, 8);
  });

  it('puts a jolt 2 s before the end of a window about 30 m behind the end position at 15 m/s', () => {
    const tr = new FixTrack();
    for (let i = 0; i <= 4; i++) tr.push(fix(i * 1000, 33.9 + i * 0.000135)); // 15 m a second
    const atEnd = tr.at(4000)!;
    const atJolt = tr.at(2000)!;
    const metres = (atEnd.lat - atJolt.lat) * 111_320;
    expect(metres).toBeGreaterThan(29);
    expect(metres).toBeLessThan(31);
  });

  it('uses the nearest fix outside the known range and returns null with none', () => {
    const tr = new FixTrack();
    expect(tr.at(0)).toBeNull();
    tr.push(fix(1000, 33.9));
    tr.push(fix(2000, 33.91));
    expect(tr.at(0)).toEqual({ lat: 33.9, lon: 35.5 });
    expect(tr.at(9000)).toEqual({ lat: 33.91, lon: 35.5 });
  });

  it('keeps only the recent fixes and ignores a fix older than the last one', () => {
    const tr = new FixTrack(3000);
    for (let i = 0; i < 10; i++) tr.push(fix(i * 1000, 33.9 + i * 0.0001));
    tr.push(fix(2000, 40)); // out of order: ignored
    expect(tr.at(9000)!.lat).toBeCloseTo(33.9009, 6);
    expect(tr.at(5000)!.lat).toBeCloseTo(33.9 + 0.0006, 6); // 5 s ago is before the first kept fix (6 s): nearest kept
  });
});
