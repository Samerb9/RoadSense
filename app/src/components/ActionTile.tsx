import Ionicons from '@expo/vector-icons/Ionicons';
import { StyleSheet, View } from 'react-native';

import { radii, useTheme } from '@/theme';
import { PressableScale } from './PressableScale';
import { Text } from './Text';

/**
 * A big tile for the main things you can do. An icon and one word say what it is,
 * so there is nothing to read. `primary` is the brand fill, `soft` is the quiet one.
 */
export function ActionTile({
  icon,
  title,
  onPress,
  tone = 'soft',
  live = false,
  style,
}: {
  icon: React.ComponentProps<typeof Ionicons>['name'];
  title: string;
  onPress: () => void;
  tone?: 'primary' | 'soft' | 'danger';
  /** Something is running. Shown with a filled dot in the corner. */
  live?: boolean;
  style?: object;
}) {
  const { colors } = useTheme();
  const fill = tone === 'primary' ? colors.accent : tone === 'danger' ? colors.danger : colors.surface;
  const fg = tone === 'primary' ? colors.onAccent : tone === 'danger' ? colors.onDanger : colors.text;
  const bubble = tone === 'soft' ? colors.accent : 'rgba(255,255,255,0.28)';
  const bubbleIcon = tone === 'soft' ? colors.onAccent : fg;
  return (
    <PressableScale accessibilityRole="button" accessibilityLabel={title} scaleTo={0.96} onPress={onPress} style={[styles.tile, { backgroundColor: fill }, style]}>
      <View style={[styles.bubble, { backgroundColor: bubble }]}>
        <Ionicons name={icon} size={26} color={bubbleIcon} />
      </View>
      <View style={styles.row}>
        <Text variant="heading" style={{ color: fg }}>
          {title}
        </Text>
        {live ? <View style={[styles.dot, { backgroundColor: fg }]} /> : null}
      </View>
    </PressableScale>
  );
}

const styles = StyleSheet.create({
  tile: { flex: 1, minHeight: 136, borderRadius: radii.lg + 4, padding: 18, justifyContent: 'space-between' },
  bubble: { width: 48, height: 48, borderRadius: 24, alignItems: 'center', justifyContent: 'center' },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  dot: { width: 10, height: 10, borderRadius: 5 },
});
