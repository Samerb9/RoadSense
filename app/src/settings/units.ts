import type { Units } from './prefs';

const MPS_TO_KMH = 3.6;
const MPS_TO_MPH = 2.2369362920544;
const KM_TO_MI = 0.621371192;

export const speedUnit = (u: Units) => (u === 'imperial' ? 'mph' : 'km/h');
export const distanceUnit = (u: Units) => (u === 'imperial' ? 'mi' : 'km');

/** Speed from metres per second, as a number in the chosen unit. */
export const speedValue = (mps: number, u: Units) => mps * (u === 'imperial' ? MPS_TO_MPH : MPS_TO_KMH);
export const distanceValue = (km: number, u: Units) => (u === 'imperial' ? km * KM_TO_MI : km);

export const fmtSpeed = (mps: number | null | undefined, u: Units) => (mps == null ? '–' : speedValue(mps, u).toFixed(0));
export const fmtDistance = (km: number, u: Units, digits = 1) => distanceValue(km, u).toFixed(digits);
