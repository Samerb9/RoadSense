import Ionicons from '@expo/vector-icons/Ionicons';
import { Pressable, StyleSheet, View } from 'react-native';

import { useTheme } from '@/theme';
import { Text } from './Text';

type Props = {
  title: string;
  /** Right-aligned value, for example "Off" or a measured number. */
  value?: string;
  icon?: React.ComponentProps<typeof Ionicons>['name'];
  /** A row that opens something shows a chevron. */
  onPress?: () => void;
  /** Hairline divider above, for rows after the first in a card. */
  divider?: boolean;
  tone?: 'default' | 'danger';
};

/** Minimum 56 point row used inside filled cards. */
export function SettingsRow({ title, value, icon, onPress, divider, tone = 'default' }: Props) {
  const { colors } = useTheme();
  const body = (
    <View style={[styles.row, divider && { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border }]}>
      {icon && <Ionicons name={icon} size={22} color={tone === 'danger' ? colors.danger : colors.textMuted} />}
      <Text style={styles.title} tone={tone === 'danger' ? 'danger' : 'default'}>
        {title}
      </Text>
      {value != null && (
        <Text tone="muted" tabular selectable>
          {value}
        </Text>
      )}
      {onPress && <Ionicons name="chevron-forward" size={18} color={colors.textMuted} />}
    </View>
  );
  if (!onPress) return body;
  return (
    <Pressable accessibilityRole="button" onPress={onPress} style={({ pressed }) => ({ opacity: pressed ? 0.6 : 1 })}>
      {body}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { minHeight: 56, flexDirection: 'row', alignItems: 'center', gap: 12 },
  title: { flex: 1 },
});
