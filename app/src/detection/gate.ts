/**
 * Speed gate: with a gate set, a window counts only if the car was moving at least that fast. This keeps
 * a phone being picked up, set down or tapped while standing still from being read as a pothole.
 * No gate means everything passes (manual Detect, used for trying the app at a desk).
 */
export function passesSpeedGate(meanSpeedMps: number, gateMps: number | undefined): boolean {
  if (gateMps == null) return true;
  return meanSpeedMps >= gateMps;
}
