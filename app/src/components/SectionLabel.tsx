import type { StyleProp, TextStyle } from 'react-native';

import { Text } from './Text';

/** Small uppercase label for list sections on detail screens. */
export function SectionLabel({ children, style }: { children: string; style?: StyleProp<TextStyle> }) {
  return (
    <Text variant="label" tone="muted" accessibilityRole="header" style={[{ textTransform: 'uppercase' }, style]}>
      {children}
    </Text>
  );
}
