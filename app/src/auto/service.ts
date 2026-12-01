import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Battery from 'expo-battery';
import * as Location from 'expo-location';
import { useSyncExternalStore } from 'react';

import { uploadPending } from '@/api/upload';
import { detection } from '@/detection/runner';
import { autoDetector, loadDetectorSettings } from '@/detection/settings';
import type { GpsFix } from '@/lib/types';
import { AUTO, AutoController, type AutoState, type BatteryInfo } from './controller';
import { autoAvailable } from './native';
import { AutoTrip } from './trip';

export const AUTO_TASK = 'roadsense-auto-location';
const KEY = 'roadsense.auto.v1';

const BASE: Location.LocationTaskOptions = {
  pausesUpdatesAutomatically: false,
  showsBackgroundLocationIndicator: true,
  activityType: Location.ActivityType.AutomotiveNavigation,
  foregroundService: { notificationTitle: 'RoadSense', notificationBody: 'Watching for potholes while you drive' },
};
/** Watching: coarse and cheap, one fix about every 100 m. */
const LOW: Location.LocationTaskOptions = { ...BASE, accuracy: Location.Accuracy.Balanced, distanceInterval: 100 };
/** Driving: a fix every second, as the detector needs the speed and position. */
const HIGH: Location.LocationTaskOptions = { ...BASE, accuracy: Location.Accuracy.BestForNavigation, distanceInterval: 0, timeInterval: 1000 };

export type AutoStatus = { state: AutoState | 'unavailable'; simulating: boolean; clips: number };

const controller = new AutoController();
/** The controller's state, read fresh each time (a plain property read would be narrowed by the compiler). */
const stateNow = (): AutoState => controller.state;
let trip: AutoTrip | null = null;
let simulating = false;
let simTimer: ReturnType<typeof setInterval> | null = null;
let lastReal: GpsFix | null = null;
let battery: { info: BatteryInfo | undefined; at: number } = { info: undefined, at: 0 };
let status: AutoStatus = { state: autoAvailable() ? 'off' : 'unavailable', simulating: false, clips: 0 };
const listeners = new Set<() => void>();
/** Serialises start, stop and arm so two location events never start two trips. */
let chain: Promise<unknown> = Promise.resolve();
const serial = <T>(fn: () => Promise<T>): Promise<T> => {
  const next = chain.then(fn, fn);
  chain = next.catch(() => undefined);
  return next;
};

function publish() {
  status = { state: autoAvailable() ? controller.state : 'unavailable', simulating, clips: trip?.clipCount ?? 0 };
  listeners.forEach((l) => l());
}

export const getAutoStatus = () => status;
const subscribe = (l: () => void) => {
  listeners.add(l);
  return () => void listeners.delete(l);
};
export const useAutoStatus = (): AutoStatus => useSyncExternalStore(subscribe, getAutoStatus, getAutoStatus);

async function batteryInfo(): Promise<BatteryInfo | undefined> {
  if (Date.now() - battery.at < 60_000) return battery.info;
  try {
    const level = await Battery.getBatteryLevelAsync();
    const state = await Battery.getBatteryStateAsync();
    battery = { info: level >= 0 ? { level, charging: state === Battery.BatteryState.CHARGING || state === Battery.BatteryState.FULL } : undefined, at: Date.now() };
  } catch {
    battery = { info: undefined, at: Date.now() };
  }
  return battery.info;
}

const startUpdates = async (o: Location.LocationTaskOptions) => {
  if (await Location.hasStartedLocationUpdatesAsync(AUTO_TASK).catch(() => false)) await Location.stopLocationUpdatesAsync(AUTO_TASK);
  await Location.startLocationUpdatesAsync(AUTO_TASK, o);
};
const stopUpdates = async () => {
  if (await Location.hasStartedLocationUpdatesAsync(AUTO_TASK).catch(() => false)) await Location.stopLocationUpdatesAsync(AUTO_TASK);
};

async function startTrip(fix: GpsFix) {
  const det = autoDetector(await loadDetectorSettings());
  trip = new AutoTrip(det.name);
  const t = trip;
  await startUpdates(HIGH).catch(() => undefined);
  await detection.start(det, undefined, { source: 'auto', gpsFeed: true, speedGateMps: AUTO.driveSpeedMps, onClip: (c) => void t.addClip(c).then(publish) });
  detection.feedFix(fix);
  t.addFix(fix.lat, fix.lon, fix.acc_m);
  publish();
}

