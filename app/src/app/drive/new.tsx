import Ionicons from '@expo/vector-icons/Ionicons';
import * as Battery from 'expo-battery';
import * as Device from 'expo-device';
import { Paths } from 'expo-file-system';
import { useKeepAwake } from 'expo-keep-awake';
import { router } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Animated, Easing, Linking, ScrollView, StyleSheet, View, useAnimatedValue, type LayoutChangeEvent } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { PressableScale } from '@/components/PressableScale';
import { Text } from '@/components/Text';
import { TextField } from '@/components/TextField';
import * as Haptics from '@/haptics';
import { meanStd, RateMeter, SensorClock } from '@/recording/align';
import { session, type Calibration } from '@/recording/session';
import { ensureLocationPermission, watchGps } from '@/sensors/location';
import { ensureMotionPermission, subscribeMotion, toSample } from '@/sensors/motion';
import { DEFAULT_PREFS, loadPrefs, savePrefs, type SetupPrefs } from '@/storage/prefs';
import { MIN_TOUCH, radii, useTheme } from '@/theme';

const MOUNTS = ['dashboard', 'windshield', 'vent', 'cupholder', 'other'];
const CALIB_MS = 3000;
/** Above this (m/s²) the phone moved, or vibration is too strong to trust the gravity vector. */
const MAX_STD = 0.25;
const MIN_HZ = 45;
const MAX_GPS_M = 25;
const MIN_BATTERY = 0.2;
const MIN_FREE_BYTES = 500 * 1024 * 1024;
/** How long a missing GPS fix is waited for before "Start without GPS" appears. */
const GPS_PATIENCE_MS = 20_000;

type State = 'pending' | 'ok' | 'bad';
type Snapshot = { hz: number; acc: number | null; seconds: number };

