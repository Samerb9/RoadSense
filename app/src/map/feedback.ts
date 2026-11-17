import AsyncStorage from '@react-native-async-storage/async-storage';

export type Feedback = 'false_alarm' | 'fixed';
const KEY = 'roadsense.feedback.v1';

/** Local feedback on map points, used later in the error analysis (and sent to the API once it exists). */
export async function loadFeedback(): Promise<Record<string, Feedback>> {
  try {
    return JSON.parse((await AsyncStorage.getItem(KEY)) ?? '{}');
  } catch {
    return {};
  }
}

export async function setFeedback(id: string, fb: Feedback | null): Promise<Record<string, Feedback>> {
  const all = await loadFeedback();
  if (fb) all[id] = fb;
  else delete all[id];
  await AsyncStorage.setItem(KEY, JSON.stringify(all));
  return all;
}
