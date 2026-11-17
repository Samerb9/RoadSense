import AsyncStorage from '@react-native-async-storage/async-storage';

import type { BatteryResult, LatencyResult } from './benchmark';

const KEY = 'roadsense.perf.v1';
export type PerfResults = { latency: LatencyResult | null; battery: BatteryResult | null };

export async function loadResults(): Promise<PerfResults> {
  try {
    return { latency: null, battery: null, ...JSON.parse((await AsyncStorage.getItem(KEY)) ?? '{}') };
  } catch {
    return { latency: null, battery: null };
  }
}

export async function saveResults(r: PerfResults) {
  await AsyncStorage.setItem(KEY, JSON.stringify(r));
}

/** Plain text for the report. */
export function resultsText(r: PerfResults, device: string): string {
  const lines = [`RoadSense performance on ${device}`];
  if (r.latency) {
    lines.push(
      `Latency (${r.latency.detector}, ${r.latency.windows} windows): mean ${r.latency.meanMs.toFixed(3)} ms, p95 ${r.latency.p95Ms.toFixed(3)} ms, max ${r.latency.maxMs.toFixed(3)} ms. A window arrives every 500 ms, so the mean uses ${((r.latency.meanMs / 500) * 100).toFixed(3)}% of that time.`,
    );
  }
  if (r.battery) {
    lines.push(
      `Battery (${r.battery.detector}, ${r.battery.minutes} min, screen on): ${r.battery.startPct}% to ${r.battery.endPct}%, about ${r.battery.perHour.toFixed(1)}% per hour.`,
    );
  }
  return lines.join('\n');
}
