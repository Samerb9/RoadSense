import AsyncStorage from '@react-native-async-storage/async-storage';

import { createForestDetector } from './detectors/forest';
import { createMockDetector } from './detectors/mock';
import { getModel } from './model';
import { createThresholdDetector, DEFAULT_THRESHOLD } from './detectors/threshold';
import type { Detector } from './types';

export type DetectorId = 'threshold' | 'threshold-speed' | 'model' | 'mock';
export type DetectorSettings = { id: DetectorId; k: number };

const KEY = 'roadsense.detector.v1';
export const DEFAULT_SETTINGS: DetectorSettings = { id: 'threshold', k: DEFAULT_THRESHOLD };

const BASE_CHOICES: { id: DetectorId; title: string }[] = [
  { id: 'threshold', title: 'Threshold' },
  { id: 'threshold-speed', title: 'Speed adjusted' },
  { id: 'mock', title: 'Mock' },
];

/** The detectors to offer. "Model" appears only once a model has been imported. */
export const detectorChoices = (): { id: DetectorId; title: string }[] =>
  getModel() ? [{ id: 'model', title: 'Model' }, ...BASE_CHOICES] : BASE_CHOICES;

/** How big a jolt counts. Low needs a bigger one (fewer detections), High reacts to smaller ones. */
export const SENSITIVITY = [
  { id: 'low', title: 'Low', k: 5, bars: 1 },
  { id: 'medium', title: 'Medium', k: 3, bars: 2 },
  { id: 'high', title: 'High', k: 2, bars: 3 },
] as const;

export const presetOf = (k: number) => SENSITIVITY.find((p) => p.k === k)?.id ?? null;

export function buildDetector(s: DetectorSettings): Detector {
  if (s.id === 'mock') return createMockDetector();
  const model = getModel();
  if (s.id === 'model' && model) return createForestDetector(model.model);
  return createThresholdDetector({ k: s.k, speedAdjusted: s.id === 'threshold-speed' });
}

/**
 * The detector Auto mode uses: the imported model when there is one, otherwise the threshold
 * detector scaled by speed at the chosen sensitivity. Never the Mock.
 */
export function autoDetector(s: DetectorSettings): Detector {
  const model = getModel();
  if (model) return createForestDetector(model.model);
  return createThresholdDetector({ k: s.k, speedAdjusted: true });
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
