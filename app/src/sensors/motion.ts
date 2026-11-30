import { DeviceMotion, type DeviceMotionMeasurement } from 'expo-sensors';

import type { Sample } from '@/lib/types';
import type { SensorClock } from '@/recording/align';

export const REQUESTED_HZ = 50;

export async function ensureMotionPermission(): Promise<boolean> {
  if (!(await DeviceMotion.isAvailableAsync())) return false;
  const p = await DeviceMotion.getPermissionsAsync();
  if (p.granted) return true;
  return (await DeviceMotion.requestPermissionsAsync()).granted;
}

/** Convert one DeviceMotion event into a Sample (m/s²). Gravity = including − user acceleration. */
export function toSample(m: DeviceMotionMeasurement, clock: SensorClock, nowMs: number): Sample | null {
  const g = m.accelerationIncludingGravity;
  if (!g) return null;
  const u = m.acceleration ?? { x: 0, y: 0, z: 0 };
  const rr = m.rotationRate;
  const rad = Math.PI / 180; // DeviceMotion reports degrees per second
  return {
    t_ms: clock.toWallMs(g.timestamp, nowMs),
    ax: g.x,
    ay: g.y,
    az: g.z,
    gx: g.x - u.x,
    gy: g.y - u.y,
    gz: g.z - u.z,
    wx: rr ? rr.alpha * rad : null,
    wy: rr ? rr.beta * rad : null,
    wz: rr ? rr.gamma * rad : null,
  };
}

export function subscribeMotion(onEvent: (m: DeviceMotionMeasurement) => void, hz = REQUESTED_HZ) {
  DeviceMotion.setUpdateInterval(Math.round(1000 / hz));
  return DeviceMotion.addListener(onEvent);
}
