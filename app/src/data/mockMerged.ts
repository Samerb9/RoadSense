import { LABEL_CLASSES, type LabelClass, type MapPoint } from '@/lib/types';

/**
 * Stand-in for the API's merged (DBSCAN) potholes until the backend exists.
 * Deterministic so screenshots and tests are stable. The points are spread along a few Beirut corridors.
 */
const CORRIDORS: [number, number, number, number][] = [
  // [lat0, lon0, lat1, lon1]
  [33.8999, 35.4781, 33.8938, 35.5018], // Bliss St → Hamra → Clemenceau
  [33.8886, 35.4944, 33.8722, 35.5136], // Verdun → Cola
  [33.8962, 35.5052, 33.8869, 35.5313], // downtown → Achrafieh
  [33.8790, 35.4870, 33.8530, 35.4930], // Corniche → Ramlet al-Baida
];

function rng(seed: number) {
  return () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
}

export function mockMergedPoints(n = 50, seed = 490): MapPoint[] {
  const r = rng(seed);
  const weights: [LabelClass, number][] = [
    ['pothole', 0.55],
    ['speed_bump', 0.25],
    ['manhole', 0.12],
    ['rough', 0.08],
  ];
  const pick = (): LabelClass => {
    let x = r();
    for (const [c, w] of weights) if ((x -= w) <= 0) return c;
    return LABEL_CLASSES[0];
  };
  const base = Date.parse('2026-11-01T08:00:00Z');
  return Array.from({ length: n }, (_, i) => {
    const [a, b, c, d] = CORRIDORS[i % CORRIDORS.length];
    const t = r();
    const jitter = () => (r() - 0.5) * 0.0012;
    const confirmations = 1 + Math.floor(r() ** 2 * 12);
    const first = base + Math.floor(r() * 10) * 86400000;
    return {
      id: `m${i}`,
      lat: a + (c - a) * t + jitter(),
      lon: b + (d - b) * t + jitter(),
      class: pick(),
      confidence: Math.round((0.45 + r() * 0.55) * 100) / 100,
      confirmations,
      source: 'merged' as const,
      sample: true,
      first_seen: new Date(first).toISOString(),
      last_seen: new Date(first + confirmations * 3600000 * 20).toISOString(),
    };
  });
}
