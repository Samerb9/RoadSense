import { describe, expect, it } from '@jest/globals';

import { createRoadsenseDetector, roadsenseProbabilities } from '../detection/roadsense/detector';
import { Resampler } from '../detection/roadsense/resample';
import type { WindowSample } from '../detection/types';
import { SlidingWindow } from '../detection/windowing';

/** A phone riding in a car at 50 Hz, in any orientation, with road noise and an optional jolt at `at` seconds. */
function drive(seconds: number, jolt?: { at: number; peak: number }): WindowSample[] {
  let x = 12345;
  const rnd = () => ((x = (x * 1664525 + 1013904223) % 4294967296) / 4294967296) - 0.5;
  const g = [2.5, -3, -9]; // tilted mount
  const gn = Math.hypot(...g);
  const e = g.map((c) => c / gn);
  return Array.from({ length: seconds * 50 }, (_, i) => {
    const t = i / 50;
    let v = rnd() * 0.5;
    if (jolt && t >= jolt.at) {
      const s = t - jolt.at;
      v += jolt.peak * Math.exp(-s * 12) * Math.cos(s * 2 * Math.PI * 8);
    }
    return { t_ms: i * 20, ax: g[0] + v * e[0], ay: g[1] + v * e[1], az: g[2] + v * e[2], gx: g[0], gy: g[1], gz: g[2], speed_mps: 10, gyro_rads: 0.05 + Math.abs(rnd()) * 0.1 };
  });
}

function windows(samples: WindowSample[]) {
  const det = createRoadsenseDetector();
  const sw = new SlidingWindow(125, 25);
  const rs = new Resampler();
  const out: { cls: string; p: number[] }[] = [];
  for (const s of samples) {
    for (const o of rs.push(s).out) {
      const w = sw.push(o);
      if (w) out.push({ cls: det.predict(w, det.features!(w)).class, p: roadsenseProbabilities(det.features!(w)) });
    }
  }
  return out;
}

describe('RoadSense on made-up drives', () => {
  it('stays quiet on a smooth road in a tilted mount', () => {
    const w = windows(drive(60));
    expect(w.filter((x) => x.cls !== 'normal').length / w.length).toBeLessThan(0.05);
  });

  it('flags windows that contain a hard jolt', () => {
    const w = windows(drive(30, { at: 15, peak: 8 }));
    // Windows that include the jolt (about 5 of them) should mostly be hits.
    const hits = w.filter((x) => x.cls !== 'normal').length;
    expect(hits).toBeGreaterThanOrEqual(3);
    expect(hits).toBeLessThanOrEqual(8);
  });
});
