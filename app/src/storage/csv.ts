import { LABEL_CLASSES, type LabelClass, type LabelEvent, type Row } from '@/lib/types';

export const DATA_HEADER = 't_ms,ax,ay,az,gx,gy,gz,lat,lon,speed_mps,gps_acc_m,label,wx,wy,wz';
export const LABELS_HEADER = 't_ms,label,lat,lon';

const num = (v: number | null, digits: number) => (v == null || !Number.isFinite(v) ? '' : v.toFixed(digits));

export function rowToCsv(r: Row): string {
  return [
    Math.round(r.t_ms),
    num(r.ax, 4),
    num(r.ay, 4),
    num(r.az, 4),
    num(r.gx, 4),
    num(r.gy, 4),
    num(r.gz, 4),
    num(r.lat, 7),
    num(r.lon, 7),
    num(r.speed_mps, 2),
    num(r.gps_acc_m, 1),
    r.label,
    num(r.wx ?? null, 5),
    num(r.wy ?? null, 5),
    num(r.wz ?? null, 5),
  ].join(',');
}

/** Rows → CSV body lines (no header), each line terminated by \n. */
export function rowsToCsv(rows: Row[]): string {
  let out = '';
  for (const r of rows) out += rowToCsv(r) + '\n';
  return out;
}

export function labelsToCsv(labels: LabelEvent[]): string {
  const line = (l: LabelEvent) => `${Math.round(l.t_ms)},${l.label},${num(l.lat ?? null, 7)},${num(l.lon ?? null, 7)}`;
  return LABELS_HEADER + '\n' + labels.map(line).join('\n') + (labels.length ? '\n' : '');
}

export function parseLabelsCsv(text: string): LabelEvent[] {
  const n = (s?: string) => (s == null || s === '' ? null : Number(s));
  return text
    .split('\n')
    .slice(1)
    .map((line) => line.trim().split(','))
    .filter(([t, l]) => t && (LABEL_CLASSES as readonly string[]).includes(l))
    .map(([t, l, lat, lon]) => ({ t_ms: Number(t), label: l as LabelClass, lat: n(lat), lon: n(lon) }));
}

/** Parse data.csv into numeric columns. Lenient: skips malformed lines (e.g. a torn last line after a crash). */
export function parseDataCsv(text: string): Row[] {
  const lines = text.split('\n');
  const rows: Row[] = [];
  const n = (s: string) => (s === '' ? null : Number(s));
  for (let i = 1; i < lines.length; i++) {
    const c = lines[i].split(',');
    // 12 columns before rotation rate was recorded, 15 after.
    if ((c.length !== 12 && c.length !== 15) || c[0] === '') continue;
    const t = Number(c[0]);
    if (!Number.isFinite(t)) continue;
    rows.push({
      t_ms: t,
      ax: Number(c[1]),
      ay: Number(c[2]),
      az: Number(c[3]),
      gx: Number(c[4]),
      gy: Number(c[5]),
      gz: Number(c[6]),
      lat: n(c[7]),
      lon: n(c[8]),
      speed_mps: n(c[9]),
      gps_acc_m: n(c[10]),
      label: (c[11] as LabelClass) || '',
      ...(c.length === 15 ? { wx: n(c[12]), wy: n(c[13]), wz: n(c[14]) } : {}),
    });
  }
  return rows;
}
