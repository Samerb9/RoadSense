import type { LabelClass, MapPoint, PointSource } from '@/lib/types';

/** Priority for repair: confident and repeatedly confirmed points first. Same formula as the dashboard. */
export const priority = (p: MapPoint) => p.confidence * Math.log(1 + p.confirmations);

export function rankPoints(points: MapPoint[]): MapPoint[] {
  return [...points].sort((a, b) => priority(b) - priority(a) || b.last_seen.localeCompare(a.last_seen));
}

export type PointFilter = {
  classes: Set<LabelClass>;
  sources: Set<PointSource>;
  minConfidence: number;
};

export function filterPoints(points: MapPoint[], f: PointFilter): MapPoint[] {
  return points.filter((p) => f.classes.has(p.class) && f.sources.has(p.source) && p.confidence >= f.minConfidence);
}
