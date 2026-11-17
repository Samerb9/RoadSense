import AsyncStorage from '@react-native-async-storage/async-storage';

export type SetupPrefs = { route_name: string; car: string; mount: string };
const KEY = 'roadsense.setup.v1';

export const DEFAULT_PREFS: SetupPrefs = { route_name: '', car: '', mount: 'dashboard' };

export async function loadPrefs(): Promise<SetupPrefs> {
  try {
    const raw = await AsyncStorage.getItem(KEY);
    return raw ? { ...DEFAULT_PREFS, ...JSON.parse(raw) } : DEFAULT_PREFS;
  } catch {
    return DEFAULT_PREFS;
  }
}

export async function savePrefs(p: SetupPrefs): Promise<void> {
  await AsyncStorage.setItem(KEY, JSON.stringify(p));
}
