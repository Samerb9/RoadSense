import * as Battery from 'expo-battery';
import * as Device from 'expo-device';
import * as Haptics from '@/haptics';
import { useKeepAwake } from 'expo-keep-awake';
import { useEffect, useRef, useState } from 'react';
import { ScrollView, Share, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { SectionLabel } from '@/components/SectionLabel';
import { SettingsRow } from '@/components/SettingsRow';
import { fmtDuration } from '@/components/Stat';
import { Text } from '@/components/Text';
import { detection } from '@/detection/runner';
import { buildDetector, loadDetectorSettings, measuredSettings } from '@/detection/settings';
import { benchmarkLatency, drainPerHour } from '@/perf/benchmark';
import { loadResults, resultsText, saveResults, type PerfResults } from '@/perf/results';
import { clearTrips, loadTrips, tripsToCsv, type TripLogEntry } from '@/perf/triplog';
import { ensureLocationPermission } from '@/sensors/location';
import { ensureMotionPermission } from '@/sensors/motion';

const RUN_MINUTES = 10;

export default function PerformanceScreen() {
  useKeepAwake();
  const insets = useSafeAreaInsets();
  const [results, setResults] = useState<PerfResults>({ latency: null, battery: null });
  const [busy, setBusy] = useState(false);
  const [run, setRun] = useState<{ startedAt: number; startPct: number; elapsed: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [trips, setTrips] = useState<TripLogEntry[]>([]);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const resultsRef = useRef(results);

  useEffect(() => {
    loadTrips().then(setTrips);
    loadResults().then((r) => {
      setResults(r);
      resultsRef.current = r;
    });
    return () => {
      if (timer.current) clearInterval(timer.current);
    };
  }, []);

  const store = (r: PerfResults) => {
    setResults(r);
    resultsRef.current = r;
    saveResults(r);
  };

  const runLatency = async () => {
    setBusy(true);
    setError(null);
    try {
      const settings = await loadDetectorSettings();
      const r = await benchmarkLatency(buildDetector(measuredSettings(settings)), 2000);
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      store({ ...resultsRef.current, latency: r });
    } finally {
      setBusy(false);
    }
  };

  const finishBattery = async (startPct: number) => {
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
    detection.stop();
    const end = Math.round((await Battery.getBatteryLevelAsync()) * 100);
    const settings = await loadDetectorSettings();
    store({
      ...resultsRef.current,
      battery: {
        detector: buildDetector(measuredSettings(settings)).name,
        minutes: RUN_MINUTES,
        startPct,
        endPct: end,
        perHour: drainPerHour(startPct, end, RUN_MINUTES),
        at: Date.now(),
      },
    });
    setRun(null);
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
  };

  const startBattery = async () => {
    setError(null);
    if (!(await ensureMotionPermission()) || !(await ensureLocationPermission())) {
      setError('Motion and location access are needed to run detection.');
      return;
    }
    const startPct = Math.round((await Battery.getBatteryLevelAsync()) * 100);
    const state = await Battery.getBatteryStateAsync();
    if (state === Battery.BatteryState.CHARGING || state === Battery.BatteryState.FULL) {
      setError('Unplug the phone first. Charging hides the drain.');
      return;
    }
    const settings = await loadDetectorSettings();
    await detection.start(buildDetector(measuredSettings(settings)));
    const startedAt = Date.now();
    setRun({ startedAt, startPct, elapsed: 0 });
    timer.current = setInterval(() => {
      const elapsed = Date.now() - startedAt;
      if (elapsed >= RUN_MINUTES * 60_000) finishBattery(startPct);
      else setRun({ startedAt, startPct, elapsed });
    }, 1000);
  };

  const cancelBattery = () => {
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
    detection.stop();
    setRun(null);
  };

  const shareTrips = () => Share.share({ message: tripsToCsv(trips) });
  const wipeTrips = () => clearTrips().then(() => setTrips([]));
  const share = () => Share.share({ message: resultsText(results, Device.modelName ?? 'this phone') });
  const l = results.latency;
  const b = results.battery;

  return (
    <ScrollView
      contentInsetAdjustmentBehavior="automatic"
      contentContainerStyle={{ padding: 16, paddingBottom: insets.bottom + 24, gap: 16 }}
    >
      <View style={{ gap: 8 }}>
        <SectionLabel>Latency</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Detector" value={l?.detector ?? '–'} />
          <SettingsRow divider title="Mean per window" value={l ? `${l.meanMs.toFixed(3)} ms` : '–'} />
          <SettingsRow divider title="95th percentile" value={l ? `${l.p95Ms.toFixed(3)} ms` : '–'} />
          <SettingsRow divider title="Slowest" value={l ? `${l.maxMs.toFixed(3)} ms` : '–'} />
        </Card>
        <Text variant="caption" tone="muted">
          Features plus prediction over 2000 synthetic windows with the selected detector (Mock measures the threshold detector). A real window arrives every 500 ms.
        </Text>
        <Button title={busy ? 'Measuring…' : 'Measure latency'} kind="secondary" onPress={runLatency} disabled={busy || !!run} />
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>Battery</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Last run" value={b ? `${b.minutes} min, ${b.detector}` : '–'} />
          <SettingsRow divider title="Battery" value={b ? `${b.startPct}% to ${b.endPct}%` : '–'} />
          <SettingsRow divider title="Drain" value={b ? `${b.perHour.toFixed(1)}% per hour` : '–'} />
        </Card>
        <Text variant="caption" tone="muted">
          Runs live detection for {RUN_MINUTES} minutes with the screen on and the phone unplugged. The iPhone reports the battery in 5% steps, so a short run says little.
        </Text>
        {run ? (
          <>
            <Text tabular accessibilityLiveRegion="polite">
              Running, {fmtDuration(run.elapsed)} of {RUN_MINUTES}:00. Keep this screen open.
            </Text>
            <Button title="Cancel run" kind="secondary" onPress={cancelBattery} />
          </>
        ) : (
          <Button title="Start battery run" haptic onPress={startBattery} disabled={busy} />
        )}
      </View>

      {error ? (
        <Text variant="caption" tone="danger">
          {error}
        </Text>
      ) : null}

      <View style={{ gap: 8 }}>
        <SectionLabel>Trip log</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Logged runs" value={String(trips.length)} />
          {trips.slice(-3).reverse().map((t) => (
            <SettingsRow
              key={t.started_at}
              divider
              title={`${t.source === 'auto' ? 'Auto' : 'Detect'}, ${t.minutes.toFixed(0)} min`}
              value={`${t.detections} found${t.battery_per_hour != null ? `, ${t.battery_per_hour}%/h` : ''}`}
            />
          ))}
        </Card>
        <Text variant="caption" tone="muted">
          Every Auto trip and Detect run over a minute adds a line here by itself: detector, time, windows, detections, latency, Hz and battery. Battery per hour appears for runs over 10 minutes while not charging.
        </Text>
        <Button title="Share trip log (CSV)" kind="secondary" onPress={shareTrips} disabled={!trips.length} />
        {trips.length ? <Button title="Clear trip log" kind="secondary" onPress={wipeTrips} /> : null}
      </View>

      <Button title="Share results" kind="secondary" onPress={share} disabled={!l && !b} />
    </ScrollView>
  );
}
