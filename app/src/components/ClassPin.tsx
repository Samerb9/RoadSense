import Ionicons from '@expo/vector-icons/Ionicons';
import { View } from 'react-native';

import { CLASS_INFO } from '@/labeling/classes';
import type { LabelClass } from '@/lib/types';
import { useTheme } from '@/theme';

/**
 * A map pin: a round badge with the icon of an event type and a small pointer underneath.
 * It is on purpose not just a round dot, so it never looks like the system dot that shows your own
 * location when the two land in the same place. The pointer tip is the spot, so place it with
 * `anchor={{ x: 0.5, y: 1 }}`. No rotation is used, because map markers can fail to draw rotated views.
 */
export function ClassPin({ cls, size = 30, opacity = 1 }: { cls: LabelClass; size?: number; opacity?: number }) {
  const { colors } = useTheme();
  const tip = Math.round(size * 0.3);
  return (
    <View style={{ alignItems: 'center', opacity }}>
      <View
        style={{
          width: size,
          height: size,
          borderRadius: size / 2,
          backgroundColor: colors.accent,
          borderWidth: 2,
          borderColor: colors.page,
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <Ionicons name={CLASS_INFO[cls].icon} size={Math.round(size * 0.55)} color={colors.onAccent} />
      </View>
      <View
        style={{
          width: 0,
          height: 0,
          marginTop: -3,
          borderLeftWidth: tip * 0.7,
          borderRightWidth: tip * 0.7,
          borderTopWidth: tip,
          borderLeftColor: 'transparent',
          borderRightColor: 'transparent',
          borderTopColor: colors.accent,
        }}
      />
    </View>
  );
}
