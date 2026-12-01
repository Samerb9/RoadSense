import * as Application from 'expo-application';
import * as Device from 'expo-device';
import { Platform } from 'react-native';

import type { Clip } from '@/auto/clips';
import type { ClipMark } from '@/detection/runner';
import { emptyCounts, type DriveMeta, type LabelEvent, type Row } from '@/lib/types';
import { applyLabels } from '@/recording/align';
import { rowsToCsv } from '@/storage/csv';
import { appendData, createDrive, newDriveId, writeLabels, writeMeta } from '@/storage/drives';
import { buildRoute, writeRoute, type RoutePoint } from '@/storage/route';
import { DistanceMeter } from './distance';

/**
 * One Auto drive for a whole trip. Each clip around a detection is appended to its data.csv, and the
 * model's label for it to labels.csv, in the same format as a manual drive. Clips leave gaps in t_ms:
 * windows must not span a jump of more than 100 ms (docs/FEATURE_SPEC.md).
 */
export class AutoTrip {
  private meta: DriveMeta | null = null;
  private labels: LabelEvent[] = [];
  private route: RoutePoint[] = [];
  private queue: Promise<void> = Promise.resolve();
  private meter = new DistanceMeter();

  constructor(private detectorName: string) {}

  get driveId() {
    return this.meta?.drive_id ?? null;
  }

  /** Feed the trip's location fixes, so the drive can say how far it went. */
  addFix(lat: number, lon: number, accM: number | null) {
    this.meter.add(lat, lon, accM);
  }

  get clipCount() {
    return this.labels.length;
  }

  /** Queue a clip. Writes happen one after another, so clips never interleave. */
  addClip(clip: Clip<Row, ClipMark>): Promise<void> {
    this.queue = this.queue.then(() => this.write(clip)).catch((e) => console.warn('auto clip failed', e));
    return this.queue;
  }

  private async write(clip: Clip<Row, ClipMark>) {
    if (!clip.rows.length) return;
    const now = new Date();
    if (!this.meta) {
      this.meta = {
        drive_id: `auto-${newDriveId(now)}`,
        route_name: `Auto, ${now.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })}`,
        car: 'auto',
        mount: '',
        phone_model: Device.modelName ?? 'unknown',
        os_version: `${Platform.OS} ${Device.osVersion ?? ''}`.trim(),
        app_version: Application.nativeApplicationVersion ?? 'dev',
        started_at: now.toISOString(),
        ended_at: null,
        recovered: false,
        requested_hz: 50,
        measured_hz: null,
        calib_gravity: null,
        calib_std: null,
        n_samples: 0,
        n_gaps: 0,
        n_labels_by_class: emptyCounts(),
        distance_km: this.meter.km,
        auto: true,
        detector: this.detectorName,
      };
      await createDrive(this.meta);
    }
    const marks: LabelEvent[] = clip.marks.map((m) => ({ t_ms: m.t_ms, label: m.payload.class, lat: m.payload.lat, lon: m.payload.lon }));
    const rows = applyLabels(
      clip.rows.map((r) => ({ ...r })),
      marks,
      100,
    );
    await appendData(this.meta.drive_id, rowsToCsv(rows));
    this.labels.push(...marks);
    await writeLabels(this.meta.drive_id, this.labels);
    this.route = buildRoute([...this.route.map(([lat, lon]) => ({ lat, lon })), ...rows], 6, 2000);
    this.meta.n_samples += rows.length;
    marks.forEach((m) => (this.meta!.n_labels_by_class[m.label] += 1));
    this.meta.ended_at = new Date().toISOString();
    this.meta.distance_km = this.meter.km;
    await writeMeta(this.meta);
  }

  /** End the trip. A trip with no detections never made a drive, so there is nothing to finish. */
  async finish(): Promise<void> {
    await this.queue;
    if (!this.meta) return;
    this.meta.ended_at = new Date().toISOString();
    this.meta.distance_km = this.meter.km;
    await writeMeta(this.meta);
    await writeRoute(this.meta.drive_id, buildRoute(this.route.map(([lat, lon]) => ({ lat, lon })), 6, 500)).catch(() => undefined);
  }
}
