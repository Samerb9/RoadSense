import { computeFeatures } from '@/detection/features';
import { summarize } from '@/detection/stats';
import type { Detector, WindowSample } from '@/detection/types';
import { WINDOW_SIZE } from '@/detection/types';

const now = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());

/** A deterministic synthetic window: a phone in a random orientation on a bumpy road with the odd spike. */
export function syntheticWindow(seed: number, size = WINDOW_SIZE): WindowSample[] {
  let x = seed * 2654435761 + 1;
  const rnd = () => {
    x = (x * 1664525 + 1013904223) % 4294967296;
    return x / 4294967296;
  };
  const g = [rnd() - 0.5, rnd() - 0.5, rnd() + 0.5];
  const gn = Math.hypot(g[0], g[1], g[2]);
  const gx = (g[0] / gn) * 9.80665;
  const gy = (g[1] / gn) * 9.80665;
  const gz = (g[2] / gn) * 9.80665;
  const spikeAt = rnd() < 0.2 ? Math.floor(rnd() * size) : -1;
  const speed = rnd() < 0.15 ? null : 2 + rnd() * 20;
  return Array.from({ length: size }, (_, i) => {
    const v = (rnd() - 0.5) * 0.6 + (i === spikeAt ? 6 : 0);
    return { t_ms: i * 20, ax: gx + (v * gx) / 9.80665, ay: gy + (v * gy) / 9.80665, az: gz + (v * gz) / 9.80665, gx, gy, gz, speed_mps: speed, gyro_rads: rnd() * 0.3 };
  });
}

export type LatencyResult = { detector: string; windows: number; meanMs: number; p95Ms: number; maxMs: number; at: number };

/**
 * Time the full per-window work (features and prediction) over `n` synthetic windows.
 * Yields to the event loop now and then so the screen stays responsive.
 */
export async function benchmarkLatency(detector: Detector, n = 2000): Promise<LatencyResult> {
  const times: number[] = [];
  const size = detector.windowSize ?? WINDOW_SIZE;
  const featuresOf = (w: WindowSample[]) => (detector.features ? detector.features(w) : computeFeatures(w));
  // Warm up so the first calls do not skew the numbers.
  for (let i = 0; i < 50; i++) {
    const w = syntheticWindow(i, size);
    detector.predict(w, featuresOf(w));
  }
  for (let i = 0; i < n; i++) {
    const w = syntheticWindow(1000 + i, size);
    const t0 = now();
    detector.predict(w, featuresOf(w));
    times.push(now() - t0);
    if (i % 200 === 199) await new Promise((r) => setTimeout(r, 0));
  }
  const s = summarize(times);
  return { detector: detector.name, windows: n, meanMs: s.mean, p95Ms: s.p95, maxMs: s.max, at: Date.now() };
}

export type BatteryResult = { detector: string; minutes: number; startPct: number; endPct: number; perHour: number; at: number };

/** Percent per hour from two battery readings. iOS reports battery levels in 5% steps, so short runs say little. */
export function drainPerHour(startPct: number, endPct: number, minutes: number): number {
  return minutes > 0 ? ((startPct - endPct) * 60) / minutes : 0;
}
