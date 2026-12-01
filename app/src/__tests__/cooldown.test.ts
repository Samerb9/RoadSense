import { describe, expect, it } from '@jest/globals';

import { cooldownMs } from '../detection/runner';

describe('repeat guard between detections', () => {
  it('keeps 1.5 s for the 1 s windows of the threshold detectors', () => {
    expect(cooldownMs(undefined)).toBe(1500);
    expect(cooldownMs(50)).toBe(1500);
  });

  it('covers the whole 2.5 s window of the RoadSense model, so one jolt gives one detection', () => {
    expect(cooldownMs(125)).toBe(3000);
    expect(cooldownMs(125)).toBeGreaterThan((125 / 50) * 1000);
  });
});
