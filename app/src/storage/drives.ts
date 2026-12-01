import { Directory, File, Paths } from 'expo-file-system';

import { emptyCounts, type DriveMeta, type LabelEvent, type MapPoint } from '@/lib/types';
import { mergeRepeats } from '@/detection/merge';
import { DATA_HEADER, labelsToCsv, parseDataCsv, parseLabelsCsv } from './csv';

const root = () => {
  const d = new Directory(Paths.document, 'drives');
  if (!d.exists) d.create({ intermediates: true });
  return d;
};

export const driveDir = (id: string) => new Directory(root(), id);
export const dataFile = (id: string) => new File(driveDir(id), 'data.csv');
export const labelsFile = (id: string) => new File(driveDir(id), 'labels.csv');
export const metaFile = (id: string) => new File(driveDir(id), 'meta.json');

export function newDriveId(now = new Date()): string {
  const p = (n: number) => String(n).padStart(2, '0');
  return `${now.getFullYear()}${p(now.getMonth() + 1)}${p(now.getDate())}-${p(now.getHours())}${p(now.getMinutes())}${p(now.getSeconds())}`;
}

export async function createDrive(meta: DriveMeta): Promise<void> {
  const dir = driveDir(meta.drive_id);
  dir.create({ intermediates: true, idempotent: true });
  await dataFile(meta.drive_id).write(DATA_HEADER + '\n');
  await labelsFile(meta.drive_id).write(labelsToCsv([]));
  await writeMeta(meta);
}

export async function writeMeta(meta: DriveMeta): Promise<void> {
  await metaFile(meta.drive_id).write(JSON.stringify(meta, null, 2));
}

export async function appendData(id: string, csvBody: string): Promise<void> {
  if (csvBody) await dataFile(id).write(csvBody, { append: true });
}

export async function writeLabels(id: string, labels: LabelEvent[]): Promise<void> {
  await labelsFile(id).write(labelsToCsv(labels));
}

export async function readMeta(id: string): Promise<DriveMeta | null> {
  try {
    return JSON.parse(await metaFile(id).text()) as DriveMeta;
  } catch {
    return null;
  }
}

export async function readLabels(id: string): Promise<LabelEvent[]> {
  const f = labelsFile(id);
  return f.exists ? parseLabelsCsv(await f.text()) : [];
}

/** All drives, newest first. */
export async function listDrives(): Promise<DriveMeta[]> {
  const ids = root()
    .list()
    .filter((e): e is Directory => e instanceof Directory)
    .map((d) => d.name);
  const metas = await Promise.all(ids.map(readMeta));
  return metas.filter((m): m is DriveMeta => m != null).sort((a, b) => b.started_at.localeCompare(a.started_at));
}

/** The drive's samples, parsed from data.csv. Large drives take a moment, so call it once. */
export async function readRows(id: string) {
  const f = dataFile(id);
  return f.exists ? parseDataCsv(await f.text()) : [];
}

/**
 * Save corrected labels. The first time, the original labels.csv is kept as labels_raw.csv, so the
 * passenger's own taps are never lost.
 */
export async function saveReviewedLabels(id: string, labels: LabelEvent[]): Promise<void> {
  const raw = new File(driveDir(id), 'labels_raw.csv');
  const current = labelsFile(id);
  if (!raw.exists && current.exists) await raw.write(await current.text());
  await writeLabels(id, labels);
}

/** Remove every recorded drive. Used by Settings, behind a confirmation. */
export function deleteAllDrives(): number {
  const dirs = root().list().filter((e): e is Directory => e instanceof Directory);
  dirs.forEach((d) => d.delete());
  return dirs.length;
}

/** Change a drive's route name. */
export async function renameDrive(id: string, name: string): Promise<void> {
  const m = await readMeta(id);
  if (m) await writeMeta({ ...m, route_name: name });
}

export function deleteDrive(id: string): void {
  const d = driveDir(id);
  if (d.exists) d.delete();
}

/**
 * A drive whose meta has no ended_at was interrupted (crash, killed app). Its data.csv was appended
 * every couple of seconds, so everything up to the last flush is there. Rebuild the stats from the file.
 */
export async function recoverUnfinished(activeId?: string): Promise<string[]> {
  const recovered: string[] = [];
  for (const m of await listDrives()) {
    if (m.ended_at || m.drive_id === activeId) continue;
    const rows = parseDataCsv(await dataFile(m.drive_id).text());
    const labels = await readLabels(m.drive_id);
    const counts = emptyCounts();
    labels.forEach((l) => counts[l.label]++);
    const last = rows.at(-1)?.t_ms;
    const first = rows[0]?.t_ms;
    await writeMeta({
      ...m,
      ended_at: last ? new Date(last).toISOString() : m.started_at,
      recovered: true,
      n_samples: rows.length,
      measured_hz: rows.length > 1 && last && first ? ((rows.length - 1) * 1000) / (last - first) : null,
      n_labels_by_class: counts,
    });
    recovered.push(m.drive_id);
  }
  return recovered;
}

/** Labels from every drive, at the GPS fix stored with each tap. Reads only the small labels.csv files. */
export async function labelPoints(): Promise<MapPoint[]> {
  const out: MapPoint[] = [];
  for (const m of await listDrives()) {
    // An Auto drive's labels are the model's own alerts, which the map already shows as Detected pins. Once you have
    // reviewed the drive (labels_raw.csv exists) the labels you kept are shown as labels.
    if (m.auto && !new File(driveDir(m.drive_id), 'labels_raw.csv').exists) continue;
    (await readLabels(m.drive_id)).forEach((l) => {
      if (l.lat == null || l.lon == null) return;
      const iso = new Date(l.t_ms).toISOString();
      out.push({
        id: `${m.drive_id}-${l.t_ms}`,
        lat: l.lat,
        lon: l.lon,
        class: l.label,
        confidence: 1,
        confirmations: 1,
        source: 'label',
        first_seen: iso,
        last_seen: iso,
        drive_id: m.drive_id,
      });
    });
  }
  return out;
}

/**
 * Merge repeated detections in the Auto drives' labels (labels less than 3 s apart become one, the first kept). The
 * labels as they were are saved once as labels_before_merge.csv. Drives whose labels were already corrected in Review
 * (labels_raw.csv exists) are left alone.
 */
export async function mergeAutoDriveLabels(): Promise<{ drives: number; before: number; after: number }> {
  let drives = 0;
  let before = 0;
  let after = 0;
  for (const meta of await listDrives()) {
    if (!meta.auto) continue;
    const id = meta.drive_id;
    if (new File(driveDir(id), 'labels_raw.csv').exists) continue;
    // A trip that is still being written is left for the next launch.
    if (meta.ended_at && Date.now() - Date.parse(meta.ended_at) < 10 * 60_000) continue;
    // Merge from the original labels when an earlier pass already saved them, so a wider gap gives the same result as
    // merging the originals once, not a second merge of labels that were already merged.
    const backup = new File(driveDir(id), 'labels_before_merge.csv');
    const hadBackup = backup.exists;
    const labels = hadBackup ? parseLabelsCsv(await backup.text()) : await readLabels(id);
    const merged = mergeRepeats(labels);
    before += labels.length;
    after += merged.length;
    if (!hadBackup && merged.length >= labels.length) continue; // nothing repeated: leave the drive alone
    if (!hadBackup) await backup.write(labelsToCsv(labels));
    await writeLabels(id, merged);
    const counts = emptyCounts();
    merged.forEach((l) => (counts[l.label] += 1));
    await writeMeta({ ...meta, n_labels_by_class: counts });
    drives++;
  }
  return { drives, before, after };
}
