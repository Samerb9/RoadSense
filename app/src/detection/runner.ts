import type { EventSubscription } from 'expo-modules-core';

import { ClipRecorder, type Clip } from '@/auto/clips';
import type { GpsFix, LabelClass, Row } from '@/lib/types';
import { RateMeter, SensorClock } from '@/recording/align';
import { watchGps } from '@/sensors/location';
import { subscribeMotion, toSample } from '@/sensors/motion';
import { newDriveId } from '@/storage/drives';
import * as Application from 'expo-application';
import { appendTrip, batteryNow, drainPerHourOrNull, MIN_LOGGED_MS } from '@/perf/triplog';
import { computeFeatures } from './features';
import { passesSpeedGate } from './gate';
import { verticalOne } from './vertical';
import { WaveBuffer } from './wave';
import { addDetection } from './queue';
import { summarize } from './stats';
import type { Detection, Detector, WindowSample } from './types';
import { SlidingWindow } from './windowing';
import { STRIDE, WINDOW_SIZE } from './types';
import { Resampler } from './roadsense/resample';
import { FixTrack } from './position';
import { RunMerger, runGapMs } from './runs';

/** A GPS fix older than this is not used for a detection's position. */
const MAX_FIX_AGE_MS = 30_000;
/** Speed older than this counts as unknown. */
const MAX_SPEED_AGE_MS = 5000;
const LATENCY_KEEP = 600;

export type DetectionStats = {
  running: boolean;
  elapsedMs: number;
  hz: number;
  gpsAccM: number | null;
  windows: number;
  detections: number;
  skippedNoGps: number;
  lastDetection: { class: LabelClass; confidence: number; t_ms: number } | null;
  latencyMeanMs: number;
  latencyP95Ms: number;
  latencyMaxMs: number;
};

type Listener = (s: DetectionStats) => void;

/** What a clip remembers about the detection that caused it. */
export type ClipMark = { class: LabelClass; confidence: number; lat: number; lon: number };

export type StartOptions = {
  /** Where the detections came from. Auto mode runs the same detector with a speed gate. */
  source?: 'manual' | 'auto';
  /** GPS is fed in from outside with `feedFix` (the background location task) instead of a foreground watcher. */
  gpsFeed?: boolean;
  /** Ignore windows when the car is slower than this (m/s). */
  speedGateMps?: number;
  /** Receives short raw clips around each detection (about 5 s before and after). */
  onClip?: (clip: Clip<Row, ClipMark>) => void;
};

/** Mean of the known speeds in a window, or null when none is known. */
function meanSpeed(w: WindowSample[]): number | null {
  let sum = 0;
  let n = 0;
  for (const s of w) {
    if (s.speed_mps != null && !Number.isNaN(s.speed_mps)) {
      sum += s.speed_mps;
      n++;
    }
  }
  return n ? sum / n : null;
}

const now = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());

/**
 * Live detection: sensor samples go through a sliding window, the features go to the detector, and
 * each positive becomes a queued Detection. Only detection fields are kept, never raw samples.
 */
class DetectionRunner {
  private detector: Detector | null = null;
  private window = new SlidingWindow(WINDOW_SIZE, STRIDE);
  private resampler = new Resampler();
  private clock = new SensorClock();
  private rate = new RateMeter(5000);
  private motionSub: EventSubscription | null = null;
  private gpsSub: { remove(): void } | null = null;
  private fix: GpsFix | null = null;
  private driveId = '';
  private startedAt = 0;
  private runs = new RunMerger();
  private track = new FixTrack();
  private lastDetectionAt = 0;
  private latencies: number[] = [];
  private windows = 0;
  private detections = 0;
  private skippedNoGps = 0;
  private last: DetectionStats['lastDetection'] = null;
  private uiTimer: ReturnType<typeof setInterval> | null = null;
  private listeners = new Set<Listener>();
  private onDetect: ((d: Detection) => void) | null = null;
  private opts: StartOptions = {};
  private clips: ClipRecorder<Row, ClipMark> | null = null;
  private batteryStart: { pct: number; charging: boolean } | null = null;
  running = false;
  /** The last few seconds of shaking, for the live line. */
  readonly wave = new WaveBuffer();

