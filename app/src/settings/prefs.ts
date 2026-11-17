import AsyncStorage from '@react-native-async-storage/async-storage';
import { useSyncExternalStore } from 'react';

export type Units = 'metric' | 'imperial';
export type Prefs = {
  /** False until the saved preferences have been read from storage. Not saved. */
  loaded: boolean;
  units: Units;
  /** Taps, label presses and step changes buzz the phone. */
  haptics: boolean;
};

const KEY = 'roadsense.prefs.v1';
export const DEFAULT_PREFS: Prefs = { loaded: false, units: 'metric', haptics: true };

let current: Prefs = DEFAULT_PREFS;
const listeners = new Set<() => void>();

/** The current preferences, readable anywhere without waiting (for example by the haptics wrapper). */
export const getPrefs = () => current;

export async function loadPrefs(): Promise<Prefs> {
  try {
    const raw = await AsyncStorage.getItem(KEY);
    current = { ...DEFAULT_PREFS, ...(raw ? JSON.parse(raw) : {}), loaded: true };
  } catch {
    current = { ...DEFAULT_PREFS, loaded: true };
  }
  listeners.forEach((l) => l());
  return current;
}

export async function setPrefs(patch: Partial<Prefs>): Promise<void> {
  current = { ...current, ...patch };
  listeners.forEach((l) => l());
  const { loaded: _loaded, ...saved } = current;
  await AsyncStorage.setItem(KEY, JSON.stringify(saved)).catch(() => undefined);
}

const subscribe = (l: () => void) => {
  listeners.add(l);
  return () => void listeners.delete(l);
};

/** Preferences that re-render the screen when they change. */
export function usePrefs(): Prefs {
  return useSyncExternalStore(subscribe, getPrefs, getPrefs);
}
