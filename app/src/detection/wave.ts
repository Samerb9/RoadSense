/** The last few seconds of vertical acceleration, for drawing the live shake line. A fixed-size ring. */
export class WaveBuffer {
  private buf: Float32Array;
  private head = 0;
  private count = 0;

  constructor(size = 200) {
    this.buf = new Float32Array(size);
  }

  push(v: number) {
    this.buf[this.head] = v;
    this.head = (this.head + 1) % this.buf.length;
    if (this.count < this.buf.length) this.count++;
  }

  /** Oldest first. */
  values(): number[] {
    const out = new Array<number>(this.count);
    const start = (this.head - this.count + this.buf.length) % this.buf.length;
    for (let i = 0; i < this.count; i++) out[i] = this.buf[(start + i) % this.buf.length];
    return out;
  }

  clear() {
    this.head = 0;
    this.count = 0;
  }
}
