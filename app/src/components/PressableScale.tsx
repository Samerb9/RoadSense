import { Animated, Pressable, type PressableProps, type StyleProp, type ViewStyle, useAnimatedValue } from 'react-native';

import { motion, useReducedMotion } from '@/motion';

const AnimatedPressable = Animated.createAnimatedComponent(Pressable);

type Props = Omit<PressableProps, 'style'> & {
  style?: StyleProp<ViewStyle>;
  /** How far it shrinks while held. */
  scaleTo?: number;
};

/**
 * Pressable that eases down while held and springs back on release, on the native driver,
 * so it stays smooth while the JS thread is busy (for example while recording at 50 Hz).
 * Layout styles such as flex apply to the pressable itself.
 */
export function PressableScale({ style, scaleTo = 0.97, onPressIn, onPressOut, disabled, ...rest }: Props) {
  const scale = useAnimatedValue(1);
  const reduced = useReducedMotion();

  const to = (v: number) => {
    if (reduced) return;
    Animated.spring(scale, { toValue: v, ...motion.spring }).start();
  };

  return (
    <AnimatedPressable
      disabled={disabled}
      onPressIn={(e) => {
        to(scaleTo);
        onPressIn?.(e);
      }}
      onPressOut={(e) => {
        to(1);
        onPressOut?.(e);
      }}
      style={[style, { transform: [{ scale }] }, disabled && { opacity: 0.4 }]}
      {...rest}
    />
  );
}
