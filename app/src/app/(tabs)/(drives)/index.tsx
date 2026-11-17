import Ionicons from '@expo/vector-icons/Ionicons';
import { router, Stack, useFocusEffect } from 'expo-router';
import { useCallback, useMemo, useState } from 'react';
import { RefreshControl, ScrollView, StyleSheet, TextInput, View } from 'react-native';

import { useServerStatus } from '@/api/status';
import { setSimulation, useAutoStatus } from '@/auto/service';
import { ActionTile } from '@/components/ActionTile';
import { AutoRow } from '@/components/AutoRow';
import { Card } from '@/components/Card';
import { useConfirmationSheet } from '@/components/ConfirmationSheet';
import { EmptyState } from '@/components/EmptyState';
import { PressableScale } from '@/components/PressableScale';
import { SectionLabel } from '@/components/SectionLabel';
import { ServerNotice } from '@/components/ServerNotice';
import { fmtDuration, Stat } from '@/components/Stat';
import { Text } from '@/components/Text';
import { detection } from '@/detection/runner';
import { CLASS_INFO } from '@/labeling/classes';
import { LABEL_CLASSES, type DriveMeta } from '@/lib/types';
import { session } from '@/recording/session';
import { distanceUnit, fmtDistance } from '@/settings/units';
import { usePrefs } from '@/settings/prefs';
import * as Haptics from '@/haptics';
import { deleteDrive, listDrives } from '@/storage/drives';
import { shareDrivesZip } from '@/storage/exportZip';
import { radii, useTheme } from '@/theme';

