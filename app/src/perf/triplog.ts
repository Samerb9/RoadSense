import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Battery from 'expo-battery';

const KEY = 'roadsense.triplog.v1';
const KEEP = 200;
/** Shorter runs are tests of the button, not trips. */
export const MIN_LOGGED_MS = 60_000;
/** Battery drain per hour is only quoted for runs at least this long, because iOS reports the level in 5% steps, so short runs say little. */
const MIN_DRAIN_MS = 10 * 60_000;

export type TripLogEntry = {
  started_at: string;
  ended_at: string;
  source: 'auto' | 'manual';
  detector: string;
  minutes: number;
  hz: number;
  windows: number;
  detections: number;
  skipped_no_gps: number;
  latency_mean_ms: number;
  latency_p95_ms: number;
  latency_max_ms: number;
  battery_start_pct: number | null;
  battery_end_pct: number | null;
  /** Percent per hour, null for short runs or when the phone was charging. */
  battery_per_hour: number | null;
  charging: boolean;
  app_version: string;
};

export async function batteryNow(): Promise<{ pct: number; charging: boolean } | null> {
  try {
    const level = await Battery.getBatteryLevelAsync();
    if (level < 0) return null;
    const state = await Battery.getBatteryStateAsync();
    return { pct: Math.round(level * 100), charging: state === Battery.BatteryState.CHARGING || state === Battery.BatteryState.FULL };
  } catch {
    return null;
  }
}

/** Percent per hour from two readings, or null when it would not mean anything. */
export function drainPerHourOrNull(startPct: number | null, endPct: number | null, ms: number, charging: boolean): number | null {
  if (startPct == null || endPct == null || charging || ms < MIN_DRAIN_MS) return null;
  return Math.round(((startPct - endPct) * 3_600_000 * 10) / ms) / 10;
}

export async function loadTrips(): Promise<TripLogEntry[]> {
  try {
    const v = JSON.parse((await AsyncStorage.getItem(KEY)) ?? '[]');
    return Array.isArray(v) ? v : [];
  } catch {
    return [];
  }
}

export async function appendTrip(e: TripLogEntry) {
  const all = [...(await loadTrips()), e].slice(-KEEP);
  await AsyncStorage.setItem(KEY, JSON.stringify(all));
}

export async function clearTrips() {
  await AsyncStorage.removeItem(KEY);
}

const COLUMNS: (keyof TripLogEntry)[] = [
  'started_at', 'ended_at', 'source', 'detector', 'minutes', 'hz', 'windows', 'detections', 'skipped_no_gps',
  'latency_mean_ms', 'latency_p95_ms', 'latency_max_ms', 'battery_start_pct', 'battery_end_pct', 'battery_per_hour', 'charging', 'app_version',
];

export function tripsToCsv(trips: TripLogEntry[]): string {
  const cell = (v: unknown) => (v == null ? '' : String(v));
  return [COLUMNS.join(','), ...trips.map((t) => COLUMNS.map((c) => cell(t[c])).join(','))].join('\n') + '\n';
}
