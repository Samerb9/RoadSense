import AsyncStorage from '@react-native-async-storage/async-storage';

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
  const trimmed = list.length > MAX ? [...list.filter((d) => !d.uploaded), ...list.filter((d) => d.uploaded)].slice(-MAX) : list;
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

export async function clearDetections() {
  await AsyncStorage.removeItem(KEY);
}
