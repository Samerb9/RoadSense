import * as Haptics from '@/haptics';
import { StyleSheet, type PressableProps, type StyleProp, type ViewStyle } from 'react-native';

import { radii, useTheme } from '@/theme';
import { PressableScale } from './PressableScale';
import { Text } from './Text';

type Props = Omit<PressableProps, 'style'> & {
  title: string;
  kind?: 'primary' | 'secondary' | 'danger';
  /** Light impact on press. On for the main action of a flow only. */
  haptic?: boolean;
  style?: StyleProp<ViewStyle>;
};

export function Button({ title, kind = 'primary', haptic = false, style, onPress, disabled, ...rest }: Props) {
  const { colors } = useTheme();
  const fill = kind === 'primary' ? colors.accent : kind === 'danger' ? colors.danger : colors.surface;
  const fg = kind === 'secondary' ? colors.text : kind === 'primary' ? colors.onAccent : colors.onDanger;
  return (
    <PressableScale
      accessibilityRole="button"
      accessibilityState={{ disabled: !!disabled }}
      disabled={disabled}
      onPress={(e) => {
        if (haptic) Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
        onPress?.(e);
      }}
      style={[styles.button, { backgroundColor: fill }, style]}
      {...rest}
    >
      <Text variant="bodyStrong" style={{ color: fg }}>
        {title}
      </Text>
    </PressableScale>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: 56,
    borderRadius: radii.lg,
    paddingHorizontal: 18,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