async function endTrip() {
  detection.stop();
  const t = trip;
  trip = null;
  await t?.finish();
  if (stateNow() !== 'off') await startUpdates(LOW).catch(() => undefined);
  publish();
  // Sends only if a server is set and sending is on.
  uploadPending().catch(() => undefined);
}

/** One location fix, from the background task or from the simulator. */
export function ingestFix(fix: GpsFix): Promise<void> {
  return serial(async () => {
    if (controller.state === 'off') return;
    const action = controller.onFix({ t_ms: fix.t_ms, speed_mps: fix.speed_mps, acc_m: fix.acc_m }, await batteryInfo());
    if (stateNow() === 'driving' || action === 'stop') {
      detection.feedFix(fix);
      trip?.addFix(fix.lat, fix.lon, fix.acc_m);
    }
    if (action === 'start') await startTrip(fix);
    else if (action === 'stop') {
      await endTrip();
      if (stateNow() === 'off') {
        await stopUpdates().catch(() => undefined);
        await AsyncStorage.setItem(KEY, JSON.stringify({ armed: false }));
      }
    }
    publish();
  });
}

/** Called by the background location task. Real fixes are ignored while the simulator is running. */
export function handleLocations(locations: Location.LocationObject[]) {
  for (const l of locations) {
    const speed = l.coords.speed != null && l.coords.speed >= 0 ? l.coords.speed : null;
    const fix: GpsFix = { t_ms: l.timestamp, lat: l.coords.latitude, lon: l.coords.longitude, speed_mps: speed, acc_m: l.coords.accuracy ?? null };
    lastReal = fix;
    if (!simulating) void ingestFix(fix);
  }
}

export type ArmResult = { ok: true } | { ok: false; reason: 'unavailable' | 'denied' | 'error' };

/** Turn Auto on. Asks for "Always" location access (first While Using, then Always). */
export function armAuto(): Promise<ArmResult> {
  return serial(async () => {
    if (!autoAvailable()) return { ok: false, reason: 'unavailable' } as ArmResult;
    try {
      const fg = await Location.requestForegroundPermissionsAsync();
      if (!fg.granted) return { ok: false, reason: 'denied' } as ArmResult;
      const bg = await Location.requestBackgroundPermissionsAsync();
      if (!bg.granted) return { ok: false, reason: 'denied' } as ArmResult;
      await startUpdates(LOW);
      controller.arm();
      await AsyncStorage.setItem(KEY, JSON.stringify({ armed: true }));
      publish();
      return { ok: true } as ArmResult;
    } catch {
      return { ok: false, reason: 'error' } as ArmResult;
    }
  });
}

export function disarmAuto(): Promise<void> {
  return serial(async () => {
    setSimulation(false);
    if (controller.disarm() === 'stop') await endTrip();
    await stopUpdates().catch(() => undefined);
    await AsyncStorage.setItem(KEY, JSON.stringify({ armed: false }));
    publish();
  });
}

/** On app start: if Auto was on and access is still granted, watch again without asking anything. */
export function restoreAuto(): Promise<void> {
  return serial(async () => {
    if (!autoAvailable()) return;
    try {
      const saved = JSON.parse((await AsyncStorage.getItem(KEY)) ?? '{}') as { armed?: boolean };
      if (!saved.armed) return;
      const bg = await Location.getBackgroundPermissionsAsync();
      if (!bg.granted) return;
      await startUpdates(LOW);
      controller.arm();
      publish();
    } catch {
      // Stay off. The switch shows the real state.
    }
  });
}

/**
 * Development only: pretend the car is moving at 43 km/h so the whole Auto path can be tried at a desk.
 * Shake the phone to make jolts.
 */
export function setSimulation(on: boolean) {
  if (on === simulating) return;
  simulating = on;
  if (simTimer) clearInterval(simTimer);
  simTimer = null;
  if (on) {
    const tick = () => void ingestFix({ t_ms: Date.now(), lat: lastReal?.lat ?? 33.8886, lon: lastReal?.lon ?? 35.4955, speed_mps: 12, acc_m: 5 });
    if (!lastReal) {
      Location.getLastKnownPositionAsync()
        .then((p) => p && (lastReal = { t_ms: p.timestamp, lat: p.coords.latitude, lon: p.coords.longitude, speed_mps: null, acc_m: p.coords.accuracy ?? null }))
        .catch(() => undefined);
    }
    tick();
    simTimer = setInterval(tick, 1000);
  }
  publish();
}
