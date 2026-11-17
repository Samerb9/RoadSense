import { describe, expect, it } from '@jest/globals';
import { buildIndex, clustersFor, zoomForRegion } from '../map/cluster';
import { filterPoints, priority, rankPoints } from '../map/rank';
import { mockMergedPoints } from '../data/mockMerged';
import { LABEL_CLASSES, type MapPoint } from '../lib/types';

const pt = (id: string, confidence: number, confirmations: number, extra: Partial<MapPoint> = {}): MapPoint => ({
  id,
  lat: 33.9,
  lon: 35.5,
  class: 'pothole',
  confidence,
  confirmations,
  source: 'merged',
  first_seen: '2026-11-01T00:00:00Z',
  last_seen: '2026-11-01T00:00:00Z',
  ...extra,
});

describe('ranking', () => {
  it('confirmations beat a single confident hit', () => {
    const ranked = rankPoints([pt('single', 0.99, 1), pt('repeat', 0.7, 8)]);
    expect(ranked[0].id).toBe('repeat');
    expect(priority(pt('x', 1, 0))).toBe(0);
  });
  it('filters by class, source and confidence', () => {
    const pts = [pt('a', 0.9, 1), pt('b', 0.3, 1), pt('c', 0.9, 1, { class: 'manhole' }), pt('d', 0.9, 1, { source: 'label' })];
    const out = filterPoints(pts, { classes: new Set(['pothole']), sources: new Set(['merged']), minConfidence: 0.5 });
    expect(out.map((p) => p.id)).toEqual(['a']);
  });
});

describe('mock data', () => {
  it('is deterministic and inside Beirut', () => {
    const a = mockMergedPoints();
    expect(a).toEqual(mockMergedPoints());
    expect(a).toHaveLength(50);
    for (const p of a) {
      expect(p.lat).toBeGreaterThan(33.84);
      expect(p.lat).toBeLessThan(33.91);
      expect(LABEL_CLASSES).toContain(p.class);
    }
  });
});

describe('clustering', () => {
  const index = buildIndex(mockMergedPoints());
  it('clusters when zoomed out and splits when zoomed in', () => {
    const wide = clustersFor(index, { latitude: 33.88, longitude: 35.5, latitudeDelta: 0.5, longitudeDelta: 0.5 });
    const close = clustersFor(index, { latitude: 33.897, longitude: 35.49, latitudeDelta: 0.004, longitudeDelta: 0.004 });
    expect(wide.some((c) => c.kind === 'cluster')).toBe(true);
    expect(close.every((c) => c.kind === 'point')).toBe(true);
  });
  it('zoom grows as the region shrinks', () => {
    expect(zoomForRegion({ latitude: 0, longitude: 0, latitudeDelta: 0.01, longitudeDelta: 0.01 })).toBeGreaterThan(
      zoomForRegion({ latitude: 0, longitude: 0, latitudeDelta: 1, longitudeDelta: 1 }),
    );
  });
});
