import Ionicons from '@expo/vector-icons/Ionicons';
import * as Haptics from '@/haptics';
import { useKeepAwake } from 'expo-keep-awake';
import { router } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { LiveWave } from '@/components/LiveWave';
import { PressableScale } from '@/components/PressableScale';
import { fmtDuration, Stat } from '@/components/Stat';
import { Text } from '@/components/Text';
import { CLASS_INFO } from '@/labeling/classes';
import { LABEL_CLASSES, type LabelClass } from '@/lib/types';
import { session, type SessionStats } from '@/recording/session';
import { usePrefs } from '@/settings/prefs';
import { fmtSpeed, speedUnit } from '@/settings/units';
import { radii, useTheme } from '@/theme';

export default function RecordScreen() {
  useKeepAwake();
  const { colors } = useTheme();
  const { units } = usePrefs();
  const insets = useSafeAreaInsets();
  const [s, setS] = useState<SessionStats | null>(session.stats());
  const [stopping, setStopping] = useState(false);
  const [hint, setHint] = useState(false);
  const hintTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => session.subscribe(setS), []);
  useEffect(() => {
    if (!session.active) router.replace('/');
    return () => {
      if (hintTimer.current) clearTimeout(hintTimer.current);
    };
  }, []);

  const tap = (c: LabelClass) => {
    Haptics.impactAsync(c === 'pothole' ? Haptics.ImpactFeedbackStyle.Heavy : Haptics.ImpactFeedbackStyle.Medium);
    session.label(c);
  };

  const undo = async () => {
    const ev = await session.undo();
    if (ev) Haptics.notificationAsync(Haptics.NotificationFeedbackType.Warning);
  };

  const stop = async () => {
    setStopping(true);
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    const meta = await session.stop();
    // One replace, not pop then push, so there is a single smooth transition. The summary's Done button
    // clears the whole flow back to Drives.
    if (meta) router.replace({ pathname: '/drive/[id]', params: { id: meta.drive_id, fresh: '1' } });
    else router.dismissAll();
  };

  const hz = s?.hz ?? 0;
  const gps = s?.gpsAccM;
  const total = s ? Object.values(s.counts).reduce((a, b) => a + b, 0) : 0;
  const last = s?.lastLabel;

  return (
    <View style={{ flex: 1, padding: 16, paddingBottom: insets.bottom + 12, gap: 12 }}>
      <View style={styles.notice} accessible>
        <Ionicons name="people-outline" size={18} color={colors.accentText} />
        <Text variant="caption" style={{ fontWeight: '600', flex: 1 }}>
          Passenger only. The driver never touches the phone.
        </Text>
      </View>

      <Card style={styles.stats}>
        <Stat label="elapsed" value={fmtDuration(s?.elapsedMs ?? 0)} />
        <Stat label="Hz" value={hz.toFixed(0)} tone={hz >= 45 ? 'accent' : 'danger'} />
        <Stat label="GPS ±m" value={gps != null ? gps.toFixed(0) : '–'} tone={gps == null ? 'danger' : gps <= 15 ? 'accent' : undefined} />
        <Stat label={speedUnit(units)} value={fmtSpeed(s?.speedKmh != null ? s.speedKmh / 3.6 : null, units)} />
        {(s?.gaps ?? 0) > 0 ? <Stat label="gaps" value={String(s?.gaps)} tone="danger" /> : null}
      </Card>

      <LiveWave source={() => session.wave.values()} height={52} />

      <View style={styles.pad}>
        {LABEL_CLASSES.map((c) => {
          const main = c === 'pothole';
          return (
            <PressableScale
              key={c}
              scaleTo={0.95}
              onPress={() => tap(c)}
              accessibilityRole="button"
              accessibilityLabel={`Label ${CLASS_INFO[c].title}. ${s?.counts[c] ?? 0} so far`}
              style={[
                styles.labelBtn,
                main && styles.big,
                { backgroundColor: main ? colors.accent : colors.surface },
              ]}
            >
              <Ionicons name={CLASS_INFO[c].icon} size={main ? 34 : 26} color={main ? colors.onAccent : colors.accentText} />
              <Text variant={main ? 'title' : 'bodyStrong'} style={{ color: main ? colors.onAccent : colors.text }}>
                {CLASS_INFO[c].title}
              </Text>
              <Text variant="bodyStrong" tabular style={{ color: main ? colors.onAccent : colors.textMuted }}>
                {s?.counts[c] ?? 0}
              </Text>
            </PressableScale>
          );
        })}
      </View>

      <Text variant="caption" tone="muted" style={{ textAlign: 'center' }} accessibilityLiveRegion="polite">
        {last ? `Last: ${CLASS_INFO[last.label].title.toLowerCase()}` : 'Tap when the car hits something'}
      </Text>

      <View style={{ flexDirection: 'row', gap: 10 }}>
        <Button title="Undo" kind="secondary" onPress={undo} disabled={!total} style={{ flex: 1 }} />
        <Button
          title={stopping ? 'Saving…' : hint ? 'Keep holding' : 'Hold to stop'}
          kind="danger"
          disabled={stopping}
          onPress={() => {
            setHint(true);
            if (hintTimer.current) clearTimeout(hintTimer.current);
            hintTimer.current = setTimeout(() => setHint(false), 2000);
          }}
          onLongPress={stop}
          delayLongPress={700}
          style={{ flex: 1 }}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  notice: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  stats: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-around', rowGap: 12, paddingVertical: 12 },
  pad: { flex: 1, flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  labelBtn: {
    flexBasis: '47%',
    flexGrow: 1,
    minHeight: 88,
    borderRadius: radii.lg,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 2,
  },
  big: { flexBasis: '100%', minHeight: 150 },
});
