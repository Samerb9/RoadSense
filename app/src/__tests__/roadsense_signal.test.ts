import { describe, expect, it } from '@jest/globals';
import fs from 'fs';
import path from 'path';

import { createRoadsenseDetector, roadsenseProbabilities } from '../detection/roadsense/detector';
import { Resampler } from '../detection/roadsense/resample';
import type { WindowSample } from '../detection/types';
import { SlidingWindow } from '../detection/windowing';

const dir = path.join(__dirname, '../../../ml/inference/examples');

function load() {
  const rows = fs.readFileSync(path.join(dir, 'recording_example.csv'), 'utf8').trim().split('\n').slice(1).map((l) => l.split(',').map(Number));
  return rows;
}
function expected() {
  const lines = fs.readFileSync(path.join(dir, 'recording_example_expected.csv'), 'utf8').trim().split('\n');
  const h = lines[0].split(',');
  const col = (n: string) => h.indexOf(n);
  return lines.slice(1).map((l) => {
    const c = l.split(',');
    return { t: Number(c[col('t_start')]), pp: Number(c[col('p_pothole')]), ps: Number(c[col('p_speed_bump')]), label: c[col('label')] };
  });
}

/** The recording as a phone would deliver it: every second 100 Hz row, with 3 ms of timing jitter. */
function phoneStream(full = false): WindowSample[] {
  return load()
    .filter((_, i) => full || i % 2 === 0)
    .map((r, i) => {
      const [t, ux, uy, uz, gx, gy, gz, wx, wy, wz] = r;
      const jitter = full ? 0 : ((i * 7919) % 7) - 3;
      return { t_ms: t * 1000 + jitter, ax: gx + ux, ay: gy + uy, az: gz + uz, gx, gy, gz, speed_mps: 10, gyro_rads: Math.hypot(wx, wy, wz) };
    });
}

function run(resample: boolean, full = false) {
  const det = createRoadsenseDetector();
  const sw = new SlidingWindow(125, 25);
  const rs = new Resampler();
  const out: { t: number; pp: number; ps: number }[] = [];
  const handle = (w: WindowSample[] | null) => {
    if (!w) return;
    const p = roadsenseProbabilities(det.features!(w));
    out.push({ t: w[0].t_ms / 1000, pp: p[1], ps: p[2] });
  };
  for (const s of phoneStream(full)) {
    if (resample) rs.push(s).out.forEach((o) => handle(sw.push(o)));
    else handle(sw.push(s));
  }
  return out;
}


function error(got: { t: number; pp: number; ps: number }[]) {
  const exp = expected();
  let sum = 0;
  let n = 0;
  let worst = 0;
  for (const e of exp) {
    const g = got.find((x) => Math.abs(x.t - e.t) < 0.03);
    if (!g) continue;
    const d = Math.abs(g.pp - e.pp) + Math.abs(g.ps - e.ps);
    sum += d;
    worst = Math.max(worst, d);
    n++;
  }
  return { n, mean: sum / n, worst };
}

describe('signal matching on the example recording', () => {
  it('compares raw 50 Hz with the resampled stream', () => {
    const raw = error(run(false));
    const res = error(run(true));
    console.log('raw', raw, 'resampled', res);
    expect(res.n).toBeGreaterThan(150);
    expect(res.mean).toBeLessThanOrEqual(raw.mean);
  });

  it('reproduces the training pipeline exactly from the original 100 Hz samples', () => {
    const e = error(run(true, true));
    console.log('100 Hz in', e);
    expect(e.n).toBeGreaterThan(180);
    expect(e.worst).toBeLessThan(1e-3);
  });
});
