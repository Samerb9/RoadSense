import { describe, expect, it } from '@jest/globals';

import { SlidingWindow } from '../detection/windowing';
import type { WindowSample } from '../detection/types';

const sample = (t: number): WindowSample => ({ t_ms: t, ax: 0, ay: 0, az: 9.8, gx: 0, gy: 0, gz: 9.8, speed_mps: null });

describe('SlidingWindow', () => {
  it('emits the first window at 50 samples, then one every 25', () => {
    const w = new SlidingWindow(50, 25);
    const emitted: number[] = [];
    for (let i = 0; i < 200; i++) if (w.push(sample(i * 20))) emitted.push(i + 1);
    expect(emitted).toEqual([50, 75, 100, 125, 150, 175, 200]);
  });

  it('emits copies of the last 50 samples in order', () => {
    const w = new SlidingWindow(50, 25);
    let out: WindowSample[] | null = null;
    for (let i = 0; i < 75; i++) out = w.push(sample(i)) ?? out;
    expect(out).toHaveLength(50);
    expect(out![0].t_ms).toBe(25);
    expect(out![49].t_ms).toBe(74);
    // Later pushes must not change a window already handed out.
    for (let i = 75; i < 100; i++) w.push(sample(i));
    expect(out![0].t_ms).toBe(25);
  });

  it('starts over after reset', () => {
    const w = new SlidingWindow(10, 5);
    for (let i = 0; i < 12; i++) w.push(sample(i));
    w.reset();
    let count = 0;
    for (let i = 0; i < 9; i++) if (w.push(sample(i))) count++;
    expect(count).toBe(0);
    expect(w.push(sample(9))).not.toBeNull();
  });
});
