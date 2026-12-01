/**
 * Merge repeated detections of the same jolt after the fact. Used for detections saved before the app merged runs of
 * flagged windows itself: consecutive items in one group whose gap is at most `gapMs` become one, and `better` picks the
 * one that stays. The same rule as `ml/dedupe_detections.py`.
 */
export const MERGE_GAP_MS = 2000;

export function mergeRepeats<T extends { t_ms: number }>(items: T[], opts: { gapMs?: number; group?: (x: T) => string; better?: (a: T, b: T) => boolean } = {}): T[] {
  const gapMs = opts.gapMs ?? MERGE_GAP_MS;
  const group = opts.group ?? (() => '');
  const better = opts.better ?? (() => false); // keep the first unless told otherwise
  const sorted = [...items].sort((a, b) => (group(a) < group(b) ? -1 : group(a) > group(b) ? 1 : a.t_ms - b.t_ms));
  const out: T[] = [];
  let lastT = -Infinity;
  let lastGroup: string | null = null;
  for (const x of sorted) {
    const g = group(x);
    const sameRun = g === lastGroup && x.t_ms - lastT <= gapMs;
    if (sameRun) {
      if (better(x, out[out.length - 1])) out[out.length - 1] = x;
    } else {
      out.push(x);
    }
    lastT = x.t_ms;
    lastGroup = g;
  }
  return out;
}
