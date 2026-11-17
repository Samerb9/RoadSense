import { useEffect, useState } from 'react';
import { AccessibilityInfo, Easing } from 'react-native';

/** One set of motion values for the whole app, so everything moves with the same feel. */
export const motion = {
  /** Quick state changes: press, fade of a small control. */
  fast: 140,
  /** Sheets and overlays appearing. */
  base: 240,
  /** Leaving is quicker than arriving. */
  exit: 180,
  easeOut: Easing.out(Easing.cubic),
  easeIn: Easing.in(Easing.cubic),
  /** A calm spring for things that settle: sheets, the press scale. No bounce. */
  spring: { damping: 22, stiffness: 260, mass: 1, overshootClamping: true, useNativeDriver: true } as const,
};

/** True when the user turned on Reduce Motion. Animations then become instant. */
export function useReducedMotion(): boolean {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    let alive = true;
    AccessibilityInfo.isReduceMotionEnabled().then((v) => alive && setReduced(v));
    const sub = AccessibilityInfo.addEventListener('reduceMotionChanged', setReduced);
    return () => {
      alive = false;
      sub.remove();
    };
  }, []);
  return reduced;
}
