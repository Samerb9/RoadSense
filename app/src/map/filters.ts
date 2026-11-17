import type { LabelClass, PointSource } from '@/lib/types';

export const CLASS_FILTERS: LabelClass[] = ['pothole', 'speed_bump', 'manhole', 'rough'];
export const SOURCE_FILTERS: { key: PointSource; title: string }[] = [
  { key: 'label', title: 'Mine' },
  { key: 'detection', title: 'Detected' },
  { key: 'merged', title: 'Merged' },
];

export type MapFilters = { classes: Set<LabelClass>; sources: Set<PointSource>; confident: boolean };

export const defaultFilters = (): MapFilters => ({
  classes: new Set(CLASS_FILTERS),
  sources: new Set<PointSource>(['label', 'detection', 'merged']),
  confident: false,
});

/** How many settings differ from the defaults. */
export function activeFilterCount(f: MapFilters): number {
  return (f.classes.size < CLASS_FILTERS.length ? 1 : 0) + (f.sources.size < SOURCE_FILTERS.length ? 1 : 0) + (f.confident ? 1 : 0);
}

export function toggled<T>(set: Set<T>, v: T): Set<T> {
  const next = new Set(set);
  if (next.has(v)) next.delete(v);
  else next.add(v);
  return next;
}
