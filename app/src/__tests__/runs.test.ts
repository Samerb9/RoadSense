import { describe, expect, it } from '@jest/globals';

import { RunMerger } from '../detection/runs';

describe('one alert per run of flagged windows', () => {
  it('reports the first flagged window of a train and none of the following ones', () => {
    const r = new RunMerger();
    // windows are 0.5 s apart: a jolt flagged by five in a row, then 6 s of nothing, then another
    const flagged = [10_000, 10_500, 11_000, 11_500, 12_000, 18_000, 18_500];
    expect(flagged.map((t) => r.push(t))).toEqual([true, false, false, false, false, true, false]);
  });

  it('keeps one run going through a long rough stretch', () => {
    const r = new RunMerger();
    const train = Array.from({ length: 40 }, (_, i) => 1_000 + i * 500);
    expect(train.filter((t) => r.push(t))).toEqual([1_000]);
  });

  it('starts a new run when the gap reaches 1.5 s, and resets for a new drive', () => {
    const r = new RunMerger();
    // a gap of 1.4 s inside a run, then exactly 1.5 s after the previous flagged window
    expect([r.push(0), r.push(1_400), r.push(2_900)]).toEqual([true, false, true]);
    r.reset();
    expect(r.push(2_950)).toBe(true);
  });
});
