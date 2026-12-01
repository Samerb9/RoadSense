import { describe, expect, it } from '@jest/globals';

import { AUTO, AutoController, type Fix } from '../auto/controller';

const fix = (t: number, v: number | null, acc: number | null = 5): Fix => ({ t_ms: t, speed_mps: v, acc_m: acc });
const run = (c: AutoController, fixes: Fix[]) => fixes.map((f) => c.onFix(f));

describe('AutoController', () => {
  it('does nothing while off', () => {
    const c = new AutoController();
    expect(c.onFix(fix(0, 20))).toBeNull();
    expect(c.state).toBe('off');
  });

  it('starts after 10 s above about 14 km/h, not before', () => {
    const c = new AutoController();
    c.arm();
    expect(run(c, [fix(0, 8), fix(5000, 8), fix(9999, 8)])).toEqual([null, null, null]);
    expect(c.state).toBe('armed');
    expect(c.onFix(fix(10_000, 8))).toBe('start');
    expect(c.state).toBe('driving');
  });

  it('starts over when speed drops before the hold time is reached', () => {
    const c = new AutoController();
    c.arm();
    run(c, [fix(0, 8), fix(6000, 8), fix(7000, 2), fix(8000, 8), fix(17_000, 8)]);
    expect(c.state).toBe('armed'); // fast again only since 8000
    expect(c.onFix(fix(18_000, 8))).toBe('start');
  });

  it('ignores inaccurate fixes and missing or negative speeds', () => {
    const c = new AutoController();
    c.arm();
    expect(run(c, [fix(0, 8), fix(4000, null), fix(6000, -1), fix(8000, 30, 200), fix(10_000, 8)])).toEqual([null, null, null, null, 'start']);
  });

  it('stops after 5 minutes nearly stopped, and goes back to armed', () => {
    const c = new AutoController();
    c.arm();
    run(c, [fix(0, 10), fix(10_000, 10)]);
    expect(c.state).toBe('driving');
    expect(c.onFix(fix(20_000, 0.5))).toBeNull();
    expect(c.onFix(fix(20_000 + AUTO.stopHoldMs - 1, 0.5))).toBeNull();
    expect(c.onFix(fix(20_000 + AUTO.stopHoldMs, 0.5))).toBe('stop');
    expect(c.state).toBe('armed');
  });

  it('a jam or a light shorter than the stop time does not end the trip', () => {
    const c = new AutoController();
    c.arm();
    run(c, [fix(0, 10), fix(10_000, 10)]);
    run(c, [fix(20_000, 0), fix(200_000, 0), fix(240_000, 9)]);
    expect(c.state).toBe('driving');
    expect(c.onFix(fix(340_000, 0))).toBeNull(); // the slow timer restarted
    expect(c.state).toBe('driving');
  });

  it('starts in slow traffic above about 14 km/h but not at cycling speed in the 5 to 10 km/h range', () => {
    const c = new AutoController();
    c.arm();
    expect(run(c, [fix(0, 2), fix(10_000, 2), fix(20_000, 2)])).toEqual([null, null, null]);
    expect(c.state).toBe('armed');
    c.onFix(fix(30_000, 4.5));
    expect(c.onFix(fix(40_000, 4.5))).toBe('start');
  });

  it('ignores fixes that arrive out of order', () => {
    const c = new AutoController();
    c.arm();
    c.onFix(fix(5000, 8));
    expect(c.onFix(fix(1000, 8))).toBeNull();
  });

  it('stops and switches off when the battery is low and not charging', () => {
    const c = new AutoController();
    c.arm();
    run(c, [fix(0, 10), fix(10_000, 10)]);
    expect(c.onFix(fix(11_000, 10), { level: 0.1, charging: false })).toBe('stop');
    expect(c.state).toBe('off');
    expect(c.stoppedForBattery).toBe(true);
  });

  it('keeps going on a low battery while charging', () => {
    const c = new AutoController();
    c.arm();
    run(c, [fix(0, 10), fix(10_000, 10)]);
    expect(c.onFix(fix(11_000, 10), { level: 0.05, charging: true })).toBeNull();
    expect(c.state).toBe('driving');
  });

  it('disarm ends a running trip and is quiet otherwise', () => {
    const c = new AutoController();
    c.arm();
    expect(c.disarm()).toBeNull();
    c.arm();
    run(c, [fix(0, 10), fix(10_000, 10)]);
    expect(c.disarm()).toBe('stop');
    expect(c.state).toBe('off');
  });
});
