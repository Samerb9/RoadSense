import * as Application from 'expo-application';
import * as Device from 'expo-device';
import type { EventSubscription } from 'expo-modules-core';
import { Platform } from 'react-native';

import { emptyCounts, type DriveMeta, type GpsFix, type LabelClass, type LabelEvent, type Sample } from '@/lib/types';
import { REQUESTED_HZ, subscribeMotion, toSample } from '@/sensors/motion';
import { watchGps } from '@/sensors/location';
import { verticalOne } from '@/detection/vertical';
import { WaveBuffer } from '@/detection/wave';
import { rowsToCsv } from '@/storage/csv';
import { appendData, createDrive, newDriveId, writeLabels, writeMeta } from '@/storage/drives';
import { buildRoute, writeRoute, type RoutePoint } from '@/storage/route';
import type { SetupPrefs } from '@/storage/prefs';
import { applyLabels, forwardFillGps, haversineKm, RateMeter, SensorClock } from './align';

/** How often buffered samples are written to disk. */
const FLUSH_EVERY_MS = 2000;
/** Samples newer than this stay in memory so a late tap can still be written onto its row. */
const HOLDBACK_MS = 1500;
/** A gap between samples larger than this counts as a dropout (screen locked, app backgrounded). */
const GAP_MS = 250;

export type Calibration = { gravity: [number, number, number]; std: number };

export type SessionStats = {
  driveId: string;
  elapsedMs: number;
  hz: number;
  samples: number;
  gaps: number;
  gpsAccM: number | null;
  speedKmh: number | null;
  distanceKm: number;
  counts: Record<LabelClass, number>;
  lastLabel: LabelEvent | null;
  writeMsAvg: number;
};

type Listener = (s: SessionStats) => void;

class RecordingSession {
  private meta: DriveMeta | null = null;
  private clock = new SensorClock();
  private rate = new RateMeter(5000);
  private pending: Sample[] = [];
  private fixes: GpsFix[] = [];
  private labels: LabelEvent[] = [];
  private motionSub: EventSubscription | null = null;
  private gpsSub: { remove(): void } | null = null;
  private flushTimer: ReturnType<typeof setInterval> | null = null;
  private uiTimer: ReturnType<typeof setInterval> | null = null;
  private listeners = new Set<Listener>();
  private lastT: number | null = null;
  private lastGoodFix: GpsFix | null = null;
  private flushing = Promise.resolve();
  /** The last few seconds of shaking, for the live line. */
  readonly wave = new WaveBuffer();
  private route: RoutePoint[] = [];
  private writeMsTotal = 0;
  private writes = 0;

  get active() {
    return this.meta != null;
  }
  get driveId() {
    return this.meta?.drive_id ?? null;
  }

  async start(prefs: SetupPrefs, calib: Calibration | null): Promise<string> {
    if (this.meta) throw new Error('Already recording');
    const now = new Date();
    this.meta = {
      drive_id: newDriveId(now),
      route_name: prefs.route_name.trim() || 'unnamed',
      car: prefs.car.trim() || 'unknown',
      mount: prefs.mount,
      phone_model: Device.modelName ?? 'unknown',
      os_version: `${Platform.OS} ${Device.osVersion ?? ''}`.trim(),
      app_version: Application.nativeApplicationVersion ?? 'dev',
      started_at: now.toISOString(),
      ended_at: null,
      recovered: false,
      requested_hz: REQUESTED_HZ,
      measured_hz: null,
      calib_gravity: calib?.gravity ?? null,
      calib_std: calib?.std ?? null,
      n_samples: 0,
      n_gaps: 0,
      n_labels_by_class: emptyCounts(),
      distance_km: 0,
    };
    this.clock = new SensorClock();
    this.rate = new RateMeter(5000);
    this.pending = [];
    this.fixes = [];
    this.labels = [];
    this.lastT = null;
    this.lastGoodFix = null;
    this.writeMsTotal = 0;
    this.writes = 0;
    this.wave.clear();
    this.route = [];
    await createDrive(this.meta);

    this.motionSub = subscribeMotion((m) => {
      const s = toSample(m, this.clock, Date.now());
      if (!s || !this.meta) return;
      if (this.lastT != null && s.t_ms - this.lastT > GAP_MS) this.meta.n_gaps++;
      this.lastT = s.t_ms;
      this.rate.tick(s.t_ms);
      this.wave.push(verticalOne(s));
      this.pending.push(s);
      this.meta.n_samples++;
    });
    this.gpsSub = await watchGps((f) => this.onFix(f));
    this.flushTimer = setInterval(() => this.queueFlush(false), FLUSH_EVERY_MS);
    this.uiTimer = setInterval(() => this.emit(), 500);
    return this.meta.drive_id;
  }

