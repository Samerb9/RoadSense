import Ionicons from '@expo/vector-icons/Ionicons';
import * as Haptics from '@/haptics';
import { Stack, useLocalSearchParams } from 'expo-router';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { useConfirmationSheet } from '@/components/ConfirmationSheet';
import { EmptyState } from '@/components/EmptyState';
import { PressableScale } from '@/components/PressableScale';
import { SectionLabel } from '@/components/SectionLabel';
import { Text } from '@/components/Text';
import { verticalAccel } from '@/detection/vertical';
import { CLASS_INFO } from '@/labeling/classes';
import { LABEL_CLASSES, type LabelClass, type LabelEvent, type Row } from '@/lib/types';
import { decimate, windowRange } from '@/review/decimate';
import { addLabel, locateAt, moveLabel, removeLabel, retypeLabel } from '@/review/edit';
import { ReviewChart, type ChartMarker } from '@/review/ReviewChart';
import { readLabels, readRows, saveReviewedLabels } from '@/storage/drives';
import { useTheme } from '@/theme';

const ZOOM_MS = 10_000;
const NUDGE_MS = 100;

export default function ReviewScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const { confirm, sheet } = useConfirmationSheet();
  const [rows, setRows] = useState<Row[] | null>(null);
  const [labels, setLabels] = useState<LabelEvent[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [centerMs, setCenterMs] = useState(0);

  useEffect(() => {
    let alive = true;
    (async () => {
      const [r, l] = await Promise.all([readRows(id), readLabels(id)]);
      if (!alive) return;
      setRows(r);
      setLabels(l);
      if (l.length) {
        setSelected(0);
        setCenterMs(l[0].t_ms);
      } else if (r.length) setCenterMs(r[Math.floor(r.length / 2)].t_ms);
    })();
    return () => {
      alive = false;
    };
  }, [id]);

  const times = useMemo(() => (rows ? rows.map((r) => r.t_ms) : []), [rows]);
  const v = useMemo(() => (rows ? verticalAccel(rows) : []), [rows]);
  const t0 = times[0] ?? 0;
  const t1 = times[times.length - 1] ?? 0;
  const yMax = useMemo(() => {
    let m = 0;
    for (const x of v) if (Math.abs(x) > m) m = Math.abs(x);
    return Math.max(4, Math.min(15, m));
  }, [v]);
  const overview = useMemo(() => decimate(v, 220), [v]);
  const zoom = useMemo(() => {
    const { from, to } = windowRange(times, centerMs, ZOOM_MS);
    return { from, to, ...decimate(v.slice(from, to), 220) };
  }, [times, v, centerMs]);

  const fmt = (t: number) => `${((t - t0) / 1000).toFixed(1)} s`;
  const zoomT0 = times[zoom.from] ?? t0;
  const zoomT1 = times[Math.max(zoom.from, zoom.to - 1)] ?? t1;

  const persist = useCallback(
    (next: LabelEvent[]) => {
      setLabels(next);
      saveReviewedLabels(id, next).catch((e) => console.warn('save labels failed', e));
    },
    [id],
  );

  const selectLabel = (i: number) => {
    Haptics.selectionAsync();
    setSelected(i);
    setCenterMs(labels[i].t_ms);
  };

  const moveTo = (t: number) => {
    if (selected == null || !rows) return;
    const clamped = Math.max(t0, Math.min(t1, t));
    const next = moveLabel(labels, selected, locateAt(rows, times, { ...labels[selected], t_ms: Math.round(clamped) }));
    Haptics.selectionAsync();
    persist(next.list);
    setSelected(next.index);
  };

  const addAtCenter = (cls: LabelClass) => {
    if (!rows) return;
    const created = locateAt(rows, times, { t_ms: Math.round(centerMs), label: cls });
    const list = addLabel(labels, created);
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    persist(list);
    setSelected(list.indexOf(created));
  };

  const retype = (cls: LabelClass) => {
    if (selected == null) return;
    Haptics.selectionAsync();
    persist(retypeLabel(labels, selected, cls));
  };

  const askDelete = () => {
    if (selected == null) return;
    const l = labels[selected];
    confirm({
      title: 'Delete this label?',
      message: `${CLASS_INFO[l.label].title} at ${fmt(l.t_ms)}. The original taps stay saved in labels_raw.csv.`,
      keepLabel: 'Keep label',
      confirmLabel: 'Delete',
      onConfirm: () => {
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
        persist(removeLabel(labels, selected));
        setSelected(null);
      },
    });
  };

  const markersFor = (from: number, to: number): ChartMarker[] =>
    labels
      .map((l, i) => ({ l, i }))
      .filter(({ l }) => l.t_ms >= from && l.t_ms <= to)
      .map(({ l, i }) => ({ at: to > from ? (l.t_ms - from) / (to - from) : 0, selected: i === selected }));

  const header = (
    <>
      <Stack.Screen options={{ title: 'Review' }} />
      <Stack.Toolbar placement="right">
        <Stack.Toolbar.Menu icon="ellipsis.circle" title="Label" accessibilityLabel="Label actions">
          <Stack.Toolbar.Menu inline title="Type">
            {LABEL_CLASSES.map((c) => (
              <Stack.Toolbar.MenuAction
                key={c}
                icon={CLASS_INFO[c].sf as never}
                disabled={selected == null}
                isOn={selected != null && labels[selected]?.label === c}
                onPress={() => retype(c)}
              >
                {CLASS_INFO[c].title}
              </Stack.Toolbar.MenuAction>
            ))}
          </Stack.Toolbar.Menu>
          <Stack.Toolbar.Menu title="Add label here" icon="plus.circle">
            {LABEL_CLASSES.map((c) => (
              <Stack.Toolbar.MenuAction key={c} icon={CLASS_INFO[c].sf as never} onPress={() => addAtCenter(c)}>
                {CLASS_INFO[c].title}
              </Stack.Toolbar.MenuAction>
            ))}
          </Stack.Toolbar.Menu>
          <Stack.Toolbar.MenuAction icon="trash" destructive disabled={selected == null} onPress={askDelete}>
            Delete label
          </Stack.Toolbar.MenuAction>
        </Stack.Toolbar.Menu>
      </Stack.Toolbar>
    </>
  );

  if (!rows) return <View style={{ flex: 1 }}>{header}</View>;
  if (rows.length === 0) {
    return (
      <View style={{ flex: 1 }}>
        {header}
        <EmptyState title="No samples in this drive" />
      </View>
    );
  }

  const sel = selected != null ? labels[selected] : null;

  return (
    <ScrollView contentInsetAdjustmentBehavior="automatic" contentContainerStyle={{ padding: 16, paddingBottom: insets.bottom + 24, gap: 16 }}>
      {header}

      <View style={{ gap: 8 }}>
        <SectionLabel>Whole drive</SectionLabel>
        <Card style={{ padding: 8 }}>
          <ReviewChart
            min={overview.min}
            max={overview.max}
            yMax={yMax}
            markers={markersFor(t0, t1)}
            height={90}
            label="Vertical acceleration over the whole drive. Tap to jump to a time."
            onPress={(f) => setCenterMs(t0 + f * (t1 - t0))}
          />
        </Card>
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>{`Zoom, ${fmt(zoomT0)} to ${fmt(zoomT1)}`}</SectionLabel>
        <Card style={{ padding: 8 }}>
          <ReviewChart
            min={zoom.min}
            max={zoom.max}
            yMax={yMax}
            markers={markersFor(zoomT0, zoomT1)}
            height={160}
            label="Vertical acceleration around the selected label. Tap to move the selected label there."
            onPress={sel ? (f) => moveTo(zoomT0 + f * (zoomT1 - zoomT0)) : undefined}
          />
        </Card>
        <Text variant="caption" tone="muted">
          {sel ? 'Tap the zoomed chart to move the selected label, or nudge it.' : 'Select a label below, or add one from the menu at the top.'}
        </Text>
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <Button title="Earlier 0.1 s" kind="secondary" disabled={!sel} onPress={() => sel && moveTo(sel.t_ms - NUDGE_MS)} style={{ flex: 1 }} />
          <Button title="Later 0.1 s" kind="secondary" disabled={!sel} onPress={() => sel && moveTo(sel.t_ms + NUDGE_MS)} style={{ flex: 1 }} />
        </View>
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>{`Labels, ${labels.length}`}</SectionLabel>
        {labels.length === 0 ? (
          <Text tone="muted">No labels yet.</Text>
        ) : (
          <Card style={{ paddingVertical: 0 }}>
            {labels.map((l, i) => (
              <PressableScale
                key={`${l.t_ms}-${i}`}
                scaleTo={0.99}
                accessibilityRole="button"
                accessibilityState={{ selected: i === selected }}
                onPress={() => selectLabel(i)}
                style={[styles.row, i > 0 && { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border }]}
              >
                <Ionicons name={CLASS_INFO[l.label].icon} size={22} color={i === selected ? colors.accentText : colors.textMuted} />
                <Text style={{ flex: 1, fontWeight: i === selected ? '700' : '400' }}>{CLASS_INFO[l.label].title}</Text>
                <Text tone="muted" tabular>
                  {fmt(l.t_ms)}
                </Text>
                {i === selected ? <Ionicons name="checkmark" size={18} color={colors.accentText} /> : null}
              </PressableScale>
            ))}
          </Card>
        )}
      </View>

      {sheet}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  row: { minHeight: 56, flexDirection: 'row', alignItems: 'center', gap: 12 },
});
