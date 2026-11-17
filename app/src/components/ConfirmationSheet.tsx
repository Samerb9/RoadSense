import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { Animated, Modal, Pressable, StyleSheet, View, useAnimatedValue } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { motion, useReducedMotion } from '@/motion';
import { radii, useTheme } from '@/theme';
import { Button } from './Button';
import { Text } from './Text';

type Options = {
  title: string;
  message?: string;
  /** The safe choice, named after what it keeps: "Keep drive". */
  keepLabel: string;
  /** The destructive choice is a plain verb: "Delete". */
  confirmLabel: string;
  onConfirm: () => void;
};

const OFFSCREEN = 320;

/**
 * Bottom sheet confirmation, used instead of a system alert. It slides up while the backdrop fades,
 * and slides away before the modal is removed.
 * const { confirm, sheet } = useConfirmationSheet(); render {sheet} once, call confirm({...}).
 */
export function useConfirmationSheet(): { confirm: (o: Options) => void; sheet: ReactNode } {
  const [opts, setOpts] = useState<Options | null>(null);
  const [mounted, setMounted] = useState(false);
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const reduced = useReducedMotion();
  const progress = useAnimatedValue(0);

  const open = useCallback(
    (o: Options) => {
      setOpts(o);
      setMounted(true);
    },
    [],
  );

  // Slide in once the modal is on screen.
  useEffect(() => {
    if (!mounted) return;
    if (reduced) progress.setValue(1);
    else Animated.spring(progress, { toValue: 1, ...motion.spring }).start();
  }, [mounted, reduced, progress]);

  const close = useCallback(
    (then?: () => void) => {
      const finish = () => {
        setMounted(false);
        setOpts(null);
        then?.();
      };
      if (reduced) {
        progress.setValue(0);
        finish();
        return;
      }
      Animated.timing(progress, { toValue: 0, duration: motion.exit, easing: motion.easeIn, useNativeDriver: true }).start(finish);
    },
    [progress, reduced],
  );

  const sheet = (
    <Modal visible={mounted} transparent animationType="none" onRequestClose={() => close()} statusBarTranslucent>
      <Animated.View style={[StyleSheet.absoluteFill, { backgroundColor: colors.overlay, opacity: progress }]}>
        <Pressable style={StyleSheet.absoluteFill} onPress={() => close()} accessibilityLabel="Dismiss" />
      </Animated.View>
      {opts && (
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
          {opts.message ? <Text tone="muted">{opts.message}</Text> : null}
          <View style={{ gap: 10, marginTop: 8 }}>
            <Button title={opts.confirmLabel} kind="danger" onPress={() => close(opts.onConfirm)} />
            <Button title={opts.keepLabel} kind="secondary" onPress={() => close()} />
          </View>
        </Animated.View>
      )}
    </Modal>
  );
  return { confirm: open, sheet };
}

const styles = StyleSheet.create({
  sheet: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    borderTopLeftRadius: radii.lg + 10,
    borderTopRightRadius: radii.lg + 10,
    padding: 20,
    gap: 6,
  },
});