  private onFix(f: GpsFix) {
    this.fixes.push(f);
    if (this.fixes.length > 120) this.fixes.splice(0, this.fixes.length - 120);
    if (!this.meta || f.acc_m == null || f.acc_m > 30) return;
    if (this.lastGoodFix) {
      const d = haversineKm(this.lastGoodFix.lat, this.lastGoodFix.lon, f.lat, f.lon);
      if (d > 0.002) {
        this.meta.distance_km += d;
        this.lastGoodFix = f;
      }
    } else this.lastGoodFix = f;
  }

  /** The passenger tapped a label button. Time = now, aligned to the nearest sample when written. */
  async label(label: LabelClass) {
    if (!this.meta) return;
    const now = Date.now();
    const fix = this.fixes.at(-1);
    // Stationary phones get fewer GPS updates, so accept a fix up to 30 s old for the tap's position.
    const fresh = fix && now - fix.t_ms <= 30000;
    const ev: LabelEvent = { t_ms: now, label, lat: fresh ? fix.lat : null, lon: fresh ? fix.lon : null };
    this.labels.push(ev);
    this.meta.n_labels_by_class[label]++;
    this.emit();
    await writeLabels(this.meta.drive_id, this.labels);
  }

  async undo(): Promise<LabelEvent | null> {
    if (!this.meta) return null;
    const ev = this.labels.pop() ?? null;
    if (ev) {
      this.meta.n_labels_by_class[ev.label]--;
      this.emit();
      await writeLabels(this.meta.drive_id, this.labels);
    }
    return ev;
  }

  private queueFlush(all: boolean) {
    this.flushing = this.flushing.then(() => this.flush(all)).catch((e) => console.warn('flush failed', e));
    return this.flushing;
  }

  private async flush(all: boolean) {
    if (!this.meta || !this.pending.length) return;
    const cutoff = all ? Infinity : (this.lastT ?? 0) - HOLDBACK_MS;
    let n = 0;
    while (n < this.pending.length && this.pending[n].t_ms <= cutoff) n++;
    if (!n) return;
    const batch = this.pending.splice(0, n);
    const lo = batch[0].t_ms - 100;
    const hi = batch[batch.length - 1].t_ms + 100;
    const rows = applyLabels(
      forwardFillGps(batch, this.fixes),
      this.labels.filter((l) => l.t_ms >= lo && l.t_ms <= hi),
    );
    // Keep a light path of the drive for the route map, saved when the drive ends.
    this.route = buildRoute([...this.route.map(([lat, lon]) => ({ lat, lon })), ...rows], 6, 2000);
    const t0 = Date.now();
    await appendData(this.meta.drive_id, rowsToCsv(rows));
    this.writeMsTotal += Date.now() - t0;
    this.writes++;
  }

  async stop(): Promise<DriveMeta | null> {
    if (!this.meta) return null;
    this.motionSub?.remove();
    this.gpsSub?.remove();
    if (this.flushTimer) clearInterval(this.flushTimer);
    if (this.uiTimer) clearInterval(this.uiTimer);
    this.motionSub = this.gpsSub = null;
    await this.queueFlush(true);
    const meta = this.meta;
    meta.ended_at = new Date().toISOString();
    meta.measured_hz = this.measuredHz(meta);
    await writeLabels(meta.drive_id, this.labels);
    await writeRoute(meta.drive_id, buildRoute(this.route.map(([lat, lon]) => ({ lat, lon })), 6, 500)).catch(() => undefined);
    await writeMeta(meta);
    this.meta = null;
    this.emit();
    return meta;
  }

  private measuredHz(meta: DriveMeta): number | null {
    const dur = Date.parse(meta.ended_at!) - Date.parse(meta.started_at);
    return dur > 0 ? Math.round(((meta.n_samples * 1000) / dur) * 10) / 10 : null;
  }

  stats(): SessionStats | null {
    if (!this.meta) return null;
    const fix = this.fixes.at(-1);
    return {
      driveId: this.meta.drive_id,
      elapsedMs: Date.now() - Date.parse(this.meta.started_at),
      hz: this.rate.hz(),
      samples: this.meta.n_samples,
      gaps: this.meta.n_gaps,
      gpsAccM: fix?.acc_m ?? null,
      speedKmh: fix?.speed_mps != null ? fix.speed_mps * 3.6 : null,
      distanceKm: this.meta.distance_km,
      counts: { ...this.meta.n_labels_by_class },
      lastLabel: this.labels.at(-1) ?? null,
      writeMsAvg: this.writes ? this.writeMsTotal / this.writes : 0,
    };
  }

  subscribe(l: Listener) {
    this.listeners.add(l);
    return () => void this.listeners.delete(l);
  }

  private emit() {
    const s = this.stats();
    if (s) this.listeners.forEach((l) => l(s));
  }
}

/** One recorder for the whole app, so screens can come and go without losing the drive. */
export const session = new RecordingSession();
