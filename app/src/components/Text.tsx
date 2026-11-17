import { Text as RNText, type TextProps as RNTextProps } from 'react-native';

import { type, useTheme } from '@/theme';

type Variant = keyof typeof type;
type Tone = 'default' | 'muted' | 'accent' | 'danger';

export type TextProps = RNTextProps & { variant?: Variant; tone?: Tone; tabular?: boolean };

/** All text goes through this, so type scale, colour and Dynamic Type stay consistent. */
export function Text({ variant = 'body', tone = 'default', tabular, style, ...rest }: TextProps) {
  const { colors } = useTheme();
  const color =
    tone === 'muted' ? colors.textMuted : tone === 'accent' ? colors.accentText : tone === 'danger' ? colors.danger : colors.text;
  return (
    <RNText
      maxFontSizeMultiplier={1.3}
      style={[type[variant], { color }, tabular && { fontVariant: ['tabular-nums'] }, style]}
      {...rest}
    />
  );
}
