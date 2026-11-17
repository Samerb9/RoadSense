/**
 * Reduce a long signal to `columns` min and max pairs, so a drive with 90,000 samples draws as
 * a few hundred vertical strokes and no spike is lost. The last column may hold fewer samples.
 */
export function decimate(values: ArrayLike<number>, columns: number): { min: number[]; max: number[] } {
  const n = values.length;
  const cols = Math.max(1, Math.min(columns, n));
  const min = new Array<number>(cols).fill(0);
  const max = new Array<number>(cols).fill(0);
  if (n === 0) return { min, max };
  for (let c = 0; c < cols; c++) {
    const from = Math.floor((c * n) / cols);
    const to = Math.max(from + 1, Math.floor(((c + 1) * n) / cols));
    let lo = Infinity;
    let hi = -Infinity;
    for (let i = from; i < to && i < n; i++) {
      const v = values[i];
      if (v < lo) lo = v;
      if (v > hi) hi = v;
    }
    min[c] = lo;
    max[c] = hi;
  }
  return { min, max };
}

/** Sample index range [from, to) of a window of `spanMs` centred on `centerMs`, clamped to the drive. */
export function windowRange(times: ArrayLike<number>, centerMs: number, spanMs: number): { from: number; to: number } {
  const n = times.length;
  if (n === 0) return { from: 0, to: 0 };
  const lo = Math.max(times[0], centerMs - spanMs / 2);
  const hi = Math.min(times[n - 1], lo + spanMs);
  const start = Math.max(times[0], hi - spanMs);
  let from = 0;
  while (from < n && times[from] < start) from++;
  let to = from;
  while (to < n && times[to] <= hi) to++;
  return { from, to };
}