export default function DrivesScreen() {
  const { colors } = useTheme();
  const { units } = usePrefs();
  const [drives, setDrives] = useState<DriveMeta[] | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [busy, setBusy] = useState({ recording: false, detecting: false });
  const [query, setQuery] = useState('');
  const [selecting, setSelecting] = useState(false);
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [sharing, setSharing] = useState(false);
  const { confirm, sheet } = useConfirmationSheet();
  const server = useServerStatus();
  const auto = useAutoStatus();

  const load = useCallback(async () => {
    setBusy({ recording: session.active, detecting: detection.running });
    setDrives(await listDrives());
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load]),
  );

  const totals = useMemo(() => {
    const list = drives ?? [];
    return {
      drives: list.length,
      km: list.reduce((a, d) => a + d.distance_km, 0),
      labels: list.reduce((a, d) => a + Object.values(d.n_labels_by_class).reduce((x, y) => x + y, 0), 0),
    };
  }, [drives]);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return (drives ?? []).filter((d) => !q || `${d.route_name} ${d.car}`.toLowerCase().includes(q));
  }, [drives, query]);

  const toggle = (id: string) => {
    Haptics.selectionAsync();
    setPicked((p) => {
      const n = new Set(p);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });
  };

  const stopSelecting = () => {
    setSelecting(false);
    setPicked(new Set());
  };

  const shareIds = async (ids: string[]) => {
    if (!ids.length || sharing) return;
    setSharing(true);
    try {
      await shareDrivesZip(ids);
    } finally {
      setSharing(false);
    }
  };

  const askDelete = () =>
    confirm({
      title: `Delete ${picked.size} ${picked.size === 1 ? 'drive' : 'drives'}?`,
      message: 'Their data and labels are removed from this phone. Shared copies are not affected.',
      keepLabel: 'Keep drives',
      confirmLabel: 'Delete',
      onConfirm: () => {
        picked.forEach((id) => deleteDrive(id));
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
        stopSelecting();
        load();
      },
    });

  return (
    <ScrollView
      style={{ backgroundColor: colors.page }}
      contentInsetAdjustmentBehavior="automatic"
      contentContainerStyle={{ paddingHorizontal: 16, paddingTop: 4, paddingBottom: 120, gap: 24 }}
      refreshControl={
        <RefreshControl
          refreshing={refreshing}
          onRefresh={async () => {
            setRefreshing(true);
            await load();
            setRefreshing(false);
          }}
        />
      }
    >
      {selecting ? (
        <>
          <Stack.Toolbar placement="left">
            <Stack.Toolbar.Button accessibilityLabel="Cancel" onPress={stopSelecting}>
              Cancel
            </Stack.Toolbar.Button>
          </Stack.Toolbar>
          <Stack.Toolbar placement="right">
            <Stack.Toolbar.Button icon="square.and.arrow.up" accessibilityLabel="Share" disabled={picked.size === 0} onPress={() => shareIds([...picked])} />
            <Stack.Toolbar.Button icon="trash" accessibilityLabel="Delete" disabled={picked.size === 0} onPress={askDelete} />
          </Stack.Toolbar>
        </>
      ) : (
        <Stack.Toolbar placement="right">
          <Stack.Toolbar.Menu icon="ellipsis.circle" title="More" accessibilityLabel="More">
            <Stack.Toolbar.Menu inline title="Drives">
              <Stack.Toolbar.MenuAction icon="checkmark.circle" disabled={!totals.drives} onPress={() => setSelecting(true)}>
                Select
              </Stack.Toolbar.MenuAction>
              <Stack.Toolbar.MenuAction
                icon="square.and.arrow.up"
                disabled={!totals.drives}
                onPress={() => shareIds((drives ?? []).filter((d) => d.ended_at).map((d) => d.drive_id))}
              >
                Share all
              </Stack.Toolbar.MenuAction>
            </Stack.Toolbar.Menu>
            <Stack.Toolbar.Menu inline title="Tools">
              <Stack.Toolbar.MenuAction hidden={!__DEV__} icon="car" isOn={auto.simulating} onPress={() => setSimulation(!auto.simulating)}>
                Simulate driving
              </Stack.Toolbar.MenuAction>
              <Stack.Toolbar.MenuAction icon="scope" onPress={() => router.push('/detect')}>
                Detect
              </Stack.Toolbar.MenuAction>
              <Stack.Toolbar.MenuAction icon="waveform.path.ecg" onPress={() => router.push('/debug/sensors')}>
                Sensor check
              </Stack.Toolbar.MenuAction>
              <Stack.Toolbar.MenuAction icon="speedometer" onPress={() => router.push('/performance')}>
                Performance
              </Stack.Toolbar.MenuAction>
              <Stack.Toolbar.MenuAction icon="network" onPress={() => router.push('/server')}>
                Server
              </Stack.Toolbar.MenuAction>
              <Stack.Toolbar.MenuAction icon="gearshape" onPress={() => router.push('/settings')}>
                Settings
              </Stack.Toolbar.MenuAction>
            </Stack.Toolbar.Menu>
          </Stack.Toolbar.Menu>
        </Stack.Toolbar>
      )}

      <View style={styles.titleRow}>
        <Text variant="title" accessibilityRole="header" style={{ flex: 1 }}>
          Drives
        </Text>
        <ServerNotice status={server} />
      </View>

      <View style={styles.tiles}>
        {busy.recording ? (
          <ActionTile icon="radio-button-on" title="Recording" tone="danger" live onPress={() => router.push('/drive/record')} />
        ) : (
          <ActionTile icon="radio-button-on" title="Record" tone="primary" onPress={() => router.push('/drive/new')} />
        )}
        {busy.detecting ? <ActionTile icon="pulse" title="Detecting" live onPress={() => router.push('/detect')} /> : null}
      </View>

      <AutoRow />

      {totals.drives > 0 ? (
        <Card style={styles.overview}>
          <Stat label="drives" value={String(totals.drives)} />
          <Stat label={distanceUnit(units)} value={fmtDistance(totals.km, units)} />
          <Stat label="labels" value={String(totals.labels)} />
        </Card>
      ) : null}

      <View style={{ gap: 12 }}>
        {drives != null && drives.length > 4 ? (
          <View style={[styles.search, { backgroundColor: colors.surface }]}>
            <Ionicons name="search" size={18} color={colors.textMuted} />
            <TextInput
              value={query}
              onChangeText={setQuery}
              placeholder="Search"
              placeholderTextColor={colors.textMuted}
              style={[styles.searchInput, { color: colors.text }]}
              returnKeyType="search"
              autoCorrect={false}
              accessibilityLabel="Search drives"
            />
          </View>
        ) : null}
        {drives != null && drives.length > 0 ? <SectionLabel>{selecting ? `${picked.size} selected` : 'Recent'}</SectionLabel> : null}
        {drives == null ? (
          <SkeletonRows />
        ) : drives.length === 0 ? (
          <EmptyState title="No drives yet" />
        ) : (
          shown.map((d) => <DriveRow key={d.drive_id} d={d} selecting={selecting} selected={picked.has(d.drive_id)} onToggle={() => toggle(d.drive_id)} />)
        )}
      </View>
      {sheet}
    </ScrollView>
  );
}

