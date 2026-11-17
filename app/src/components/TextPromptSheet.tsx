import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { Animated, Keyboard, KeyboardAvoidingView, Modal, Platform, Pressable, StyleSheet, useAnimatedValue } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { motion, useReducedMotion } from '@/motion';
import { radii, useTheme } from '@/theme';
import { Button } from './Button';
import { Text } from './Text';
import { TextField } from './TextField';

type Options = { title: string; label: string; initial: string; saveLabel?: string; onSave: (value: string) => void };

const OFFSCREEN = 360;

/**
 * A bottom sheet with one text field, used instead of a system prompt. It slides up and away
 * like the confirmation sheet. const { prompt, sheet } = useTextPromptSheet().
 */
export function useTextPromptSheet(): { prompt: (o: Options) => void; sheet: ReactNode } {
  const [opts, setOpts] = useState<Options | null>(null);
  const [value, setValue] = useState('');
  const [mounted, setMounted] = useState(false);
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const reduced = useReducedMotion();
  const progress = useAnimatedValue(0);

  const open = useCallback((o: Options) => {
    setOpts(o);
    setValue(o.initial);
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!mounted) return;
    if (reduced) progress.setValue(1);
    else Animated.spring(progress, { toValue: 1, ...motion.spring }).start();
  }, [mounted, reduced, progress]);

  const close = useCallback(
    (then?: () => void) => {
      // iOS can leave a modal on screen if it is removed while a text field inside still holds the keyboard,
      // so the keyboard goes first and the modal is removed a moment after it has hidden.
      Keyboard.dismiss();
      const finish = () => {
        setMounted(false);
        setOpts(null);
        then?.();
      };
      if (reduced) {
        progress.setValue(0);
        setTimeout(finish, 250);
        return;
      }
      Animated.timing(progress, { toValue: 0, duration: motion.exit, easing: motion.easeIn, useNativeDriver: true }).start(() => setTimeout(finish, 120));
    },
    [progress, reduced],
  );

  const sheet = (
    <Modal visible={mounted} transparent animationType="none" onRequestClose={() => close()} statusBarTranslucent>
      <Animated.View style={[StyleSheet.absoluteFill, { backgroundColor: colors.overlay, opacity: progress }]}>
        <Pressable style={StyleSheet.absoluteFill} onPress={() => close()} accessibilityLabel="Dismiss" />
      </Animated.View>
      {opts ? (
        <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.wrap} pointerEvents="box-none">
          <Animated.View
            style={[
              styles.sheet,
              {
                backgroundColor: colors.page,
                paddingBottom: insets.bottom + 16,
                transform: [{ translateY: progress.interpolate({ inputRange: [0, 1], outputRange: [OFFSCREEN, 0] }) }],
              },
            ]}
          >
            <Text variant="heading">{opts.title}</Text>
            <TextField
              label={opts.label}
              fill="surface"
              value={value}
              onChangeText={setValue}
              focusAndSelect
              autoCapitalize="words"
              onSubmitEditing={() => value.trim() && close(() => opts.onSave(value.trim()))}
            />
            <Button title={opts.saveLabel ?? 'Save'} onPress={() => value.trim() && close(() => opts.onSave(value.trim()))} disabled={!value.trim()} />
          </Animated.View>
        </KeyboardAvoidingView>
      ) : null}
    </Modal>
  );
  return { prompt: open, sheet };
}

const styles = StyleSheet.create({
  wrap: { flex: 1, justifyContent: 'flex-end' },
  sheet: { borderTopLeftRadius: radii.lg + 10, borderTopRightRadius: radii.lg + 10, padding: 20, gap: 16 },
});
