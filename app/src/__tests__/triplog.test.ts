import { describe, expect, it } from '@jest/globals';

import { drainPerHourOrNull, tripsToCsv, type TripLogEntry } from '../perf/triplog';

describe('trip log', () => {
  it('quotes battery drain per hour only for long runs that were not charging', () => {
    expect(drainPerHourOrNull(80, 74, 3_600_000, false)).toBe(6);
    expect(drainPerHourOrNull(80, 79, 30 * 60_000, false)).toBe(2);
    expect(drainPerHourOrNull(80, 79, 5 * 60_000, false)).toBeNull();
    expect(drainPerHourOrNull(80, 90, 3_600_000, true)).toBeNull();
    expect(drainPerHourOrNull(null, 70, 3_600_000, false)).toBeNull();
  });

  it('writes a header and one row per run, empty cells for missing values', () => {
    const e: TripLogEntry = {
      started_at: 'a', ended_at: 'b', source: 'auto', detector: 'roadsense', minutes: 20, hz: 50, windows: 2400, detections: 7,
      skipped_no_gps: 0, latency_mean_ms: 0.8, latency_p95_ms: 0.9, latency_max_ms: 2, battery_start_pct: 80, battery_end_pct: null,
      battery_per_hour: null, charging: false, app_version: '1.0.0',
    };
    const lines = tripsToCsv([e]).trim().split('\n');
    expect(lines).toHaveLength(2);
    expect(lines[0].split(',')).toHaveLength(17);
    expect(lines[1].split(',')).toHaveLength(17);
    expect(lines[1]).toContain('auto,roadsense,20,50,2400,7,0,0.8,0.9,2,80,,,false,1.0.0');
  });
});
