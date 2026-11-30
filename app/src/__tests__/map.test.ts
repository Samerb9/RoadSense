import { describe, expect, it } from '@jest/globals';
import { buildIndex, clustersFor, zoomForRegion } from '../map/cluster';
import { filterPoints, priority, rankPoints } from '../map/rank';
import type { MapPoint } from '../lib/types';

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
