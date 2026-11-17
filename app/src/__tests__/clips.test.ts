import { describe, expect, it } from '@jest/globals';

import { ClipRecorder, type Clip } from '../auto/clips';

type Row = { t_ms: number };
const feed = (rec: ClipRecorder<Row, string>, from: number, to: number, step = 20) => {
  for (let t = from; t <= to; t += step) rec.push({ t_ms: t });
};

describe('ClipRecorder', () => {
  it('makes no clip when nothing is detected', () => {
    const clips: Clip<Row, string>[] = [];
    const rec = new ClipRecorder<Row, string>({ onClip: (c) => clips.push(c) });
    feed(rec, 0, 30_000);
    rec.flush();
    expect(clips).toHaveLength(0);
  });

  it('keeps 5 s before and 5 s after a detection, in order, without duplicates', () => {
    const clips: Clip<Row, string>[] = [];
    const rec = new ClipRecorder<Row, string>({ onClip: (c) => clips.push(c) });
    feed(rec, 0, 20_000);
    rec.mark(20_000, 'pothole');
    feed(rec, 20_020, 30_000);
    expect(clips).toHaveLength(1);
    const rows = clips[0].rows.map((r) => r.t_ms);
    expect(rows[0]).toBe(15_000);
    expect(rows[rows.length - 1]).toBe(25_000);
    expect(new Set(rows).size).toBe(rows.length);
    expect([...rows].sort((a, b) => a - b)).toEqual(rows);
    expect(clips[0].marks.map((m) => m.payload)).toEqual(['pothole']);
  });

  it('a second detection inside an open clip extends it instead of starting another', () => {
    const clips: Clip<Row, string>[] = [];
    const rec = new ClipRecorder<Row, string>({ onClip: (c) => clips.push(c) });
    feed(rec, 0, 10_000);
    rec.mark(10_000, 'a');
    feed(rec, 10_020, 14_000);
    rec.mark(14_000, 'b');
    feed(rec, 14_020, 30_000);
    expect(clips).toHaveLength(1);
    expect(clips[0].marks.map((m) => m.payload)).toEqual(['a', 'b']);
    expect(clips[0].rows[clips[0].rows.length - 1].t_ms).toBe(19_000);
  });

  it('two detections far apart make two clips', () => {
    const clips: Clip<Row, string>[] = [];
    const rec = new ClipRecorder<Row, string>({ onClip: (c) => clips.push(c) });
    feed(rec, 0, 10_000);
    rec.mark(10_000, 'a');
    feed(rec, 10_020, 40_000);
    rec.mark(40_000, 'b');
    feed(rec, 40_020, 60_000);
    expect(clips.map((c) => c.marks[0].payload)).toEqual(['a', 'b']);
    // The second clip starts after the first one ended.
    expect(clips[1].rows[0].t_ms).toBeGreaterThan(clips[0].rows[clips[0].rows.length - 1].t_ms);
  });

  it('flush ends a clip early, keeping what was collected', () => {
    const clips: Clip<Row, string>[] = [];
    const rec = new ClipRecorder<Row, string>({ onClip: (c) => clips.push(c) });
    feed(rec, 0, 10_000);
    rec.mark(10_000, 'a');
    feed(rec, 10_020, 12_000);
    expect(rec.isOpen).toBe(true);
    rec.flush();
    expect(rec.isOpen).toBe(false);
    expect(clips).toHaveLength(1);
    expect(clips[0].rows[clips[0].rows.length - 1].t_ms).toBe(12_000);
  });

  it('a detection right at the start only has the history that exists', () => {
    const clips: Clip<Row, string>[] = [];
    const rec = new ClipRecorder<Row, string>({ onClip: (c) => clips.push(c) });
    feed(rec, 0, 1000);
    rec.mark(1000, 'a');
    rec.flush();
    expect(clips[0].rows[0].t_ms).toBe(0);
  });
});
