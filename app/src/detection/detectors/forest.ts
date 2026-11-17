import type { LabelClass } from '@/lib/types';
import type { Detector } from '../types';

/**
 * Exported random forest, in scikit-learn's own tree arrays so it is a plain dump:
 *   classes: class names in `value` column order, 'normal' included
 *   mean, scale: StandardScaler mean_ and scale_ (one per feature)
 *   trees[i]: children_left, children_right, feature, threshold, value (class counts or probabilities per node)
 * Leaves have children_left = -1. See docs/FEATURE_SPEC.md.
 */
export type ForestModel = {
  classes: string[];
  mean: number[];
  scale: number[];
  trees: {
    children_left: number[];
    children_right: number[];
    feature: number[];
    threshold: number[];
    value: number[][];
  }[];
};

function walk(tree: ForestModel['trees'][number], x: number[]): number[] {
  let node = 0;
  while (tree.children_left[node] !== -1) {
    node = x[tree.feature[node]] <= tree.threshold[node] ? tree.children_left[node] : tree.children_right[node];
  }
  const v = tree.value[node];
  const total = v.reduce((a, b) => a + b, 0) || 1;
  return v.map((c) => c / total);
}

export function predictForest(model: ForestModel, features: number[]): { class: string; confidence: number } {
  const x = features.map((f, i) => (f - model.mean[i]) / (model.scale[i] || 1));
  const acc = new Array<number>(model.classes.length).fill(0);
  for (const t of model.trees) {
    const p = walk(t, x);
    for (let c = 0; c < acc.length; c++) acc[c] += p[c];
  }
  let best = 0;
  for (let c = 1; c < acc.length; c++) if (acc[c] > acc[best]) best = c;
  return { class: model.classes[best], confidence: acc[best] / model.trees.length };
}

export function createForestDetector(model: ForestModel): Detector {
  return {
    id: 'forest',
    name: 'Random forest',
    predict(_window, features) {
      const r = predictForest(model, features);
      return { class: r.class as LabelClass | 'normal', confidence: r.confidence };
    },
  };
}
