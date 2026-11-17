import type { WindowSample } from './types';
import { STRIDE, WINDOW_SIZE } from './types';

/**
 * Sliding window over a live sample stream. push() returns a full window every `stride`
 * samples once `size` samples have arrived, otherwise null. Windows are copies, so a detector
 * can keep one while new samples keep coming.
 */
export class SlidingWindow {
  private buf: WindowSample[] = [];
  private sinceEmit = 0;
  private primed = false;

  constructor(
    private size = WINDOW_SIZE,
    private stride = STRIDE,
  ) {}

  push(s: WindowSample): WindowSample[] | null {
    this.buf.push(s);
    if (this.buf.length > this.size) this.buf.shift();
    if (this.buf.length < this.size) return null;
    if (!this.primed) {
      this.primed = true;
      this.sinceEmit = 0;
      return this.buf.slice();
    }
    this.sinceEmit++;
    if (this.sinceEmit >= this.stride) {
      this.sinceEmit = 0;
      return this.buf.slice();
    }
    return null;
  }

  reset() {
    this.buf = [];
    this.sinceEmit = 0;
    this.primed = false;
  }
}