function DriveRow({ d, selecting, selected, onToggle }: { d: DriveMeta; selecting: boolean; selected: boolean; onToggle: () => void }) {
  const { colors } = useTheme();
  const { units } = usePrefs();
  const dur = d.ended_at ? Date.parse(d.ended_at) - Date.parse(d.started_at) : 0;
  const counts = LABEL_CLASSES.filter((c) => d.n_labels_by_class[c] > 0);
  const status = d.recovered ? 'Recovered' : d.ended_at ? null : 'In progress';
  return (
    <PressableScale
      accessibilityRole="button"
      scaleTo={0.985}
      accessibilityState={{ selected: selecting ? selected : undefined }}
      onPress={() => (selecting ? onToggle() : router.push({ pathname: '/drive/[id]', params: { id: d.drive_id } }))}
    >
      <Card style={{ gap: 8 }}>
        <View style={styles.rowTop}>
          {selecting ? <Ionicons name={selected ? 'checkmark-circle' : 'ellipse-outline'} size={24} color={selected ? colors.accentText : colors.textMuted} /> : null}
          {d.auto ? <Ionicons name="car-sport-outline" size={18} color={colors.accentText} accessibilityLabel="Auto" /> : null}
          <Text variant="bodyStrong" numberOfLines={1} style={{ flex: 1 }}>
            {d.route_name}
          </Text>
          {status ? (
            <Text variant="caption" tone="accent">
              {status}
            </Text>
          ) : null}
          {selecting ? null : <Ionicons name="chevron-forward" size={18} color={colors.textMuted} />}
        </View>
        <Text variant="caption" tone="muted">
          {new Date(d.started_at).toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' })} · {fmtDuration(dur)} ·{' '}
          {fmtDistance(d.distance_km, units)} {distanceUnit(units)}
        </Text>
        {counts.length > 0 ? (
          <View style={styles.counts}>
            {counts.map((c) => (
              <View key={c} style={styles.count} accessible accessibilityLabel={`${d.n_labels_by_class[c]} ${CLASS_INFO[c].short}`}>
                <Ionicons name={CLASS_INFO[c].icon} size={16} color={colors.accentText} />
                <Text variant="caption" tabular>
                  {d.n_labels_by_class[c]}
                </Text>
              </View>
            ))}
          </View>
        ) : null}
      </Card>
    </PressableScale>
  );
}

function SkeletonRows() {
  const { colors } = useTheme();
  return (
    <>
      {[0, 1].map((i) => (
        <View key={i} style={{ height: 96, borderRadius: 20, backgroundColor: colors.surface }} />
      ))}
    </>
  );
}

const styles = StyleSheet.create({
  titleRow: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  search: { height: 48, borderRadius: radii.pill, flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 16 },
  searchInput: { flex: 1, fontSize: 17, minHeight: 44 },
  tiles: { flexDirection: 'row', gap: 12 },
  overview: { flexDirection: 'row', justifyContent: 'space-around' },
  rowTop: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  counts: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 16, rowGap: 4 },
  count: { flexDirection: 'row', alignItems: 'center', gap: 5 },
});
