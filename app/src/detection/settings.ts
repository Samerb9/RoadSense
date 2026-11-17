import AsyncStorage from '@react-native-async-storage/async-storage';

import { createMockDetector } from './detectors/mock';
import { createThresholdDetector, DEFAULT_THRESHOLD } from './detectors/threshold';
import type { Detector } from './types';

export type DetectorId = 'threshold' | 'threshold-speed' | 'mock';
export type DetectorSettings = { id: DetectorId; k: number };

const KEY = 'roadsense.detector.v1';
export const DEFAULT_SETTINGS: DetectorSettings = { id: 'threshold', k: DEFAULT_THRESHOLD };

export const DETECTOR_CHOICES: { id: DetectorId; title: string }[] = [
  { id: 'threshold', title: 'Threshold' },
  { id: 'threshold-speed', title: 'Speed adjusted' },
  { id: 'mock', title: 'Mock' },
];

/** How big a jolt counts. Low needs a bigger one (fewer detections), High reacts to smaller ones. */
export const SENSITIVITY = [
  { id: 'low', title: 'Low', k: 5, bars: 1 },
  { id: 'medium', title: 'Medium', k: 3, bars: 2 },
  { id: 'high', title: 'High', k: 2, bars: 3 },
] as const;

export const presetOf = (k: number) => SENSITIVITY.find((p) => p.k === k)?.id ?? null;

export function buildDetector(s: DetectorSettings): Detector {
  if (s.id === 'mock') return createMockDetector();
  return createThresholdDetector({ k: s.k, speedAdjusted: s.id === 'threshold-speed' });
}

/** Measurements are for a real detector, so Mock falls back to the plain threshold. */
export function measuredSettings(s: DetectorSettings): DetectorSettings {
  return s.id === 'mock' ? { ...s, id: 'threshold' } : s;
}

export async function loadDetectorSettings(): Promise<DetectorSettings> {
  try {
    const raw = await AsyncStorage.getItem(KEY);
    return raw ? { ...DEFAULT_SETTINGS, ...JSON.parse(raw) } : DEFAULT_SETTINGS;
  } catch {
    return DEFAULT_SETTINGS;
  }
}

export async function saveDetectorSettings(s: DetectorSettings) {
  await AsyncStorage.setItem(KEY, JSON.stringify(s));
}
