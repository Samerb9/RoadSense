import * as Application from 'expo-application';
import { File } from 'expo-file-system';
import { useCallback, useEffect, useState } from 'react';
import { ScrollView, StyleSheet, Switch, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Card } from '@/components/Card';
import { useConfirmationSheet } from '@/components/ConfirmationSheet';
import { PressableScale } from '@/components/PressableScale';
import { SectionLabel } from '@/components/SectionLabel';
import { SettingsRow } from '@/components/SettingsRow';
import { Text } from '@/components/Text';
import { clearDetections, listDetections, mergeSavedDetections } from '@/detection/queue';
import { getModel, removeModel, saveModelText } from '@/detection/model';
import * as Haptics from '@/haptics';
import { setPrefs, usePrefs, type Units } from '@/settings/prefs';
import { deleteAllDrives, listDrives, mergeAutoDriveLabels } from '@/storage/drives';
import { MIN_TOUCH, radii, useTheme } from '@/theme';

export default function SettingsScreen() {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const prefs = usePrefs();
  const { confirm, sheet } = useConfirmationSheet();
  const [counts, setCounts] = useState<{ drives: number; detections: number } | null>(null);
  const [modelTrees, setModelTrees] = useState<number | null>(() => getModel()?.info.trees ?? null);
  const [modelError, setModelError] = useState<string | null>(null);
  const [mergeResult, setMergeResult] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const [d, q] = await Promise.all([listDrives(), listDetections()]);
    setCounts({ drives: d.length, detections: q.length });
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh();
  }, [refresh]);

  const unit = (u: Units, title: string, sub: string) => {
    const on = prefs.units === u;
    return (
      <PressableScale
        key={u}
        scaleTo={0.97}
        accessibilityRole="radio"
        accessibilityState={{ selected: on }}
        onPress={() => {
          Haptics.selectionAsync();
          setPrefs({ units: u });
        }}
        style={[styles.unit, { backgroundColor: on ? colors.accent : colors.surface }]}
      >
        <Text variant="bodyStrong" style={{ color: on ? colors.onAccent : colors.text }}>
          {title}
        </Text>
        <Text variant="caption" style={{ color: on ? colors.onAccent : colors.textMuted }}>
          {sub}
        </Text>
      </PressableScale>
    );
  };

  const importModel = async () => {
    setModelError(null);
    try {
      const picked = await File.pickFileAsync({ mimeTypes: ['application/json', 'text/plain', '*/*'] });
      if (picked.canceled) return;
      const r = await saveModelText(await picked.result.text());
      if (r.ok) {
        setModelTrees(r.info.trees);
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      } else {
        setModelError(r.error);
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Warning);
      }
    } catch {
      setModelError('Couldn’t read that file.');
    }
  };

  const version = `${Application.nativeApplicationVersion ?? 'dev'} (${Application.nativeBuildVersion ?? '0'})`;

  return (
    <ScrollView contentInsetAdjustmentBehavior="automatic" contentContainerStyle={{ padding: 16, paddingBottom: insets.bottom + 24, gap: 20 }}>
      <View style={{ gap: 8 }}>
        <SectionLabel>Units</SectionLabel>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          {unit('metric', 'Metric', 'km, km/h')}
          {unit('imperial', 'Imperial', 'mi, mph')}
        </View>
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>Feedback</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <View style={styles.switchRow}>
            <Text style={{ flex: 1 }}>Haptics</Text>
            <View style={{ height: 56, justifyContent: 'center' }}>
              <Switch
                value={prefs.haptics}
                onValueChange={(v) => {
                  setPrefs({ haptics: v });
                  if (v) Haptics.selectionAsync();
                }}
                trackColor={{ true: colors.accent, false: colors.border }}
                ios_backgroundColor={colors.border}
                accessibilityLabel="Haptics"
              />
            </View>
          </View>
        </Card>
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>Model</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Model" icon="cube-outline" value={modelTrees != null ? `${modelTrees} trees` : 'None'} onPress={importModel} />
          {modelTrees != null ? (
            <SettingsRow
              divider
              title="Remove model"
              icon="trash-outline"
              tone="danger"
              onPress={() =>
                confirm({
                  title: 'Remove the model?',
                  message: 'Detection goes back to the threshold detector.',
                  keepLabel: 'Keep model',
                  confirmLabel: 'Remove',
                  onConfirm: () => {
                    removeModel();
                    setModelTrees(null);
                    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
                  },
                })
              }
            />
          ) : null}
        </Card>
        {modelError ? (
          <Text variant="caption" tone="danger">
            {modelError}
          </Text>
        ) : null}
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>Data on this phone</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Drives" value={counts ? String(counts.drives) : '–'} />
          <SettingsRow divider title="Detections" value={counts ? String(counts.detections) : '–'} />
          <SettingsRow
            divider
            title="Delete all drives"
            icon="trash-outline"
            tone="danger"
            onPress={() =>
              confirm({
                title: 'Delete all drives?',
                message: `${counts?.drives ?? 0} drives and their labels will be removed from this phone. Shared copies are not affected.`,
                keepLabel: 'Keep drives',
                confirmLabel: 'Delete all',
                onConfirm: () => {
                  deleteAllDrives();
                  Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
                  refresh();
                },
              })
            }
          />
          <SettingsRow
            divider
            title="Merge repeated detections"
            icon="git-merge-outline"
            onPress={() =>
              confirm({
                title: 'Merge repeated detections?',
                message:
                  'Detections less than 2 seconds apart are one jolt reported several times. They are merged into one, in your saved detections and in your Auto drives. Each Auto drive keeps its original labels in labels_before_merge.csv.',
                keepLabel: 'Not now',
                confirmLabel: 'Merge',
                onConfirm: async () => {
                  const q = await mergeSavedDetections();
                  const a = await mergeAutoDriveLabels();
                  setMergeResult(`Detections ${q.before} to ${q.after}. Auto drive labels ${a.before} to ${a.after} in ${a.drives} ${a.drives === 1 ? 'drive' : 'drives'}.`);
                  Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
                  refresh();
                },
              })
            }
          />
          <SettingsRow
            divider
            title="Delete detections"
            icon="trash-outline"
            tone="danger"
            onPress={() =>
              confirm({
                title: 'Delete detections?',
                message: 'Detections saved on this phone are removed. Ones already sent to a server stay there.',
                keepLabel: 'Keep detections',
                confirmLabel: 'Delete',
                onConfirm: async () => {
                  await clearDetections();
                  Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
                  refresh();
                },
              })
            }
          />
        </Card>
        {mergeResult ? (
          <Text variant="caption" tone="muted" accessibilityLiveRegion="polite">
            {mergeResult}
          </Text>
        ) : null}
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>About</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Version" value={version} />
        </Card>
        <Text variant="caption" tone="muted">
          Drives stay on this phone. Only the position, type and confidence of a detection can be sent to your own server, and only when you turn that on.
        </Text>
      </View>

      {sheet}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  unit: { flex: 1, minHeight: MIN_TOUCH + 16, borderRadius: radii.lg, paddingHorizontal: 14, justifyContent: 'center', gap: 2 },
  switchRow: { minHeight: 56, flexDirection: 'row', alignItems: 'center', gap: 12 },
});
