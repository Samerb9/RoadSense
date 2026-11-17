import Ionicons from '@expo/vector-icons/Ionicons';
import { View } from 'react-native';

import { CLASS_INFO } from '@/labeling/classes';
import type { LabelClass } from '@/lib/types';
import { useTheme } from '@/theme';

/** A round marker with the icon of an event type. Used on the maps. */
export function ClassDot({ cls, size = 32, opacity = 1 }: { cls: LabelClass; size?: number; opacity?: number }) {
  const { colors } = useTheme();
  return (
    <View
      style={{
        width: size,
        height: size,
        borderRadius: size / 2,
        backgroundColor: colors.accent,
        borderWidth: 2,
        borderColor: colors.page,
        opacity,
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      <Ionicons name={CLASS_INFO[cls].icon} size={Math.round(size * 0.56)} color={colors.onAccent} />
    </View>
  );
}
