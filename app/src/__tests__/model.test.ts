import { describe, expect, it } from '@jest/globals';

import { createForestDetector, predictForest } from '../detection/detectors/forest';
import { FEATURE_NAMES } from '../detection/features';
import { validateForest } from '../detection/model';

const nFeat = FEATURE_NAMES.length;
const zeros = () => Array.from({ length: nFeat }, () => 0);
const ones = () => Array.from({ length: nFeat }, () => 1);

/** One split on feature 6 (abs_max): small goes to "normal", large goes to "pothole". */
const stump = () => ({
  children_left: [1, -1, -1],
  children_right: [2, -1, -1],
  feature: [6, -2, -2],
  threshold: [0.5, -2, -2],
  value: [[5, 5], [9, 1], [1, 9]],
});
const good = () => ({ classes: ['normal', 'pothole'], mean: zeros(), scale: ones(), trees: [stump(), stump()] });

describe('validateForest', () => {
  it('accepts a good forest and reports its size', () => {
    const v = validateForest(good());
    expect(v.ok).toBe(true);
    if (v.ok) expect(v.info).toEqual({ trees: 2, classes: ['normal', 'pothole'], nodes: 6 });
  });

  it('a validated forest predicts', () => {
    const v = validateForest(good());
    if (!v.ok) throw new Error('should be valid');
    const quiet = zeros();
    const loud = zeros();
    loud[6] = 3;
    expect(predictForest(v.model, quiet).class).toBe('normal');
    expect(predictForest(v.model, loud).class).toBe('pothole');
    expect(createForestDetector(v.model).id).toBe('forest');
  });

  it.each([
    ['not an object', 5],
    ['no classes', { ...good(), classes: [] }],
    ['no normal class', { ...good(), classes: ['a', 'b'] }],
    ['wrong mean length', { ...good(), mean: [0, 0] }],
    ['non-finite scale', { ...good(), scale: [...ones().slice(1), NaN] }],
    ['no trees', { ...good(), trees: [] }],
  ])('rejects %s', (_name, input) => {
    expect(validateForest(input).ok).toBe(false);
  });

  it('rejects arrays of different lengths', () => {
    const m = good();
    m.trees[0].threshold = [0.5, -2];
    expect(validateForest(m).ok).toBe(false);
  });

  it('rejects a child that points backwards or out of range (no loops)', () => {
    const loop = good();
    loop.trees[0].children_left = [1, -1, 0];
    loop.trees[0].children_right = [2, -1, -1];
    expect(validateForest(loop).ok).toBe(false);
    const out = good();
    out.trees[1].children_right = [9, -1, -1];
    expect(validateForest(out).ok).toBe(false);
  });

  it('rejects an unknown feature, bad leaf values and a half leaf', () => {
    const f = good();
    f.trees[0].feature = [99, -2, -2];
    expect(validateForest(f).ok).toBe(false);
    const v = good();
    v.trees[0].value = [[5, 5], [0, 0], [1, 9]];
    expect(validateForest(v).ok).toBe(false);
    const h = good();
    h.trees[0].children_right = [2, 1, -1];
    expect(validateForest(h).ok).toBe(false);
  });
});
