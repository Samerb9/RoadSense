import AsyncStorage from '@react-native-async-storage/async-storage';

import { mergeAutoDriveLabels } from '@/storage/drives';
import { mergeSavedDetections } from './queue';

const KEY = 'roadsense.merged-repeats.v3'; // v1 merged with a 2 s gap, v2 with 3 s, v3 with 3 s from the saved originals

/**
 * Detections and Auto drive labels saved before the app merged runs of flagged windows contain one jolt several
 * times. This merges them once, quietly, the first time a version that knows about it starts. Later detections are
 * merged as they are made (runs.ts). Each Auto drive keeps its original labels in labels_before_merge.csv.
 */
export async function mergeOldRepeatsOnce(): Promise<void> {
  try {
    if (await AsyncStorage.getItem(KEY)) return;
    await mergeSavedDetections();
    await mergeAutoDriveLabels();
    await AsyncStorage.setItem(KEY, new Date().toISOString());
  } catch (e) {
    console.warn('merging old repeats failed', e);
  }
}
