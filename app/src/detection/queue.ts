import AsyncStorage from '@react-native-async-storage/async-storage';

import { mergeRepeats } from './merge';
import type { Detection } from './types';

const KEY = 'roadsense.detections.v1';
/** Keep the queue bounded. Oldest uploaded detections go first. */
const MAX = 2000;

async function read(): Promise<Detection[]> {
  try {
    return JSON.parse((await AsyncStorage.getItem(KEY)) ?? '[]') as Detection[];
  } catch {
    return [];
  }
}

async function write(list: Detection[]) {
  // slice(-MAX) keeps the end of the array, so unsent detections go last and uploaded ones are dropped first.
  const trimmed = list.length > MAX ? [...list.filter((d) => d.uploaded), ...list.filter((d) => !d.uploaded)].slice(-MAX) : list;
  await AsyncStorage.setItem(KEY, JSON.stringify(trimmed));
}

export const listDetections = read;

/** Only detection fields are stored. Raw samples never enter the queue. */
export async function addDetection(d: Detection) {
  const list = await read();
  if (list.some((x) => x.id === d.id)) return;
  list.push(d);
  await write(list);
}

export async function pendingDetections(limit = 200): Promise<Detection[]> {
  return (await read()).filter((d) => !d.uploaded).slice(0, limit);
}

export async function markUploaded(ids: string[]) {
  const set = new Set(ids);
  await write((await read()).map((d) => (set.has(d.id) ? { ...d, uploaded: true } : d)));
}

/** A refused detection leaves the pending list so it cannot block the ones behind it. */
export async function markRejected(ids: string[]) {
  const set = new Set(ids);
  await write((await read()).map((d) => (set.has(d.id) ? { ...d, uploaded: true, rejected: true } : d)));
}

export async function clearDetections() {
  await AsyncStorage.removeItem(KEY);
}

/**
 * Merge repeated detections in the saved queue: within one drive, detections close together (`MERGE_GAP_MS`, 3 s) become one alert,
 * keeping the most confident. For detections saved before the app merged runs itself.
 */
export async function mergeSavedDetections(): Promise<{ before: number; after: number }> {
  const list = await read();
  const merged = mergeRepeats(list, { group: (d) => d.drive_id, better: (a, b) => a.confidence > b.confidence });
  if (merged.length < list.length) await AsyncStorage.setItem(KEY, JSON.stringify(merged));
  return { before: list.length, after: merged.length };
}
