import type { WindowSample } from '../types';
import { verticalHorizontal } from './features';

const STEP_MS = 20;
const HALF_MS = 10;
/** A hole longer than this restarts the stream: nothing is invented across it. */
const MAX_GAP_MS = 100;

const lerp = (a: number, b: number, f: number) => a + (b - a) * f;

function mix(a: WindowSample, b: WindowSample, t: number): WindowSample {
  const f = b.t_ms === a.t_ms ? 0 : (t - a.t_ms) / (b.t_ms - a.t_ms);
  return {
    t_ms: t,
    ax: lerp(a.ax, b.ax, f),
    ay: lerp(a.ay, b.ay, f),
    az: lerp(a.az, b.az, f),
    gx: lerp(a.gx, b.gx, f),
    gy: lerp(a.gy, b.gy, f),
    gz: lerp(a.gz, b.gz, f),
    speed_mps: b.speed_mps,
    gyro_rads: a.gyro_rads != null && b.gyro_rads != null ? lerp(a.gyro_rads, b.gyro_rads, f) : null,
  };
}

/**
 * Re-creates the training pipeline's signal: samples are interpolated onto a 100 Hz grid and every
 * pair is averaged to 50 Hz (ml/inference/features.py, steps 2 and 4). Each output is the mean of the
 * interpolated signal at T and T + 10 ms, on a steady 20 ms clock whatever the phone's own timing was.
 * It adds under 30 ms of delay.
 */
export class Resampler {
  private buf: WindowSample[] = [];
  private next = 0;

  reset() {
    this.buf = [];
  }

  /** Feed one raw sample. `restarted` is true when a gap broke the stream, so windows must start over. */
  push(s: WindowSample): { out: WindowSample[]; restarted: boolean } {
    const out: WindowSample[] = [];
    let restarted = false;
    const last = this.buf[this.buf.length - 1];
    if (last && (s.t_ms - last.t_ms > MAX_GAP_MS || s.t_ms <= last.t_ms)) {
      if (s.t_ms <= last.t_ms) return { out, restarted };
      this.buf = [];
      restarted = true;
    }
    if (!this.buf.length) this.next = s.t_ms;
    this.buf.push(s);

    while (this.next + HALF_MS <= s.t_ms) {
      const a = this.at(this.next);
      const b = this.at(this.next + HALF_MS);
      if (!a || !b) break;
      const va = verticalHorizontal(a);
      const vb = verticalHorizontal(b);
      out.push({
        t_ms: this.next + HALF_MS / 2,
        ax: (a.ax + b.ax) / 2,
        ay: (a.ay + b.ay) / 2,
        az: (a.az + b.az) / 2,
        gx: (a.gx + b.gx) / 2,
        gy: (a.gy + b.gy) / 2,
        gz: (a.gz + b.gz) / 2,
        speed_mps: s.speed_mps,
        gyro_rads: a.gyro_rads != null && b.gyro_rads != null ? (a.gyro_rads + b.gyro_rads) / 2 : null,
        // Training computed these at 100 Hz and averaged them afterwards, which is not the same as
        // averaging the raw axes first, so they are worked out here.
        vert: (va.v + vb.v) / 2,
        horiz: (va.h + vb.h) / 2,
      });
      this.next += STEP_MS;
    }
    // Keep the last sample at or before the next grid time, and everything after it.
    let keep = 0;
    for (let i = 0; i < this.buf.length; i++) if (this.buf[i].t_ms <= this.next) keep = i;
    if (keep > 0) this.buf = this.buf.slice(keep);
    return { out, restarted };
  }

  private at(t: number): WindowSample | null {
    const b = this.buf;
    for (let i = 0; i < b.length - 1; i++) if (b[i].t_ms <= t && t <= b[i + 1].t_ms) return mix(b[i], b[i + 1], t);
    return b.length === 1 && b[0].t_ms === t ? b[0] : null;
  }
}
