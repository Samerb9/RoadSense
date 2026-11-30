import Ionicons from '@expo/vector-icons/Ionicons';
import { useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import { Linking, StyleSheet, Switch, View } from 'react-native';

import { armAuto, disarmAuto, useAutoStatus } from '@/auto/service';
import { listDetections } from '@/detection/queue';
import * as Haptics from '@/haptics';
import { useTheme } from '@/theme';
import { Button } from './Button';
import { Card } from './Card';
import { Text } from './Text';

/** How many detections Auto made today. */
async function todayCount() {
  const start = new Date();
  start.setHours(0, 0, 0, 0);
  const list = await listDetections();
  return list.filter((d) => d.source === 'auto' && d.t_ms >= start.getTime()).length;
}

/**
 * The Auto switch. An icon and one word: watching shows the car in the accent colour, a trip in
 * progress shows a live dot. The count is today's automatic detections.
 */
export function AutoRow() {
  const { colors } = useTheme();
  const auto = useAutoStatus();
  const [count, setCount] = useState(0);
  const [denied, setDenied] = useState(false);
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(() => {
    todayCount().then(setCount);
  }, []);
  useFocusEffect(
    useCallback(() => {
      refresh();
    }, [refresh]),
  );
  // A trip started or a clip was saved: recount.
  useEffect(() => {
    refresh();
  }, [auto.state, auto.clips, refresh]);

  const unavailable = auto.state === 'unavailable';
  const on = auto.state === 'armed' || auto.state === 'driving';
  const driving = auto.state === 'driving';

  const toggle = async (next: boolean) => {
    if (busy || unavailable) return;
    setBusy(true);
    Haptics.selectionAsync();
    try {
      if (next) {
        const r = await armAuto();
        setDenied(!r.ok && r.reason === 'denied');
        if (r.ok) Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      } else {
        setDenied(false);
        await disarmAuto();
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card style={{ gap: 12, paddingVertical: 8 }}>
      <View style={styles.row} accessible accessibilityLabel={`Auto, ${unavailable ? 'not in this build' : driving ? 'driving' : on ? 'watching' : 'off'}`}>
        <View style={[styles.bubble, { backgroundColor: driving ? colors.accent : colors.page }]}>
          <Ionicons name={driving ? 'car-sport' : 'car-outline'} size={24} color={driving ? colors.onAccent : on ? colors.accentText : colors.textMuted} />
        </View>
        <Text variant="bodyStrong" style={{ flex: 1 }}>
          Auto
        </Text>
        {driving ? <View style={[styles.dot, { backgroundColor: colors.accent }]} /> : null}
        {count > 0 ? (
          <View style={styles.count}>
            <Ionicons name="location" size={16} color={colors.accentText} />
            <Text variant="caption" tabular>
              {count}
            </Text>
          </View>
        ) : null}
        {unavailable ? (
          <Ionicons name="alert-circle" size={24} color={colors.danger} accessibilityLabel="Auto is not in this build" />
        ) : (
          <View style={{ height: 56, justifyContent: 'center' }}>
            <Switch
              value={on}
              onValueChange={toggle}
              disabled={busy}
              trackColor={{ true: colors.accent, false: colors.border }}
              ios_backgroundColor={colors.border}
              accessibilityLabel="Auto"
            />
          </View>
        )}
      </View>
      {denied ? <Button title="Allow Always in Settings" kind="secondary" onPress={() => Linking.openSettings()} /> : null}
    </Card>
  );
}

const styles = StyleSheet.create({
  row: { minHeight: 56, flexDirection: 'row', alignItems: 'center', gap: 12 },
  bubble: { width: 40, height: 40, borderRadius: 20, alignItems: 'center', justifyContent: 'center' },
  dot: { width: 10, height: 10, borderRadius: 5 },
  count: { flexDirection: 'row', alignItems: 'center', gap: 4 },
});
