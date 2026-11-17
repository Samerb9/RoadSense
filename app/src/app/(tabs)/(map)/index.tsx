import Ionicons from '@expo/vector-icons/Ionicons';
import * as Haptics from '@/haptics';
import * as Location from 'expo-location';
import { Stack, useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { FlatList, Pressable, StyleSheet, View } from 'react-native';
import MapView, { Marker, type Region } from 'react-native-maps';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Card } from '@/components/Card';
import { EmptyState } from '@/components/EmptyState';
import { Fade } from '@/components/FadeIn';
import { useServerStatus } from '@/api/status';
import { GlassIconButton, GlassSurface } from '@/components/Glass';
import { ServerNotice } from '@/components/ServerNotice';
import { Text } from '@/components/Text';
import { loadAllPoints } from '@/data/points';
import { CLASS_INFO } from '@/labeling/classes';
import type { MapPoint } from '@/lib/types';
import { buildIndex, clustersFor } from '@/map/cluster';
import { postFeedback } from '@/api/client';
import { loadServer } from '@/api/config';
import { loadFeedback, setFeedback, type Feedback } from '@/map/feedback';
import { activeFilterCount, CLASS_FILTERS, defaultFilters, SOURCE_FILTERS, toggled } from '@/map/filters';
import { PointSheet } from '@/map/PointSheet';
import { filterPoints, priority, rankPoints } from '@/map/rank';
import { useTheme } from '@/theme';

const BEIRUT: Region = { latitude: 33.888, longitude: 35.5, latitudeDelta: 0.07, longitudeDelta: 0.07 };

