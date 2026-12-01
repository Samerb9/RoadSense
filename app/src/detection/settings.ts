import AsyncStorage from '@react-native-async-storage/async-storage';

import { createForestDetector } from './detectors/forest';
import { createMockDetector } from './detectors/mock';
import { createRoadsenseDetector, hitCutoffForK } from './roadsense/detector';
import { getModel } from './model';
import { createThresholdDetector, DEFAULT_THRESHOLD } from './detectors/threshold';
import type { Detector } from './types';

export type DetectorId = 'roadsense' | 'threshold' | 'threshold-speed' | 'model' | 'mock';
export type DetectorSettings = { id: DetectorId; k: number };

const KEY = 'roadsense.detector.v1';
export const DEFAULT_SETTINGS: DetectorSettings = { id: 'roadsense', k: DEFAULT_THRESHOLD };

const BASE_CHOICES: { id: DetectorId; title: string }[] = [
  { id: 'roadsense', title: 'RoadSense model' },
  { id: 'threshold', title: 'Threshold' },
  { id: 'threshold-speed', title: 'Speed adjusted' },
  // The Mock detector makes up detections to try the app, so release builds do not offer it.
  ...(__DEV__ ? [{ id: 'mock' as const, title: 'Mock' }] : []),
];

/** The detectors to offer. The built-in RoadSense model is always there; "Model" (a random forest) appears once one has been imported. */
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
  if (s.id === 'roadsense') return createRoadsenseDetector(undefined, hitCutoffForK(s.k));
  const model = getModel();
  if (s.id === 'model' && model) return createForestDetector(model.model);
  return createThresholdDetector({ k: s.k, speedAdjusted: s.id === 'threshold-speed' });
}

/**
 * The detector Auto mode uses: an imported forest when there is one, the threshold detector when the
 * user picked a threshold one, otherwise the built-in RoadSense model. Never the Mock.
 */
export function autoDetector(s: DetectorSettings): Detector {
  const model = getModel();
  if (model) return createForestDetector(model.model);
  if (s.id === 'threshold' || s.id === 'threshold-speed') return createThresholdDetector({ k: s.k, speedAdjusted: true });
  return createRoadsenseDetector(undefined, hitCutoffForK(s.k));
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