  setDetector(d: Detector) {
    this.detector = d;
    // A detector with its own window length needs a fresh window.
    this.window = new SlidingWindow(d.windowSize ?? WINDOW_SIZE, STRIDE);
    this.resampler.reset();
    this.runs = new RunMerger(runGapMs(d.windowSize));
  }

  /** Position and speed from outside, used with `gpsFeed`. */
  feedFix(f: GpsFix) {
    this.setFix(f);
  }

  async start(detector: Detector, onDetect?: (d: Detection) => void, opts: StartOptions = {}) {
    if (this.running) return;
    this.setDetector(detector);
    this.onDetect = onDetect ?? null;
    this.opts = opts;
    this.clips = opts.onClip ? new ClipRecorder<Row, ClipMark>({ onClip: opts.onClip }) : null;
    this.wave.clear();
    this.clock = new SensorClock();
    this.rate = new RateMeter(5000);
    this.fix = null;
    this.track.reset();
    this.driveId = `det-${newDriveId()}`;
    this.startedAt = Date.now();
    this.lastDetectionAt = 0;
    this.runs.reset();
    this.latencies = [];
    this.windows = 0;
    this.detections = 0;
    this.skippedNoGps = 0;
    this.last = null;
    this.running = true;
    this.batteryStart = null;
    batteryNow().then((b) => (this.batteryStart = this.running ? b : this.batteryStart)).catch(() => undefined);

    this.motionSub = subscribeMotion((m) => {
      const s = toSample(m, this.clock, Date.now());
      if (!s) return;
      this.rate.tick(s.t_ms);
      this.wave.push(verticalOne(s));
      const fresh = this.fix && s.t_ms - this.fix.t_ms <= MAX_SPEED_AGE_MS;
      const gyro = s.wx != null && s.wy != null && s.wz != null ? Math.hypot(s.wx, s.wy, s.wz) : null;
      const ws: WindowSample = { ...s, speed_mps: fresh ? (this.fix?.speed_mps ?? null) : null, gyro_rads: gyro };
      if (this.clips) {
        const f = fresh ? this.fix : null;
        this.clips.push({ ...s, lat: f?.lat ?? null, lon: f?.lon ?? null, speed_mps: f?.speed_mps ?? null, gps_acc_m: f?.acc_m ?? null, label: '' });
      }
      if (this.detector?.resample) {
        const r = this.resampler.push(ws);
        if (r.restarted) this.window.reset();
        for (const o of r.out) {
          const w = this.window.push(o);
          if (w) this.process(w);
        }
        return;
      }
      const w = this.window.push(ws);
      if (w) this.process(w);
    });
    this.gpsSub = opts.gpsFeed ? null : await watchGps((f) => this.setFix(f));
    this.uiTimer = setInterval(() => this.emit(), 500);
    this.emit();
  }

  private setFix(f: GpsFix) {
    this.fix = f;
    this.track.push(f);
  }

  /** Time of the strongest vertical jolt in the window, which is where the alert belongs. */
  private peakTime(w: WindowSample[]): number {
    let best = w[w.length - 1].t_ms;
    let top = -1;
    for (const s of w) {
      const a = Math.abs(s.vert ?? verticalOne(s));
      if (a > top) {
        top = a;
        best = s.t_ms;
      }
    }
    return best;
  }