export default function MapScreen() {
  const { colors, dark } = useTheme();
  const insets = useSafeAreaInsets();
  const mapRef = useRef<MapView>(null);
  const server = useServerStatus();
  const [points, setPoints] = useState<MapPoint[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [region, setRegion] = useState<Region>(BEIRUT);
  const [filters, setFilters] = useState(defaultFilters());
  const [mode, setMode] = useState<'map' | 'list'>('map');
  const [selected, setSelected] = useState<MapPoint | null>(null);
  const [feedback, setFb] = useState<Record<string, Feedback>>({});
  /** Marker icons are vector glyphs, so markers redraw for a moment after points change, then freeze. */
  const [tracking, setTracking] = useState(true);
  const trackTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  /** Let markers redraw for a moment (icons, selection, filters), then freeze them again. */
  const retrack = useCallback(() => {
    setTracking(true);
    if (trackTimer.current) clearTimeout(trackTimer.current);
    trackTimer.current = setTimeout(() => setTracking(false), 900);
  }, []);
  useEffect(() => () => {
    if (trackTimer.current) clearTimeout(trackTimer.current);
  }, []);

  useFocusEffect(
    useCallback(() => {
      loadAllPoints().then((p) => {
        setPoints(p);
        setLoaded(true);
        retrack();
      });
      loadFeedback().then(setFb);
    }, [setFb, retrack]),
  );

  const visible = useMemo(
    () => filterPoints(points, { classes: filters.classes, sources: filters.sources, minConfidence: filters.confident ? 0.7 : 0 }),
    [points, filters],
  );
  const index = useMemo(() => buildIndex(visible), [visible]);
  const items = useMemo(() => clustersFor(index, region), [index, region]);
  const ranked = useMemo(() => rankPoints(visible), [visible]);
  const activeCount = activeFilterCount(filters);

  const zoomTo = (p: MapPoint) =>
    // Centre slightly south so the point sits above the detail card.
    mapRef.current?.animateToRegion({ latitude: p.lat - 0.0008, longitude: p.lon, latitudeDelta: 0.004, longitudeDelta: 0.004 }, 400);

  const select = (p: MapPoint | null) => {
    setSelected(p);
    retrack();
  };

  const focus = (p: MapPoint) => {
    select(p);
    setMode('map');
    zoomTo(p);
  };

  const recenter = async () => {
    Haptics.selectionAsync();
    try {
      const perm = await Location.requestForegroundPermissionsAsync();
      if (!perm.granted) return;
      const pos = (await Location.getLastKnownPositionAsync()) ?? (await Location.getCurrentPositionAsync({}));
      mapRef.current?.animateToRegion(
        { latitude: pos.coords.latitude, longitude: pos.coords.longitude, latitudeDelta: 0.01, longitudeDelta: 0.01 },
        400,
      );
    } catch {
      // No fix yet. The blue dot appears once a fix arrives.
    }
  };

  // The native tab bar floats over the bottom edge, so floating controls sit above it.
  const bottomInset = insets.bottom + 72;

  return (
    <View style={{ flex: 1, backgroundColor: colors.page }}>
      {/* The map stays mounted in list mode, so switching back never resets the camera. */}
      <MapView
        ref={mapRef}
        style={StyleSheet.absoluteFill}
        initialRegion={BEIRUT}
        userInterfaceStyle={dark ? 'dark' : 'light'}
        onRegionChangeComplete={setRegion}
        showsUserLocation
        showsCompass={false}
        onPress={() => select(null)}
      >
        {items.map((it) =>
          it.kind === 'cluster' ? (
            <Marker
              key={it.id}
              coordinate={{ latitude: it.lat, longitude: it.lon }}
              tracksViewChanges={tracking}
              onPress={() =>
                mapRef.current?.animateToRegion(
                  { latitude: it.lat, longitude: it.lon, latitudeDelta: region.latitudeDelta / 3, longitudeDelta: region.longitudeDelta / 3 },
                  350,
                )
              }
            >
              <View style={[styles.cluster, { backgroundColor: colors.accent, borderColor: colors.page }]}>
                <Text variant="caption" style={{ color: colors.onAccent, fontWeight: '800' }} tabular>
                  {it.count}
                </Text>
              </View>
            </Marker>
          ) : (
            <Marker
              key={it.id}
              coordinate={{ latitude: it.lat, longitude: it.lon }}
              tracksViewChanges={tracking}
              onPress={(e) => {
                e.stopPropagation();
                Haptics.selectionAsync();
                select(it.point);
              }}
            >
              <PointDot p={it.point} selected={selected?.id === it.id} dimmed={!!feedback[it.id]} />
            </Marker>
          ),
        )}
      </MapView>

      {/* No transition between map and list: the swap is instant. The map stays mounted underneath. */}
      {mode === 'list' ? (
        <View style={[StyleSheet.absoluteFill, { backgroundColor: colors.page }]}>
          <FlatList
            data={ranked}
            keyExtractor={(p) => p.id}
            contentContainerStyle={{ paddingTop: insets.top + 56, paddingHorizontal: 16, paddingBottom: bottomInset + 24, gap: 10 }}
            ListHeaderComponent={
              <Text variant="caption" tone="muted" style={{ marginBottom: 4 }}>
                {ranked.length} {ranked.length === 1 ? 'point' : 'points'}, most confirmed first
              </Text>
            }
            ListEmptyComponent={loaded ? <EmptyState title="No points match" /> : undefined}
            renderItem={({ item, index: i }) => (
              <Pressable onPress={() => focus(item)} accessibilityRole="button" style={({ pressed }) => ({ opacity: pressed ? 0.7 : 1 })}>
                <Card kind="outlined" style={styles.listRow}>
                  <Text tone="muted" tabular style={{ width: 28 }}>
                    {i + 1}
                  </Text>
                  <Ionicons name={CLASS_INFO[item.class].icon} size={24} color={colors.accentText} />
                  <View style={{ flex: 1 }}>
                    <Text variant="bodyStrong">
                      {CLASS_INFO[item.class].title}
                      {feedback[item.id] ? `, ${feedback[item.id] === 'fixed' ? 'fixed' : 'false alarm'}` : ''}
                    </Text>
                    <Text variant="caption" tone="muted" tabular>
                      {Math.round(item.confidence * 100)}% · confirmed {item.confirmations}×
                    </Text>
                  </View>
                  <Text tabular tone="muted">
                    {priority(item).toFixed(1)}
                  </Text>
                </Card>
              </Pressable>
            )}
          />
        </View>
      ) : null}

      {/* Native Liquid Glass header items: a filter menu and the list toggle. */}
      <Stack.Toolbar placement="right">
        <Stack.Toolbar.Menu
          icon={activeCount > 0 ? 'line.3.horizontal.decrease.circle.fill' : 'line.3.horizontal.decrease'}
          title="Filters"
          accessibilityLabel="Filters"
        >
          <Stack.Toolbar.Menu inline title="Type">
            {CLASS_FILTERS.map((c) => (
              <Stack.Toolbar.MenuAction
                key={c}
                icon={CLASS_INFO[c].sf as never}
                isOn={filters.classes.has(c)}
                unstable_keepPresented
                onPress={() => {
                  setFilters((f) => ({ ...f, classes: toggled(f.classes, c) }));
                  retrack();
                }}
              >
                {CLASS_INFO[c].title}
              </Stack.Toolbar.MenuAction>
            ))}
          </Stack.Toolbar.Menu>
          <Stack.Toolbar.Menu inline title="Source">
            {SOURCE_FILTERS.map((s) => (
              <Stack.Toolbar.MenuAction
                key={s.key}
                isOn={filters.sources.has(s.key)}
                unstable_keepPresented
                onPress={() => setFilters((f) => ({ ...f, sources: toggled(f.sources, s.key) }))}
              >
                {s.title}
              </Stack.Toolbar.MenuAction>
            ))}
          </Stack.Toolbar.Menu>
          <Stack.Toolbar.Menu inline title="Confidence">
            <Stack.Toolbar.MenuAction isOn={filters.confident} unstable_keepPresented onPress={() => setFilters((f) => ({ ...f, confident: !f.confident }))}>
              70% or more
            </Stack.Toolbar.MenuAction>
          </Stack.Toolbar.Menu>
          <Stack.Toolbar.MenuAction icon="arrow.counterclockwise" destructive onPress={() => setFilters(defaultFilters())}>
            Reset filters
          </Stack.Toolbar.MenuAction>
        </Stack.Toolbar.Menu>
        <Stack.Toolbar.Button
          icon={mode === 'map' ? 'list.bullet' : 'map'}
          accessibilityLabel={mode === 'map' ? 'Show as list' : 'Show on map'}
          onPress={() => {
            Haptics.selectionAsync();
            setMode(mode === 'map' ? 'list' : 'map');
          }}
        />
      </Stack.Toolbar>

      {server.state === 'offline' || (server.state === 'ok' && server.pending > 0) ? (
        <GlassSurface style={[styles.notice, { top: insets.top + 12 }]}>
          <ServerNotice status={server} />
        </GlassSurface>
      ) : null}

      <Fade visible={mode === 'map' && !selected} style={[styles.locate, { bottom: bottomInset }]}>
        <GlassIconButton icon="navigate" label="Center on my location" onPress={recenter} />
      </Fade>

      {mode === 'map' && selected ? (
        <PointSheet
          p={selected}
          feedback={feedback[selected.id]}
          onFeedback={async (fb) => {
            setFb(await setFeedback(selected.id, fb));
            // Real merged potholes also tell the server. Failures are ignored, the local note is kept.
            if (selected.source === 'merged' && !selected.sample) {
              loadServer().then((s) => (s.url ? postFeedback(s, selected.id, fb).catch(() => undefined) : undefined));
            }
          }}
          onClose={() => select(null)}
          bottom={bottomInset - 8}
        />
      ) : null}
    </View>
  );
}

function PointDot({ p, selected, dimmed }: { p: MapPoint; selected: boolean; dimmed: boolean }) {
  const { colors } = useTheme();
  const size = selected ? 40 : 32;
  return (
    <View style={{ alignItems: 'center' }}>
      <View
        style={{
          width: size,
          height: size,
          borderRadius: size / 2,
          backgroundColor: colors.accent,
          opacity: dimmed ? 0.35 : 0.55 + 0.45 * p.confidence,
          borderWidth: 2,
          borderColor: colors.page,
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <Ionicons name={CLASS_INFO[p.class].icon} size={selected ? 22 : 18} color={colors.onAccent} />
      </View>
      {p.confirmations > 1 ? (
        <View style={[styles.badge, { backgroundColor: colors.text }]}>
          <Text variant="label" style={{ color: colors.page, letterSpacing: 0 }} tabular>
            {p.confirmations}
          </Text>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  locate: { position: 'absolute', right: 12 },
  notice: { position: 'absolute', left: 12, height: 44, borderRadius: 22, paddingHorizontal: 14, justifyContent: 'center', overflow: 'hidden' },
  cluster: { minWidth: 38, height: 38, borderRadius: 19, borderWidth: 2, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 8 },
  badge: { position: 'absolute', top: -8, right: -12, borderRadius: 9, paddingHorizontal: 5, minWidth: 18, alignItems: 'center' },
  listRow: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 12 },
});
