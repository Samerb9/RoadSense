import type { MapPoint } from '@/lib/types';
import { fetchPotholes, toMapPoint } from '@/api/client';
import { loadServer } from '@/api/config';
import { listDetections } from '@/detection/queue';
import { labelPoints } from '@/storage/drives';

/** The phone's own detections, from the local queue. */
async function detectionPoints(): Promise<MapPoint[]> {
  try {
    return (await listDetections()).map((d) => {
      const iso = new Date(d.t_ms).toISOString();
      return {
        id: d.id,
        lat: d.lat,
        lon: d.lon,
        class: d.class,
        confidence: d.confidence,
        confirmations: 1,
        source: 'detection' as const,
        first_seen: iso,
        last_seen: iso,
        drive_id: d.drive_id,
      };
    });
  } catch {
    return [];
  }
}

/**
 * Everything the map shows, from three sources:
 *  - label:     passenger taps from this phone's drives
 *  - detection: this phone's own detections, from the local queue
 *  - merged:    clustered potholes from the server (none until one is set)
 */
/**
 * Merged potholes come only from the server. With no server set, or when it is unreachable, the map shows none.
 */
async function mergedPoints(): Promise<MapPoint[]> {
  const server = await loadServer();
  if (!server.url) return [];
  try {
    return (await fetchPotholes(server)).map(toMapPoint);
  } catch {
    return [];
  }
}

export async function loadAllPoints(): Promise<MapPoint[]> {
  const [labels, detections, merged] = await Promise.all([labelPoints().catch(() => []), detectionPoints(), mergedPoints()]);
  return [...merged, ...detections, ...labels];
}
