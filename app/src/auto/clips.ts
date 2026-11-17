/**
 * Cuts short raw clips around detections out of a live sample stream. A ring keeps the last
 * `preMs` of samples. A detection opens a clip with that history, the clip keeps collecting for
 * `postMs`, and another detection inside an open clip extends it, so clips never overlap.
 * Pure (no Expo imports), so it can be tested with plain numbers.
 */
export type Mark<M = unknown> = { t_ms: number; payload: M };
export type Clip<R, M> = { rows: R[]; marks: Mark<M>[] };

export class ClipRecorder<R extends { t_ms: number }, M = unknown> {
  private ring: R[] = [];
  private open: { rows: R[]; marks: Mark<M>[]; endT: number } | null = null;

  constructor(
    private opts: { preMs?: number; postMs?: number; onClip: (clip: Clip<R, M>) => void },
  ) {}

  private get pre() {
    return this.opts.preMs ?? 5000;
  }
  private get post() {
    return this.opts.postMs ?? 5000;
  }

  push(row: R) {
    if (this.open) {
      this.open.rows.push(row);
      if (row.t_ms >= this.open.endT) this.close();
    }
    // The ring always holds the recent past, also while a clip is open, so a clip that closes can be followed by a new one.
    this.ring.push(row);
    const cutoff = row.t_ms - this.pre;
    let drop = 0;
    while (drop < this.ring.length && this.ring[drop].t_ms < cutoff) drop++;
    if (drop) this.ring.splice(0, drop);
  }

  /** A detection happened at `t_ms` (the latest sample time or just before it). */
  mark(t_ms: number, payload: M) {
    if (this.open) {
      this.open.marks.push({ t_ms, payload });
      this.open.endT = Math.max(this.open.endT, t_ms + this.post);
      return;
    }
    this.open = {
      rows: this.ring.filter((r) => r.t_ms >= t_ms - this.pre),
      marks: [{ t_ms, payload }],
      endT: t_ms + this.post,
    };
  }

  /** End any open clip now, for example when the trip stops. */
  flush() {
    if (this.open) this.close();
  }

  private close() {
    const o = this.open;
    this.open = null;
    if (o) this.opts.onClip({ rows: o.rows, marks: o.marks });
  }

  get isOpen() {
    return this.open != null;
  }
}
