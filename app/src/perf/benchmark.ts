import { computeFeatures } from '@/detection/features';
import { summarize } from '@/detection/stats';
import type { Detector, WindowSample } from '@/detection/types';
import { WINDOW_SIZE } from '@/detection/types';

const now = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());

/** A deterministic synthetic window: a phone in a random orientation on a bumpy road with the odd spike. */
export function syntheticWindow(seed: number): WindowSample[] {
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
  const spikeAt = rnd() < 0.2 ? Math.floor(rnd() * WINDOW_SIZE) : -1;
  const speed = rnd() < 0.15 ? null : 2 + rnd() * 20;
  return Array.from({ length: WINDOW_SIZE }, (_, i) => {
    const v = (rnd() - 0.5) * 0.6 + (i === spikeAt ? 6 : 0);
    return { t_ms: i * 20, ax: gx + (v * gx) / 9.80665, ay: gy + (v * gy) / 9.80665, az: gz + (v * gz) / 9.80665, gx, gy, gz, speed_mps: speed };
  });
}

export type LatencyResult = { detector: string; windows: number; meanMs: number; p95Ms: number; maxMs: number; at: number };

/**
 * Time the full per-window work (features and prediction) over `n` synthetic windows.
 * Yields to the event loop now and then so the screen stays responsive.
 */
export async function benchmarkLatency(detector: Detector, n = 2000): Promise<LatencyResult> {
  const times: number[] = [];
  // Warm up so the first calls do not skew the numbers.
  for (let i = 0; i < 50; i++) {
    const w = syntheticWindow(i);
    detector.predict(w, computeFeatures(w));
  }
  for (let i = 0; i < n; i++) {
    const w = syntheticWindow(1000 + i);
    const t0 = now();
    detector.predict(w, computeFeatures(w));
    times.push(now() - t0);
    if (i % 200 === 199) await new Promise((r) => setTimeout(r, 0));
  }
  const s = summarize(times);
  return { detector: detector.name, windows: n, meanMs: s.mean, p95Ms: s.p95, maxMs: s.max, at: Date.now() };
}

export type BatteryResult = { detector: string; minutes: number; startPct: number; endPct: number; perHour: number; at: number };

/** Percent per hour from two battery readings. Battery levels have 1% resolution, so short runs are coarse. */
export function drainPerHour(startPct: number, endPct: number, minutes: number): number {
  return minutes > 0 ? ((startPct - endPct) * 60) / minutes : 0;
}
