import type { LabelClass, LabelEvent, Row } from '@/lib/types';
import { nearestIndex } from '@/recording/align';

const byTime = (a: LabelEvent, b: LabelEvent) => a.t_ms - b.t_ms;

/** The label with its position filled in from the nearest sample of the drive. */
export function locate(rows: Row[], label: LabelEvent): LabelEvent {
  const i = nearestIndex(
    rows.map((r) => r.t_ms),
    label.t_ms,
  );
  const r = i >= 0 ? rows[i] : null;
  return { ...label, lat: r?.lat ?? null, lon: r?.lon ?? null };
}

/** Same as `locate` but with the times already extracted, for use inside loops. */
export function locateAt(rows: Row[], times: number[], label: LabelEvent): LabelEvent {
  const i = nearestIndex(times, label.t_ms);
  const r = i >= 0 ? rows[i] : null;
  return { ...label, lat: r?.lat ?? null, lon: r?.lon ?? null };
}

export function addLabel(list: LabelEvent[], label: LabelEvent): LabelEvent[] {
  return [...list, label].sort(byTime);
}

export function removeLabel(list: LabelEvent[], index: number): LabelEvent[] {
  return list.filter((_, i) => i !== index);
}

export function retypeLabel(list: LabelEvent[], index: number, cls: LabelClass): LabelEvent[] {
  return list.map((l, i) => (i === index ? { ...l, label: cls } : l));
}

/** Move a label to a new time and keep the list in time order. Returns the list and the label's new index. */
export function moveLabel(list: LabelEvent[], index: number, label: LabelEvent): { list: LabelEvent[]; index: number } {
  const moved = list.map((l, i) => (i === index ? label : l)).sort(byTime);
  return { list: moved, index: moved.indexOf(label) };
}
