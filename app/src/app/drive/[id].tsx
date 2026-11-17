import Ionicons from '@expo/vector-icons/Ionicons';
import * as Haptics from '@/haptics';
import { router, Stack, useLocalSearchParams } from 'expo-router';
import { useEffect, useState } from 'react';
import { ScrollView, StyleSheet, View } from 'react-native';
import MapView, { Marker, Polyline } from 'react-native-maps';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ClassDot } from '@/components/ClassDot';
import { useConfirmationSheet } from '@/components/ConfirmationSheet';
import { useTextPromptSheet } from '@/components/TextPromptSheet';
import { SectionLabel } from '@/components/SectionLabel';
import { SettingsRow } from '@/components/SettingsRow';
import { fmtDuration, Stat } from '@/components/Stat';
import { Text } from '@/components/Text';
import { CLASS_INFO } from '@/labeling/classes';
import { LABEL_CLASSES, type DriveMeta, type LabelEvent } from '@/lib/types';
import { deleteDrive, readLabels, readMeta, renameDrive } from '@/storage/drives';
import { getRoute, regionFor, type RoutePoint } from '@/storage/route';
import { shareDriveZip } from '@/storage/exportZip';
import { radii, useTheme } from '@/theme';

export default function DriveDetail() {
  const { id, fresh } = useLocalSearchParams<{ id: string; fresh?: string }>();
  const justRecorded = fresh === '1';
  const insets = useSafeAreaInsets();
  const { colors, dark } = useTheme();
  const { confirm, sheet } = useConfirmationSheet();
  const { prompt, sheet: promptSheet } = useTextPromptSheet();
  const [m, setM] = useState<DriveMeta | null>(null);
  const [located, setLocated] = useState<number | null>(null);
  const [route, setRoute] = useState<RoutePoint[]>([]);
  const [pins, setPins] = useState<LabelEvent[]>([]);
  const [track, setTrack] = useState(true);
  const [sharing, setSharing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    readMeta(id).then(setM);
    readLabels(id).then((ls) => {
      setLocated(ls.filter((l) => l.lat != null && l.lon != null).length);
      setPins(ls.filter((l) => l.lat != null && l.lon != null));
    });
    getRoute(id).then(setRoute);
    // Marker icons need a moment to draw, then they are frozen so the map stays smooth.
    const t = setTimeout(() => setTrack(false), 1200);
    return () => clearTimeout(t);
  }, [id]);

  // The header is set from the first render (not after the data loads), so it never flickers.
  const header = (
    <>
      <Stack.Screen options={{ title: m?.route_name ?? '', headerBackVisible: !justRecorded, gestureEnabled: !justRecorded }} />
      <Stack.Toolbar placement="right">
        <Stack.Toolbar.Button
          icon="pencil"
          accessibilityLabel="Rename"
          disabled={!m}
          onPress={() =>
            m &&
            prompt({
              title: 'Rename',
              label: 'Route',
              initial: m.route_name,
              onSave: async (name) => {
                await renameDrive(m.drive_id, name);
                setM({ ...m, route_name: name });
              },
            })
          }
        />
        {justRecorded ? (
          <Stack.Toolbar.Button variant="done" onPress={() => router.dismissAll()}>
            Done
          </Stack.Toolbar.Button>
        ) : null}
      </Stack.Toolbar>
    </>
  );

  if (!m) return <View style={{ flex: 1 }}>{header}</View>;

  const dur = m.ended_at ? Date.parse(m.ended_at) - Date.parse(m.started_at) : 0;
  const hzTone = m.measured_hz == null ? undefined : m.measured_hz >= 45 ? 'accent' : 'danger';
  const status = m.recovered ? 'Recovered after interruption' : m.ended_at ? 'Complete' : 'In progress';

  const share = async () => {
    setSharing(true);
    setError(null);
    try {
      await shareDriveZip(m.drive_id);
    } catch {
      setError('Couldn’t export this drive. Try again.');
    } finally {
      setSharing(false);
    }
  };

  const remove = () =>
    confirm({
      title: 'Delete this drive?',
      message: `${m.route_name}, ${new Date(m.started_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}. The data can’t be recovered.`,
      keepLabel: 'Keep drive',
      confirmLabel: 'Delete',
      onConfirm: () => {
        deleteDrive(m.drive_id);
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
        router.back();
      },
    });

  return (
    <ScrollView
      contentInsetAdjustmentBehavior="automatic"
      contentContainerStyle={{ padding: 16, paddingBottom: insets.bottom + 24, gap: 16 }}
    >
      {header}

      {route.length > 1 ? (
        <View style={styles.map} accessibilityLabel="Map of the route with the labels marked">
          <MapView
            style={StyleSheet.absoluteFill}
            initialRegion={regionFor(route) ?? undefined}
            userInterfaceStyle={dark ? 'dark' : 'light'}
            scrollEnabled={false}
            zoomEnabled={false}
            rotateEnabled={false}
            pitchEnabled={false}
            showsCompass={false}
            toolbarEnabled={false}
          >
            <Polyline coordinates={route.map(([latitude, longitude]) => ({ latitude, longitude }))} strokeColor={colors.accent} strokeWidth={5} lineCap="round" lineJoin="round" />
            {pins.map((l, i) => (
              <Marker key={`${l.t_ms}-${i}`} coordinate={{ latitude: l.lat as number, longitude: l.lon as number }} tracksViewChanges={track}>
                <ClassDot cls={l.label} size={30} />
              </Marker>
            ))}
          </MapView>
        </View>
      ) : null}

      <Card>
        <View style={styles.stats}>
          <Stat label="duration" value={fmtDuration(dur)} />
          <Stat label="km" value={m.distance_km.toFixed(1)} />
          <Stat label="Hz" value={m.measured_hz != null ? String(m.measured_hz) : '–'} tone={hzTone} />
          <Stat label="gaps" value={String(m.n_gaps)} tone={m.n_gaps ? 'danger' : undefined} />
        </View>
      </Card>

      {m.ended_at ? (
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Review labels" icon="analytics-outline" onPress={() => router.push({ pathname: '/drive/review', params: { id: m.drive_id } })} />
        </Card>
      ) : null}

      <View style={{ gap: 8 }}>
        <SectionLabel>Labels</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          {LABEL_CLASSES.map((c, i) => (
            <View key={c} style={[styles.labelRow, i > 0 && { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border }]}>
              <Ionicons name={CLASS_INFO[c].icon} size={22} color={colors.accentText} />
              <Text style={{ flex: 1 }}>{CLASS_INFO[c].title}</Text>
              <Text tabular>{m.n_labels_by_class[c]}</Text>
            </View>
          ))}
        </Card>
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>Details</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Status" value={status} />
          <SettingsRow divider title="Date" value={new Date(m.started_at).toLocaleString()} />
          <SettingsRow divider title="Car" value={m.car} />
          <SettingsRow divider title="Mount" value={m.mount} />
          <SettingsRow divider title="Phone" value={m.phone_model} />
          <SettingsRow divider title="Samples" value={String(m.n_samples)} />
          <SettingsRow divider title="Labels with GPS" value={located == null ? '–' : `${located} of ${Object.values(m.n_labels_by_class).reduce((a, b) => a + b, 0)}`} />
          <SettingsRow divider title="Calibration" value={m.calib_gravity ? `std ${m.calib_std?.toFixed(3)}` : 'Skipped'} />
        </Card>
      </View>

      {error ? (
        <Text variant="caption" tone="danger">
          {error}
        </Text>
      ) : null}

      <View style={{ gap: 10 }}>
        <Button title={sharing ? 'Preparing…' : 'Share as zip'} haptic onPress={share} disabled={sharing || !m.ended_at} />
        <Button title="Delete drive" kind="secondary" onPress={remove} />
      </View>

      {sheet}
      {promptSheet}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  map: { height: 220, borderRadius: radii.lg, overflow: 'hidden' },
  stats: { flexDirection: 'row', justifyContent: 'space-around' },
  labelRow: { minHeight: 56, flexDirection: 'row', alignItems: 'center', gap: 12 },
});
