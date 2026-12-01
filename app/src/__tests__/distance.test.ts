import { describe, expect, it } from '@jest/globals';

import { DistanceMeter } from '../auto/distance';

describe('Auto trip distance', () => {
  it('adds up moves of more than 2 m and ignores a phone sitting still', () => {
    const m = new DistanceMeter();
    m.add(33.9, 35.5, 5);
    m.add(33.9 + 0.00001, 35.5, 5); // about 1 m: jitter, ignored
    expect(m.km).toBe(0);
    m.add(33.9 + 0.009, 35.5, 5); // about 1 km north
    expect(m.km).toBeGreaterThan(0.99);
    expect(m.km).toBeLessThan(1.01);
  });

  it('ignores fixes with an accuracy worse than 30 m', () => {
    const m = new DistanceMeter();
    m.add(33.9, 35.5, 5);
    m.add(34.5, 35.5, 80);
    expect(m.km).toBe(0);
  });
});
