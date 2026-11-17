import type { ReactNode } from 'react';
import { StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';

import { radii, useTheme } from '@/theme';

/**
 * A soft filled card with the large radius and no outline. `kind` is kept so call sites can say
 * whether a card opens something (outlined) or just groups information (filled).
 */
export function Card({
  children,
  kind = 'filled',
  style,
}: {
  children: ReactNode;
  kind?: 'outlined' | 'filled';
  style?: StyleProp<ViewStyle>;
}) {
  const { colors } = useTheme();
  return (
    <View
      style={[
        styles.card,
        { backgroundColor: colors.surface },
        style,
      ]}
    >
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: { borderRadius: radii.lg, padding: 18 },
});
