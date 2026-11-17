import { useKeepAwake } from 'expo-keep-awake';
import { useEffect, useRef, useState } from 'react';
import { ScrollView, View } from 'react-native';

import { Card } from '@/components/Card';
import { SectionLabel } from '@/components/SectionLabel';
import { SettingsRow } from '@/components/SettingsRow';
import { Stat } from '@/components/Stat';
import { Text } from '@/components/Text';
import type { GpsFix, Sample } from '@/lib/types';
import { RateMeter, SensorClock } from '@/recording/align';
import { ensureLocationPermission, watchGps } from '@/sensors/location';
import { ensureMotionPermission, REQUESTED_HZ, subscribeMotion, toSample } from '@/sensors/motion';

/**
 * Confirms the phone really delivers about 50 Hz before trusting a drive.
 * Samples go into refs and the screen refreshes at 2 Hz so rendering never starves the sensor callback.
 */
export default function SensorCheck() {
  useKeepAwake();
  const [snap, setSnap] = useState<{ hz: number; s: Sample | null; f: GpsFix | null; maxDt: number; n: number }>({
    hz: 0,
    s: null,
    f: null,
    maxDt: 0,
    n: 0,
  });
  const [error, setError] = useState<string | null>(null);
  const rate = useRef(new RateMeter(10000));
  const last = useRef<Sample | null>(null);
  const fix = useRef<GpsFix | null>(null);
  const jitter = useRef({ prev: 0, maxDt: 0, n: 0 });

  useEffect(() => {
    let motion: { remove(): void } | null = null;
    let gps: { remove(): void } | null = null;
    const clock = new SensorClock();
    (async () => {
      if (!(await ensureMotionPermission())) return setError('Motion access is off, or this phone has no motion sensor.');
      motion = subscribeMotion((m) => {
        const s = toSample(m, clock, Date.now());
        if (!s) return;
        const j = jitter.current;
        if (j.prev) j.maxDt = Math.max(j.maxDt, s.t_ms - j.prev);
        j.prev = s.t_ms;
        j.n++;
        rate.current.tick(s.t_ms);
        last.current = s;
      });
      if (await ensureLocationPermission()) gps = await watchGps((f) => (fix.current = f));
      else setError('Location access is off.');
    })();
    const ui = setInterval(
      () => setSnap({ hz: rate.current.hz(), s: last.current, f: fix.current, maxDt: jitter.current.maxDt, n: jitter.current.n }),
      500,
    );
    const resetMax = setInterval(() => (jitter.current.maxDt = 0), 10000);
    return () => {
      motion?.remove();
      gps?.remove();
      clearInterval(ui);
      clearInterval(resetMax);
    };
  }, []);

  const { hz, s, f, maxDt, n } = snap;
  const v = (x?: number) => (x == null ? '–' : x.toFixed(2));
  const g = s ? Math.hypot(s.gx, s.gy, s.gz) : null;

  return (
    <ScrollView contentInsetAdjustmentBehavior="automatic" contentContainerStyle={{ padding: 16, gap: 16 }}>
      {error ? <Text tone="danger">{error}</Text> : null}

      <Card>
        <View style={{ flexDirection: 'row', justifyContent: 'space-around' }}>
          <Stat label={`Hz of ${REQUESTED_HZ}`} value={hz.toFixed(1)} tone={hz >= 45 ? 'accent' : 'danger'} />
          <Stat label="max gap ms" value={maxDt.toFixed(0)} tone={maxDt > 100 ? 'danger' : 'accent'} />
          <Stat label="samples" value={String(n)} />
        </View>
      </Card>

      <View style={{ gap: 8 }}>
        <SectionLabel>Acceleration, m/s²</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="With gravity" value={`${v(s?.ax)}  ${v(s?.ay)}  ${v(s?.az)}`} />
          <SettingsRow divider title="Gravity" value={`${v(s?.gx)}  ${v(s?.gy)}  ${v(s?.gz)}`} />
          <SettingsRow divider title="Gravity size" value={g == null ? '–' : g.toFixed(2)} />
        </Card>
      </View>

      <View style={{ gap: 8 }}>
        <SectionLabel>GPS</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <SettingsRow title="Position" value={f ? `${f.lat.toFixed(5)}, ${f.lon.toFixed(5)}` : 'Waiting for a fix…'} />
          <SettingsRow divider title="Accuracy" value={f?.acc_m != null ? `±${f.acc_m.toFixed(0)} m` : '–'} />
          <SettingsRow divider title="Speed" value={f?.speed_mps != null ? `${(f.speed_mps * 3.6).toFixed(0)} km/h` : '–'} />
        </Card>
      </View>

      <Text variant="caption" tone="muted">
        Good to drive: at least 45 Hz, max gap under 100 ms, gravity size near 9.8, and GPS within 15 m outdoors.
      </Text>
    </ScrollView>
  );
}
