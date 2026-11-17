import { GlassView, isGlassEffectAPIAvailable, isLiquidGlassAvailable } from 'expo-glass-effect';
import { useEffect, useState, type ReactNode } from 'react';
import { AccessibilityInfo, Platform, StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import Ionicons from '@expo/vector-icons/Ionicons';

import { MIN_TOUCH, useTheme } from '@/theme';
import { PressableScale } from './PressableScale';

// Some iOS 26 betas lack the API and crash on it, so both checks are needed.
function glassSupported() {
  if (Platform.OS !== 'ios') return false;
  try {
    return isGlassEffectAPIAvailable() && isLiquidGlassAvailable();
  } catch {
    return false;
  }
}
const SUPPORTED = glassSupported();

function useReduceTransparency() {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    void AccessibilityInfo.isReduceTransparencyEnabled().then(setReduced);
    const sub = AccessibilityInfo.addEventListener('reduceTransparencyChanged', setReduced);
    return () => sub.remove();
  }, []);
  return reduced;
}

/**
 * A Liquid Glass surface (iOS 26). Falls back to the map control fill with a hairline border when
 * glass is unavailable or Reduce Transparency is on. Shape comes from `style` (borderRadius).
 */
export function GlassSurface({ children, style, interactive = false }: { children?: ReactNode; style?: StyleProp<ViewStyle>; interactive?: boolean }) {
  const { colors, dark } = useTheme();
  const reduced = useReduceTransparency();
  if (!SUPPORTED || reduced) {
    return (
      <View style={[{ backgroundColor: colors.mapControl, borderColor: colors.border, borderWidth: StyleSheet.hairlineWidth }, style]}>{children}</View>
    );
  }
  return (
    <GlassView style={style} glassEffectStyle="regular" isInteractive={interactive} colorScheme={dark ? 'dark' : 'light'}>
      {children}
    </GlassView>
  );
}

/** A round Liquid Glass icon button. */
export function GlassIconButton({
  icon,
  label,
  onPress,
  style,
}: {
  icon: React.ComponentProps<typeof Ionicons>['name'];
  label: string;
  onPress: () => void;
  style?: StyleProp<ViewStyle>;
}) {
  const { colors } = useTheme();
  const size = MIN_TOUCH + 8;
  return (
    <PressableScale onPress={onPress} scaleTo={0.92} accessibilityRole="button" accessibilityLabel={label} style={[{ width: size, height: size }, style]}>
      <GlassSurface interactive style={{ width: size, height: size, borderRadius: size / 2, alignItems: 'center', justifyContent: 'center' }}>
        <Ionicons name={icon} size={22} color={colors.text} />
      </GlassSurface>
    </PressableScale>
  );
}
