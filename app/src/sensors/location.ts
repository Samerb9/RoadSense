import * as Location from 'expo-location';

import type { GpsFix } from '@/lib/types';

export async function ensureLocationPermission(): Promise<boolean> {
  const p = await Location.getForegroundPermissionsAsync();
  if (p.granted) return true;
  return (await Location.requestForegroundPermissionsAsync()).granted;
}

export async function watchGps(onFix: (f: GpsFix) => void): Promise<Location.LocationSubscription> {
  return Location.watchPositionAsync(
    { accuracy: Location.Accuracy.BestForNavigation, timeInterval: 1000, distanceInterval: 0 },
    (loc) =>
      onFix({
        t_ms: loc.timestamp,
        lat: loc.coords.latitude,
        lon: loc.coords.longitude,
        speed_mps: loc.coords.speed != null && loc.coords.speed >= 0 ? loc.coords.speed : null,
        acc_m: loc.coords.accuracy ?? null,
      }),
  );
}
