import { useEffect, type ReactNode } from 'react';
import { Animated, type StyleProp, type ViewStyle, useAnimatedValue } from 'react-native';

import { motion, useReducedMotion } from '@/motion';

/** Eases its children in (fade and a short rise) when mounted. Native driver. */
export function FadeIn({ children, style, rise = 16 }: { children: ReactNode; style?: StyleProp<ViewStyle>; rise?: number }) {
  const p = useAnimatedValue(0);
  const reduced = useReducedMotion();
  useEffect(() => {
    if (reduced) {
      p.setValue(1);
      return;
    }
    Animated.spring(p, { toValue: 1, ...motion.spring }).start();
  }, [p, reduced]);
  return (
    <Animated.View style={[style, { opacity: p, transform: [{ translateY: p.interpolate({ inputRange: [0, 1], outputRange: [rise, 0] }) }] }]}>
      {children}
    </Animated.View>
  );
}

/** Keeps children mounted while it fades out, so a control can leave smoothly. */
export function Fade({ visible, children, style }: { visible: boolean; children: ReactNode; style?: StyleProp<ViewStyle> }) {
  const p = useAnimatedValue(visible ? 1 : 0);
  const reduced = useReducedMotion();
  useEffect(() => {
    if (reduced) {
      p.setValue(visible ? 1 : 0);
      return;
    }
    Animated.timing(p, { toValue: visible ? 1 : 0, duration: visible ? motion.base : motion.exit, easing: visible ? motion.easeOut : motion.easeIn, useNativeDriver: true }).start();
  }, [visible, p, reduced]);
  return (
    <Animated.View pointerEvents={visible ? 'auto' : 'none'} accessibilityElementsHidden={!visible} importantForAccessibility={visible ? 'auto' : 'no-hide-descendants'} style={[style, { opacity: p }]}>
      {children}
    </Animated.View>
  );
}
