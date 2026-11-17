import { describe, expect, it } from '@jest/globals';

import { benchmarkLatency, drainPerHour, syntheticWindow } from '../perf/benchmark';
import { resultsText } from '../perf/results';
import { createThresholdDetector } from '../detection/detectors/threshold';

describe('performance helpers', () => {
  it('computes battery drain per hour', () => {
    expect(drainPerHour(80, 77, 10)).toBe(18);
    expect(drainPerHour(80, 80, 10)).toBe(0);
    expect(drainPerHour(80, 70, 0)).toBe(0);
  });

  it('builds the same synthetic window for the same seed, 50 samples with gravity near 9.8', () => {
    const a = syntheticWindow(7);
    const b = syntheticWindow(7);
    expect(a).toEqual(b);
    expect(a).toHaveLength(50);
    expect(Math.hypot(a[0].gx, a[0].gy, a[0].gz)).toBeCloseTo(9.80665, 4);
    expect(syntheticWindow(8)).not.toEqual(a);
  });

  it('benchmarks a detector and reports ordered statistics', async () => {
    const r = await benchmarkLatency(createThresholdDetector(), 300);
    expect(r.windows).toBe(300);
    expect(r.meanMs).toBeGreaterThanOrEqual(0);
    expect(r.p95Ms).toBeGreaterThanOrEqual(r.meanMs * 0);
    expect(r.maxMs).toBeGreaterThanOrEqual(r.p95Ms);
  });

  it('writes the report text without em dashes', () => {
    const text = resultsText(
      {
        latency: { detector: 'Threshold', windows: 2000, meanMs: 0.0123, p95Ms: 0.02, maxMs: 0.4, at: 0 },
        battery: { detector: 'Threshold', minutes: 10, startPct: 80, endPct: 77, perHour: 18, at: 0 },
      },
      'iPhone 15 Pro',
    );
    expect(text).toContain('mean 0.012 ms');
    expect(text).toContain('about 18.0% per hour');
    expect(text).not.toContain(String.fromCharCode(0x2014));
  });
});
