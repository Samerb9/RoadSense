import Supercluster from 'supercluster';

import type { MapPoint } from '@/lib/types';

export type Region = { latitude: number; longitude: number; latitudeDelta: number; longitudeDelta: number };

export type ClusterItem =
  | { kind: 'point'; id: string; lat: number; lon: number; point: MapPoint }
  | { kind: 'cluster'; id: string; lat: number; lon: number; count: number; clusterId: number };

export function buildIndex(points: MapPoint[]) {
  const index = new Supercluster<{ point: MapPoint }>({ radius: 50, maxZoom: 17 });
  index.load(
    points.map((p) => ({
      type: 'Feature' as const,
      properties: { point: p },
      geometry: { type: 'Point' as const, coordinates: [p.lon, p.lat] },
    })),
  );
  return index;
}

/** Web-mercator zoom level that shows `longitudeDelta` degrees across the screen. */
export const zoomForRegion = (r: Region) => Math.max(0, Math.min(20, Math.round(Math.log2(360 / Math.max(r.longitudeDelta, 1e-6)))));

export function clustersFor(index: Supercluster<{ point: MapPoint }>, r: Region): ClusterItem[] {
  const bbox: [number, number, number, number] = [
    r.longitude - r.longitudeDelta / 2,
    r.latitude - r.latitudeDelta / 2,
    r.longitude + r.longitudeDelta / 2,
    r.latitude + r.latitudeDelta / 2,
  ];
  return index.getClusters(bbox, zoomForRegion(r)).map((f) => {
    const [lon, lat] = f.geometry.coordinates;
    const props = f.properties as { cluster?: boolean; cluster_id?: number; point_count?: number; point?: MapPoint };
    if (props.cluster) {
      return { kind: 'cluster', id: `c${props.cluster_id}`, lat, lon, count: props.point_count ?? 0, clusterId: props.cluster_id! };
    }
    return { kind: 'point', id: props.point!.id, lat, lon, point: props.point! };
  });
}
