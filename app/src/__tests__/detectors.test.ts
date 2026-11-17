import { describe, expect, it } from '@jest/globals';

import { createForestDetector, predictForest, type ForestModel } from '../detection/detectors/forest';
import { createMockDetector } from '../detection/detectors/mock';
import { createThresholdDetector } from '../detection/detectors/threshold';
import { passesSpeedGate } from '../detection/gate';
import { computeFeatures, FEATURE_INDEX, FEATURE_NAMES } from '../detection/features';
import { summarize } from '../detection/stats';
import type { WindowSample } from '../detection/types';

/** Phone flat, gravity along z, with an optional spike in the vertical axis and a constant speed. */
function windowWith(spike: number, speed: number | null): WindowSample[] {
  return Array.from({ length: 50 }, (_, i) => ({
    t_ms: i * 20,
    ax: 0,
    ay: 0,
    az: 9.80665 + (i === 25 ? spike : 0),
    gx: 0,
    gy: 0,
    gz: 9.80665,
    speed_mps: speed,
  }));
}

describe('threshold detector', () => {
  const det = createThresholdDetector({ k: 3 });

  it('stays quiet on a smooth road and flags a spike', () => {
    expect(det.predict([], computeFeatures(windowWith(0.5, null))).class).toBe('normal');
    const hit = det.predict([], computeFeatures(windowWith(6, null)));
    expect(hit.class).toBe('pothole');
    expect(hit.confidence).toBeCloseTo(1, 6); // twice the threshold
  });

  it('gives 0.5 confidence right at the threshold', () => {
    const f = computeFeatures(windowWith(3.01, null));
    const r = det.predict([], f);
    expect(r.class).toBe('pothole');
    expect(r.confidence).toBeGreaterThanOrEqual(0.5);
    expect(r.confidence).toBeLessThan(0.51);
  });

  it('speed-adjusted threshold needs a bigger spike at higher speed', () => {
    const adj = createThresholdDetector({ k: 3, speedAdjusted: true, refSpeed: 10 });
    const slow = computeFeatures(windowWith(4, 10)); // scale 1 -> threshold 3
    const fast = computeFeatures(windowWith(4, 20)); // scale 2 -> threshold 6
    expect(adj.predict([], slow).class).toBe('pothole');
    expect(adj.predict([], fast).class).toBe('normal');
    // Without speed the plain threshold applies.
    expect(adj.predict([], computeFeatures(windowWith(4, null))).class).toBe('pothole');
  });

  it('clamps the speed scale', () => {
    const adj = createThresholdDetector({ k: 3, speedAdjusted: true, refSpeed: 10, maxScale: 2, minScale: 0.5 });
    expect(adj.predict([], computeFeatures(windowWith(6.5, 200))).class).toBe('pothole'); // scale capped at 2 -> 6
    expect(adj.predict([], computeFeatures(windowWith(1.6, 0.1))).class).toBe('pothole'); // scale floored at 0.5 -> 1.5
  });
});

describe('mock detector', () => {
  it('reports a pothole every Nth window', () => {
    const det = createMockDetector(3);
    const out = Array.from({ length: 6 }, () => det.predict([], []).class);
    expect(out).toEqual(['normal', 'normal', 'pothole', 'normal', 'normal', 'pothole']);
  });
});

describe('forest detector', () => {
  // Two stumps on abs_max: <= 0 after scaling goes to normal, otherwise pothole.
  const stump = (probs: [number[], number[]]) => ({
    children_left: [1, -1, -1],
    children_right: [2, -1, -1],
    feature: [FEATURE_INDEX.abs_max, -2, -2],
    threshold: [0, -2, -2],
    value: [[1, 1], probs[0], probs[1]],
  });
  const model: ForestModel = {
    classes: ['normal', 'pothole'],
    mean: FEATURE_NAMES.map(() => 0),
    scale: FEATURE_NAMES.map(() => 1),
    trees: [stump([[9, 1], [1, 9]]), stump([[8, 2], [3, 7]])],
  };
  // Make abs_max the only thing that matters, centred at 2 m/s².
  model.mean[FEATURE_INDEX.abs_max] = 2;

  it('averages tree probabilities and standardises features', () => {
    const quiet = Array.from(FEATURE_NAMES, () => 0);
    quiet[FEATURE_INDEX.abs_max] = 1; // below the mean -> left leaf
    const loud = quiet.slice();
    loud[FEATURE_INDEX.abs_max] = 6;
    const q = predictForest(model, quiet);
    const l = predictForest(model, loud);
    expect(q.class).toBe('normal');
    expect(q.confidence).toBeCloseTo((0.9 + 0.8) / 2, 9);
    expect(l.class).toBe('pothole');
    expect(l.confidence).toBeCloseTo((0.9 + 0.7) / 2, 9);
  });

  it('works through the Detector interface', () => {
    const det = createForestDetector(model);
    const f = computeFeatures(windowWith(8, null));
    expect(det.predict([], f).class).toBe('pothole');
  });
});


describe('latency summary', () => {
  it('computes mean, p95 and max', () => {
    const s = summarize(Array.from({ length: 100 }, (_, i) => i + 1));
    expect(s.mean).toBeCloseTo(50.5, 9);
    expect(s.p95).toBe(95);
    expect(s.max).toBe(100);
  });
  it('is zero for no samples', () => {
    expect(summarize([])).toEqual({ mean: 0, p95: 0, max: 0 });
  });
});


describe('speed gate', () => {
  it('passes everything with no gate, and only moving windows with one', () => {
    expect(passesSpeedGate(0, undefined)).toBe(true);
    expect(passesSpeedGate(0, 5.5)).toBe(false);
    expect(passesSpeedGate(5.4, 5.5)).toBe(false);
    expect(passesSpeedGate(5.5, 5.5)).toBe(true);
    expect(passesSpeedGate(20, 5.5)).toBe(true);
  });
});
