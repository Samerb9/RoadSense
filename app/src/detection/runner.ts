import type { EventSubscription } from 'expo-modules-core';

import { ClipRecorder, type Clip } from '@/auto/clips';
import type { GpsFix, LabelClass, Row } from '@/lib/types';
import { RateMeter, SensorClock } from '@/recording/align';
import { watchGps } from '@/sensors/location';
import { subscribeMotion, toSample } from '@/sensors/motion';
import { newDriveId } from '@/storage/drives';
import { computeFeatures, FEATURE_INDEX } from './features';
import { passesSpeedGate } from './gate';
import { verticalOne } from './vertical';
import { WaveBuffer } from './wave';
import { addDetection } from './queue';
import { summarize } from './stats';
import type { Detection, Detector, WindowSample } from './types';
import { SlidingWindow } from './windowing';

/** Two windows overlap by half, so one pothole shows up twice. Skip repeats inside this time. */
const COOLDOWN_MS = 1500;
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

const now = () => (typeof performance !== 'undefined' ? performance.now() : Date.now());

/**
 * Live detection: sensor samples go through a sliding window, the features go to the detector, and
 * each positive becomes a queued Detection. Only detection fields are kept, never raw samples.
 */
class DetectionRunner {
  private detector: Detector | null = null;
  private window = new SlidingWindow();
  private clock = new SensorClock();
  private rate = new RateMeter(5000);
  private motionSub: EventSubscription | null = null;
  private gpsSub: { remove(): void } | null = null;
  private fix: GpsFix | null = null;
  private driveId = '';
  private startedAt = 0;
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
  running = false;
  /** The last few seconds of shaking, for the live line. */
  readonly wave = new WaveBuffer();

  setDetector(d: Detector) {
    this.detector = d;
  }

  /** Position and speed from outside, used with `gpsFeed`. */
  feedFix(f: GpsFix) {
    this.fix = f;
  }

  async start(detector: Detector, onDetect?: (d: Detection) => void, opts: StartOptions = {}) {
    if (this.running) return;
    this.detector = detector;
    this.onDetect = onDetect ?? null;
    this.opts = opts;
    this.clips = opts.onClip ? new ClipRecorder<Row, ClipMark>({ onClip: opts.onClip }) : null;
    this.window.reset();
    this.wave.clear();
    this.clock = new SensorClock();
    this.rate = new RateMeter(5000);
    this.fix = null;
    this.driveId = `det-${newDriveId()}`;
    this.startedAt = Date.now();
    this.lastDetectionAt = 0;
    this.latencies = [];
    this.windows = 0;
    this.detections = 0;
    this.skippedNoGps = 0;
    this.last = null;
    this.running = true;

    this.motionSub = subscribeMotion((m) => {
      const s = toSample(m, this.clock, Date.now());
      if (!s) return;
      this.rate.tick(s.t_ms);
      this.wave.push(verticalOne(s));
      const fresh = this.fix && s.t_ms - this.fix.t_ms <= MAX_SPEED_AGE_MS;
      const ws: WindowSample = { ...s, speed_mps: fresh ? (this.fix?.speed_mps ?? null) : null };
      if (this.clips) {
        const f = fresh ? this.fix : null;
        this.clips.push({ ...s, lat: f?.lat ?? null, lon: f?.lon ?? null, speed_mps: f?.speed_mps ?? null, gps_acc_m: f?.acc_m ?? null, label: '' });
      }
      const w = this.window.push(ws);
      if (w) this.process(w);
    });
    this.gpsSub = opts.gpsFeed ? null : await watchGps((f) => (this.fix = f));
    this.uiTimer = setInterval(() => this.emit(), 500);
    this.emit();
  }

  private process(w: WindowSample[]) {
    const detector = this.detector;
    if (!detector) return;
    const t0 = now();
    const features = computeFeatures(w);
    const out = detector.predict(w, features);
    const ms = now() - t0;
    this.latencies.push(ms);
    if (this.latencies.length > LATENCY_KEEP) this.latencies.shift();
    this.windows++;

    if (out.class === 'normal' || out.class === 'other') return;
    if (!passesSpeedGate(features[FEATURE_INDEX.mean_speed], this.opts.speedGateMps)) return;
    const t = w[w.length - 1].t_ms;
    if (t - this.lastDetectionAt < COOLDOWN_MS) return;
    const fix = this.fix;
    if (!fix || t - fix.t_ms > MAX_FIX_AGE_MS) {
      this.skippedNoGps++;
      return;
    }
    this.lastDetectionAt = t;
    this.detections++;
    const d: Detection = {
      id: `${this.driveId}-${Math.round(t)}`,
      drive_id: this.driveId,
      t_ms: Math.round(t),
      lat: fix.lat,
      lon: fix.lon,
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
    this.emit();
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
