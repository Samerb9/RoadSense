import { File } from 'expo-file-system';

import type { Row } from '@/lib/types';
import { haversineKm } from '@/recording/align';
import { dataFile, driveDir, readRows } from './drives';

export type RoutePoint = [number, number];

const routeFile = (id: string) => new File(driveDir(id), 'route.json');

/**
 * A light path from the drive's GPS positions: a point only when the car has moved `minStepM` metres,
 * and never more than `maxPoints` (the path is thinned evenly if it is longer).
 */
export function buildRoute(rows: Pick<Row, 'lat' | 'lon'>[], minStepM = 6, maxPoints = 500): RoutePoint[] {
  const pts: RoutePoint[] = [];
  for (const r of rows) {
    if (r.lat == null || r.lon == null) continue;
    const last = pts[pts.length - 1];
    if (!last || haversineKm(last[0], last[1], r.lat, r.lon) * 1000 >= minStepM) pts.push([r.lat, r.lon]);
  }
  if (pts.length <= maxPoints) return pts;
  const step = (pts.length - 1) / (maxPoints - 1);
  return Array.from({ length: maxPoints }, (_, i) => pts[Math.round(i * step)]);
}

/** Smallest box around the points, with padding, as a map region. Null if there is nothing to show. */
export function regionFor(points: RoutePoint[], pad = 0.35) {
  if (!points.length) return null;
  let minLat = Infinity;
  let maxLat = -Infinity;
  let minLon = Infinity;
  let maxLon = -Infinity;
  for (const [la, lo] of points) {
    if (la < minLat) minLat = la;
    if (la > maxLat) maxLat = la;
    if (lo < minLon) minLon = lo;
    if (lo > maxLon) maxLon = lo;
  }
  return {
    latitude: (minLat + maxLat) / 2,
    longitude: (minLon + maxLon) / 2,
    latitudeDelta: Math.max((maxLat - minLat) * (1 + pad), 0.003),
    longitudeDelta: Math.max((maxLon - minLon) * (1 + pad), 0.003),
  };
}

export async function writeRoute(id: string, points: RoutePoint[]) {
  await routeFile(id).write(JSON.stringify(points));
}

/** The saved path, or one built (once) from data.csv for drives recorded before paths were saved. */
export async function getRoute(id: string): Promise<RoutePoint[]> {
  const f = routeFile(id);
  if (f.exists) {
    try {
      return JSON.parse(await f.text()) as RoutePoint[];
    } catch {
      // fall through and rebuild
    }
  }
  if (!dataFile(id).exists) return [];
  const points = buildRoute(await readRows(id));
  await writeRoute(id, points).catch(() => undefined);
  return points;
}
