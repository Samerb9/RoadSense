import { describe, expect, it } from '@jest/globals';

import { createRoadsenseDetector } from '../detection/roadsense/detector';
import { benchmarkLatency } from '../perf/benchmark';

/**
 * Times features plus prediction for the RoadSense detector over 2000 synthetic windows, on whatever machine runs
 * the tests (under jest, with a 1 ms timer, so it overstates the cost). This is a laptop number, not the phone's: the phone's figure comes from the Performance screen
 * (docs/evidence/latency.md). It guards against a change that makes the per-window work slow.
 */
describe('RoadSense per-window latency (development machine)', () => {
  it('stays far below the 500 ms between windows', async () => {
    const r = await benchmarkLatency(createRoadsenseDetector(), 2000);
    console.log(`RoadSense latency on this machine: mean ${r.meanMs.toFixed(3)} ms, p95 ${r.p95Ms.toFixed(3)} ms, max ${r.maxMs.toFixed(3)} ms over ${r.windows} windows`);
    expect(r.p95Ms).toBeLessThan(25);
  }, 60_000);
});