  private process(w: WindowSample[]) {
    const detector = this.detector;
    if (!detector) return;
    const t0 = now();
    const features = detector.features ? detector.features(w) : computeFeatures(w);
    const out = detector.predict(w, features);
    const ms = now() - t0;
    this.latencies.push(ms);
    if (this.latencies.length > LATENCY_KEEP) this.latencies.shift();
    this.windows++;

    if (out.class === 'normal' || out.class === 'other') return;
    const speed = meanSpeed(w);
    if (!passesSpeedGate(speed ?? 0, this.opts.speedGateMps)) return;
    if (detector.minSpeedMps != null && speed != null && speed < detector.minSpeedMps) return;
    const t = w[w.length - 1].t_ms;
    // One alert per run of flagged windows (see runs.ts), however long the run is.
    if (!this.runs.push(t)) return;
    const fix = this.fix;
    if (!fix || t - fix.t_ms > MAX_FIX_AGE_MS) {
      this.skippedNoGps++;
      return;
    }
    // Place the alert where the jolt was, not where the car was when the window ended (up to 2.5 s later).
    const pos = this.track.at(this.peakTime(w)) ?? { lat: fix.lat, lon: fix.lon };
    this.lastDetectionAt = t;
    this.detections++;
    const d: Detection = {
      id: `${this.driveId}-${Math.round(t)}`,
      drive_id: this.driveId,
      t_ms: Math.round(t),
      lat: pos.lat,
      lon: pos.lon,
      class: out.class,
      confidence: Math.round(out.confidence * 1000) / 1000,
      uploaded: false,
      source: this.opts.source ?? 'manual',
      detector: detector.id,
    };
    this.last = { class: d.class, confidence: d.confidence, t_ms: d.t_ms };
    // The Mock detector makes up detections to try the app. They are counted and buzz the phone, but are
    // never saved, shown on the map or sent to a server.
    if (detector.id !== 'mock') {
      addDetection(d).catch((e) => console.warn('queue failed', e));
      this.clips?.mark(d.t_ms, { class: d.class, confidence: d.confidence, lat: d.lat, lon: d.lon });
    }
    this.onDetect?.(d);
  }

  stop() {
    if (!this.running) return;
    this.motionSub?.remove();
    this.gpsSub?.remove();
    if (this.uiTimer) clearInterval(this.uiTimer);
    this.motionSub = this.gpsSub = null;
    this.clips?.flush();
    this.clips = null;
    this.running = false;
    this.logTrip();
    this.emit();
  }

  /** Writes one line to the trip log when a run ends, so a test drive documents itself. */
  private logTrip() {
    const ms = Date.now() - this.startedAt;
    if (ms < MIN_LOGGED_MS || !this.detector || this.detector.id === 'mock') return;
    const s = this.stats();
    const l = summarize(this.latencies);
    const start = this.batteryStart;
    const entry = {
      started_at: new Date(this.startedAt).toISOString(),
      ended_at: new Date().toISOString(),
      source: this.opts.source ?? 'manual',
      detector: this.detector.id,
      minutes: Math.round(ms / 600) / 100,
      hz: Math.round(this.rate.hz() * 10) / 10,
      windows: s.windows,
      detections: s.detections,
      skipped_no_gps: s.skippedNoGps,
      latency_mean_ms: Math.round(l.mean * 1000) / 1000,
      latency_p95_ms: Math.round(l.p95 * 1000) / 1000,
      latency_max_ms: Math.round(l.max * 1000) / 1000,
      app_version: `${Application.nativeApplicationVersion ?? 'dev'} (${Application.nativeBuildVersion ?? '0'})`,
    } as const;
    batteryNow()
      .then((end) => {
        const charging = !!(start?.charging || end?.charging);
        return appendTrip({
          ...entry,
          battery_start_pct: start?.pct ?? null,
          battery_end_pct: end?.pct ?? null,
          battery_per_hour: drainPerHourOrNull(start?.pct ?? null, end?.pct ?? null, ms, charging),
          charging,
        });
      })
      .catch((e) => console.warn('trip log failed', e));
  }

  /** Latency of the last windows, for the Performance screen. */
  latencyStats() {
    return summarize(this.latencies);
  }

  stats(): DetectionStats {
    const l = summarize(this.latencies);
    return {
      running: this.running,
      elapsedMs: this.running ? Date.now() - this.startedAt : 0,
      hz: this.rate.hz(),
      gpsAccM: this.fix?.acc_m ?? null,
      windows: this.windows,
      detections: this.detections,
      skippedNoGps: this.skippedNoGps,
      lastDetection: this.last,
      latencyMeanMs: l.mean,
      latencyP95Ms: l.p95,
      latencyMaxMs: l.max,
    };
  }

  subscribe(l: Listener) {
    this.listeners.add(l);
    return () => void this.listeners.delete(l);
  }

  private emit() {
    const s = this.stats();
    this.listeners.forEach((l) => l(s));
  }
}

/** One runner for the whole app, so detection keeps going while you move between screens. */
export const detection = new DetectionRunner();
