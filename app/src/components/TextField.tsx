import { useEffect, useRef } from 'react';
import { StyleSheet, TextInput, View, type TextInputInstance, type TextInputProps } from 'react-native';

import { radii, useTheme } from '@/theme';
import { Text } from './Text';

/** Sentence-case label above a field. Single line fields show a "done" key. */
/** `fill` is the colour behind the field: the page colour inside a card, the surface colour on a plain sheet. */
export function TextField({ label, fill = 'page', focusAndSelect, ...rest }: TextInputProps & { label: string; fill?: 'page' | 'surface'; focusAndSelect?: boolean }) {
  const { colors } = useTheme();
  const ref = useRef<TextInputInstance>(null);
  // Focus after the screen has settled, so the whole text is selected and typing replaces it.
  useEffect(() => {
    if (!focusAndSelect) return;
    const t = setTimeout(() => ref.current?.focus(), 350);
    return () => clearTimeout(t);
  }, [focusAndSelect]);
  return (
    <View style={{ gap: 6 }}>
      <Text variant="caption" tone="muted" style={{ fontWeight: '600' }}>
        {label}
      </Text>
      <TextInput
        ref={ref}
        selectTextOnFocus={focusAndSelect}
        accessibilityLabel={label}
        returnKeyType="done"
        placeholderTextColor={colors.textMuted}
        style={[styles.input, { color: colors.text, backgroundColor: fill === 'surface' ? colors.surface : colors.page }]}
        {...rest}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  input: { minHeight: 56, borderRadius: radii.md, paddingHorizontal: 16, fontSize: 17 },
});