export default function RecordSetupScreen() {
  useKeepAwake();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const [p, setP] = useState<SetupPrefs>(DEFAULT_PREFS);
  const [access, setAccess] = useState<'checking' | 'ok' | 'denied'>('checking');
  const [snap, setSnap] = useState<Snapshot>({ hz: 0, acc: null, seconds: 0 });
  const [battery, setBattery] = useState<{ level: number; charging: boolean } | null>(null);
  const [freeBytes] = useState(() => {
    try {
      return Paths.availableDiskSpace;
    } catch {
      return null;
    }
  });
  const [calibrating, setCalibrating] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [starting, setStarting] = useState(false);

  const progress = useAnimatedValue(0);
  const [barWidth, setBarWidth] = useState(0);
  const rate = useRef(new RateMeter(4000));
  const fixAcc = useRef<number | null>(null);
  const vectors = useRef<[number, number, number][] | null>(null);
  const subs = useRef<{ remove(): void }[]>([]);
  const t0 = useRef(0);
  const [auto] = useState(autoName);

  const stopSensors = useCallback(() => {
    subs.current.forEach((s) => s.remove());
    subs.current = [];
  }, []);

  // Saved details, battery, and live sensor checks.
  useEffect(() => {
    let alive = true;
    t0.current = Date.now();
    // The car and mount are remembered. The route starts empty, so each drive gets a fresh name.
    loadPrefs().then((v) => alive && setP({ ...v, route_name: '' }));
    (async () => {
      const level = await Battery.getBatteryLevelAsync();
      const state = await Battery.getBatteryStateAsync();
      if (alive) setBattery({ level, charging: state === Battery.BatteryState.CHARGING || state === Battery.BatteryState.FULL });
    })();
    (async () => {
      const ok = (await ensureMotionPermission()) && (await ensureLocationPermission());
      if (!alive) return;
      setAccess(ok ? 'ok' : 'denied');
      if (!ok) return;
      const clock = new SensorClock();
      subs.current.push(
        subscribeMotion((m) => {
          const s = toSample(m, clock, Date.now());
          if (!s) return;
          rate.current.tick(s.t_ms);
          vectors.current?.push([s.gx, s.gy, s.gz]);
        }),
      );
      const gps = await watchGps((f) => (fixAcc.current = f.acc_m));
      if (alive) subs.current.push(gps);
      else gps.remove();
    })();
    const ui = setInterval(() => {
      setSnap({ hz: rate.current.hz(), acc: fixAcc.current, seconds: (Date.now() - t0.current) / 1000 });
    }, 500);
    return () => {
      alive = false;
      clearInterval(ui);
      stopSensors();
    };
  }, [stopSensors]);

  const sensor: State = snap.seconds < 2 || snap.hz === 0 ? 'pending' : snap.hz >= MIN_HZ ? 'ok' : 'bad';
  const gps: State = snap.acc == null ? 'pending' : snap.acc <= MAX_GPS_M ? 'ok' : 'bad';
  const power: State = battery == null ? 'pending' : battery.charging || battery.level >= MIN_BATTERY ? 'ok' : 'bad';
  const space: State = freeBytes == null ? 'ok' : freeBytes >= MIN_FREE_BYTES ? 'ok' : 'bad';
  const ready = access === 'ok' && sensor === 'ok' && gps === 'ok' && space === 'ok';
  const gpsWaitedLong = gps !== 'ok' && snap.seconds * 1000 > GPS_PATIENCE_MS && sensor === 'ok';

  const begin = async (calibrate: boolean) => {
    setProblem(null);
    let cal: Calibration | null = null;
    if (calibrate) {
      setCalibrating(true);
      progress.setValue(0);
      const vs: [number, number, number][] = [];
      vectors.current = vs;
      Animated.timing(progress, { toValue: 1, duration: CALIB_MS, easing: Easing.linear, useNativeDriver: true }).start();
      await new Promise((r) => setTimeout(r, CALIB_MS));
      vectors.current = null;
      const { mean, std } = meanStd(vs);
      if (vs.length < 20 || std > MAX_STD) {
        setCalibrating(false);
        progress.setValue(0);
        setProblem('Hold the phone still');
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Warning);
        return;
      }
      cal = { gravity: mean.map((x) => Math.round(x * 1000) / 1000) as Calibration['gravity'], std };
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    }
    setStarting(true);
    try {
      await savePrefs(p);
      stopSensors();
      await session.start({ ...p, route_name: p.route_name.trim() || auto }, cal);
      router.replace('/drive/record');
    } catch {
      setProblem('Couldn’t start. Try again.');
      setStarting(false);
      setCalibrating(false);
    }
  };

  const row = (icon: React.ComponentProps<typeof Ionicons>['name'], title: string, value: string, state: State) => (
    <View style={styles.checkRow} accessible accessibilityLabel={`${title} ${value}`}>
      <Ionicons name={icon} size={22} color={colors.textMuted} />
      <Text style={{ flex: 1 }}>{title}</Text>
      <Text tone="muted" tabular>
        {value}
      </Text>
      {state === 'pending' ? (
        <ActivityIndicator size="small" color={colors.textMuted} style={styles.status} />
      ) : (
        <Ionicons name={state === 'ok' ? 'checkmark-circle' : 'alert-circle'} size={24} color={state === 'ok' ? colors.accentText : colors.danger} style={styles.status} />
      )}
    </View>
  );

  const busy = calibrating || starting;

  return (
    <View style={{ flex: 1 }}>
      <ScrollView
        contentInsetAdjustmentBehavior="automatic"
        keyboardShouldPersistTaps="handled"
        contentContainerStyle={{ padding: 16, paddingBottom: 24, gap: 16 }}
      >
        <Card style={{ paddingVertical: 6 }}>
          {row('pulse', 'Sensor', snap.hz > 0 ? `${snap.hz.toFixed(0)} Hz` : '', sensor)}
          {row('location', 'GPS', snap.acc != null ? `±${snap.acc.toFixed(0)} m` : '', gps)}
          {row(battery?.charging ? 'battery-charging' : 'battery-half', 'Battery', battery ? `${Math.round(battery.level * 100)}%` : '', power)}
          {row('save-outline', 'Storage', freeBytes != null ? `${(freeBytes / 1024 ** 3).toFixed(0)} GB` : '', space)}
        </Card>

        <Card style={{ gap: 16 }}>
          <TextField
            label="Route"
            value={p.route_name}
            onChangeText={(route_name) => setP({ ...p, route_name })}
            placeholder={auto}
            autoCapitalize="words"
          />
          <TextField label="Car" value={p.car} onChangeText={(car) => setP({ ...p, car })} placeholder={Device.modelName ?? 'Car'} autoCapitalize="words" />
          <View style={styles.chips}>
            {MOUNTS.map((m) => {
              const on = p.mount === m;
              return (
                <PressableScale
                  key={m}
                  scaleTo={0.94}
                  accessibilityRole="radio"
                  accessibilityState={{ selected: on }}
                  onPress={() => {
                    Haptics.selectionAsync();
                    setP({ ...p, mount: m });
                  }}
                  style={[styles.chip, { backgroundColor: on ? colors.accent : colors.page }]}
                >
                  <Text variant="caption" style={{ color: on ? colors.onAccent : colors.text, fontWeight: '600' }}>
                    {m}
                  </Text>
                </PressableScale>
              );
            })}
          </View>
        </Card>
      </ScrollView>

      <View style={[styles.footer, { paddingBottom: insets.bottom + 12, backgroundColor: colors.page }]}>
        {problem ? (
          <Text variant="caption" tone="danger" style={{ textAlign: 'center' }} accessibilityLiveRegion="polite">
            {problem}
          </Text>
        ) : null}
        {access === 'denied' ? (
          <Button title="Open Settings" onPress={() => Linking.openSettings()} />
        ) : (
          <PressableScale
            accessibilityRole="button"
            accessibilityLabel="Start"
            disabled={!ready || busy}
            onPress={() => {
              Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
              begin(true);
            }}
            style={[styles.start, { backgroundColor: colors.accent }]}
          >
            <View style={StyleSheet.absoluteFill} onLayout={(e: LayoutChangeEvent) => setBarWidth(e.nativeEvent.layout.width)}>
              <Animated.View
                style={{
                  width: barWidth,
                  height: '100%',
                  backgroundColor: colors.accentText,
                  opacity: 0.35,
                  transform: [{ translateX: progress.interpolate({ inputRange: [0, 1], outputRange: [-barWidth, 0] }) }],
                }}
              />
            </View>
            <Ionicons name={busy ? 'hand-left' : 'radio-button-on'} size={24} color={colors.onAccent} />
            <Text variant="bodyStrong" style={{ color: colors.onAccent }}>
              {busy ? 'Hold still' : 'Start'}
            </Text>
          </PressableScale>
        )}
        {gpsWaitedLong && !busy && access === 'ok' ? <Button title="Start without GPS" kind="secondary" onPress={() => begin(true)} /> : null}
      </View>
    </View>
  );
}

/** A name for a drive the user did not name, such as "Drive 17 Nov, 10:50". */
function autoName() {
  const d = new Date();
  return `Drive ${d.toLocaleDateString(undefined, { day: 'numeric', month: 'short' })}, ${d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })}`;
}

const styles = StyleSheet.create({
  checkRow: { minHeight: 56, flexDirection: 'row', alignItems: 'center', gap: 12 },
  status: { width: 24, marginLeft: 4 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: { minHeight: MIN_TOUCH, justifyContent: 'center', borderRadius: radii.pill, paddingHorizontal: 16 },
  footer: { paddingHorizontal: 16, paddingTop: 8, gap: 10 },
  start: { minHeight: 64, borderRadius: radii.lg + 4, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 10, overflow: 'hidden' },
});
