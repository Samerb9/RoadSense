import { Directory, File, Paths } from 'expo-file-system';

import { FEATURE_NAMES } from './features';
import type { ForestModel } from './detectors/forest';

const MAX_TREES = 500;
const MAX_NODES_PER_TREE = 20_000;
const MAX_NODES_TOTAL = 500_000;
export const MAX_MODEL_BYTES = 20 * 1024 * 1024;

export type ModelInfo = { trees: number; classes: string[]; nodes: number };
export type Validation = { ok: true; model: ForestModel; info: ModelInfo } | { ok: false; error: string };

const finite = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x);
const numArray = (x: unknown, len?: number): x is number[] => Array.isArray(x) && (len == null || x.length === len) && x.every(finite);

/**
 * Checks an exported random forest (the format in docs/FEATURE_SPEC.md) before it is ever used.
 * Rejects the wrong shape, out of range indexes, and anything that could loop or be huge, so a bad
 * file can never freeze the app on a drive.
 */
export function validateForest(raw: unknown): Validation {
  const bad = (error: string): Validation => ({ ok: false, error });
  if (!raw || typeof raw !== 'object') return bad('Not a model file.');
  const m = raw as Record<string, unknown>;
  const nFeat = FEATURE_NAMES.length;

  if (!Array.isArray(m.classes) || m.classes.length < 2 || !m.classes.every((c) => typeof c === 'string')) return bad('Classes are missing.');
  const classes = m.classes as string[];
  if (!classes.includes('normal')) return bad('Classes must include "normal".');
  if (!numArray(m.mean, nFeat) || !numArray(m.scale, nFeat)) return bad(`mean and scale need ${nFeat} numbers each.`);
  if (!Array.isArray(m.trees) || m.trees.length < 1 || m.trees.length > MAX_TREES) return bad(`Between 1 and ${MAX_TREES} trees are needed.`);

  let nodes = 0;
  for (let t = 0; t < m.trees.length; t++) {
    const tree = m.trees[t] as Record<string, unknown>;
    if (!tree || typeof tree !== 'object') return bad(`Tree ${t} is not valid.`);
    const left = tree.children_left;
    const right = tree.children_right;
    const feature = tree.feature;
    const threshold = tree.threshold;
    const value = tree.value;
    if (!numArray(left) || !numArray(right) || !numArray(feature) || !numArray(threshold) || !Array.isArray(value)) return bad(`Tree ${t} is missing arrays.`);
    const n = left.length;
    if (n < 1 || n > MAX_NODES_PER_TREE) return bad(`Tree ${t} has too many or no nodes.`);
    if (right.length !== n || feature.length !== n || threshold.length !== n || value.length !== n) return bad(`Tree ${t} arrays differ in length.`);
    nodes += n;
    if (nodes > MAX_NODES_TOTAL) return bad('The model is too large.');
    for (let i = 0; i < n; i++) {
      const v = value[i];
      if (!numArray(v, classes.length) || v.some((x) => x < 0) || v.reduce((a, b) => a + b, 0) <= 0) return bad(`Tree ${t} node ${i} has bad values.`);
      const leaf = left[i] === -1;
      if (leaf) {
        if (right[i] !== -1) return bad(`Tree ${t} node ${i} is half a leaf.`);
        continue;
      }
      // Children always come after their parent, which also rules out loops.
      if (!Number.isInteger(left[i]) || !Number.isInteger(right[i]) || left[i] <= i || right[i] <= i || left[i] >= n || right[i] >= n) {
        return bad(`Tree ${t} node ${i} points to a bad child.`);
      }
      if (!Number.isInteger(feature[i]) || feature[i] < 0 || feature[i] >= nFeat) return bad(`Tree ${t} node ${i} uses an unknown feature.`);
    }
  }
  return {
    ok: true,
    model: m as unknown as ForestModel,
    info: { trees: m.trees.length, classes, nodes },
  };
}

const dir = () => new Directory(Paths.document, 'model');
const file = () => new File(dir(), 'forest.json');

let cached: { model: ForestModel; info: ModelInfo } | null = null;

/** The imported model, if there is a valid one. Call `loadModel()` once at start-up first. */
export const getModel = () => cached;

export async function loadModel(): Promise<ModelInfo | null> {
  cached = null;
  try {
    const f = file();
    if (!f.exists) return null;
    const v = validateForest(JSON.parse(await f.text()));
    if (v.ok) cached = { model: v.model, info: v.info };
    return v.ok ? v.info : null;
  } catch {
    return null;
  }
}

/** Validate then save an imported file's text. Returns the error text when it is rejected. */
export async function saveModelText(text: string): Promise<{ ok: true; info: ModelInfo } | { ok: false; error: string }> {
  if (text.length > MAX_MODEL_BYTES) return { ok: false, error: 'The file is too large.' };
  let json: unknown;
  try {
    json = JSON.parse(text);
  } catch {
    return { ok: false, error: 'Not valid JSON.' };
  }
  const v = validateForest(json);
  if (!v.ok) return v;
  const d = dir();
  if (!d.exists) d.create({ intermediates: true });
  const f = file();
  if (f.exists) f.delete();
  await f.write(text);
  cached = { model: v.model, info: v.info };
  return { ok: true, info: v.info };
}

export function removeModel() {
  const f = file();
  if (f.exists) f.delete();
  cached = null;
}
