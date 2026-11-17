/** Mean, 95th percentile and max of a list of per-window latencies in milliseconds. */
export function summarize(latencies: number[]) {
  if (!latencies.length) return { mean: 0, p95: 0, max: 0 };
  const sorted = [...latencies].sort((a, b) => a - b);
  const mean = sorted.reduce((a, b) => a + b, 0) / sorted.length;
  return { mean, p95: sorted[Math.min(sorted.length - 1, Math.ceil(0.95 * sorted.length) - 1)], max: sorted[sorted.length - 1] };
}
