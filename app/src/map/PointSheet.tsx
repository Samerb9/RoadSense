import Ionicons from '@expo/vector-icons/Ionicons';
import * as Haptics from '@/haptics';
import { Pressable, StyleSheet, View } from 'react-native';

import { Button } from '@/components/Button';
import { FadeIn } from '@/components/FadeIn';
import { GlassSurface } from '@/components/Glass';
import { SettingsRow } from '@/components/SettingsRow';
import { Text } from '@/components/Text';
import { CLASS_INFO } from '@/labeling/classes';
import type { MapPoint } from '@/lib/types';
import { MIN_TOUCH, radii, useTheme } from '@/theme';
import type { Feedback } from './feedback';

const SOURCE_TEXT = { label: 'Your label', detection: 'Detected on this phone', merged: 'Merged from all drives' } as const;

/** Detail card for one map point. Sits on the map, so it uses the map control surface. */
export function PointSheet({
  p,
  feedback,
  onFeedback,
  onClose,
  bottom,
}: {
  p: MapPoint;
  feedback?: Feedback;
  onFeedback: (fb: Feedback | null) => void;
  onClose: () => void;
  bottom: number;
}) {
  const { colors } = useTheme();
  const info = CLASS_INFO[p.class];
  const date = (s: string) => new Date(s).toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
  const toggle = (fb: Feedback) => {
    Haptics.selectionAsync();
    onFeedback(feedback === fb ? null : fb);
  };

  return (
    <FadeIn style={[styles.wrap, { bottom }]} rise={28}>
    <GlassSurface style={styles.sheet}>
      <View style={styles.head}>
        <View style={[styles.icon, { backgroundColor: colors.accent }]}>
          <Ionicons name={info.icon} size={22} color={colors.onAccent} />
        </View>
        <View style={{ flex: 1 }}>
          <Text variant="heading">{info.title}</Text>
          <Text variant="caption" tone="muted">
            {p.sample ? 'Sample data' : SOURCE_TEXT[p.source]}
          </Text>
        </View>
        <Pressable onPress={onClose} accessibilityRole="button" accessibilityLabel="Close" style={styles.close}>
          <Ionicons name="close" size={22} color={colors.text} />
        </Pressable>
      </View>

      <View>
        <SettingsRow title="Confidence" value={`${Math.round(p.confidence * 100)}%`} />
        <SettingsRow divider title="Confirmed" value={`${p.confirmations} ${p.confirmations === 1 ? 'time' : 'times'}`} />
        <SettingsRow divider title="Seen" value={p.first_seen === p.last_seen ? date(p.first_seen) : `${date(p.first_seen)} to ${date(p.last_seen)}`} />
      </View>

      <View style={{ flexDirection: 'row', gap: 10 }}>
        {(['false_alarm', 'fixed'] as const).map((fb) => (
          <Button
            key={fb}
            title={fb === 'fixed' ? 'Fixed' : 'False alarm'}
            kind={feedback === fb ? 'primary' : 'secondary'}
            onPress={() => toggle(fb)}
            style={{ flex: 1, minHeight: MIN_TOUCH + 4 }}
          />
        ))}
      </View>
    </GlassSurface>
    </FadeIn>
  );
}

const styles = StyleSheet.create({
  wrap: { position: 'absolute', left: 12, right: 12 },
  sheet: { borderRadius: radii.lg + 8, overflow: 'hidden', padding: 16, gap: 8 },
  head: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  icon: { width: 40, height: 40, borderRadius: 20, alignItems: 'center', justifyContent: 'center' },
  close: { width: MIN_TOUCH, height: MIN_TOUCH, alignItems: 'center', justifyContent: 'center' },
});
