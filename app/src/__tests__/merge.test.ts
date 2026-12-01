import { beforeEach, describe, expect, it, jest } from '@jest/globals';

import { mergeRepeats } from '../detection/merge';
import { mergeOldRepeatsOnce } from '../detection/migrate';
import { addDetection, clearDetections, listDetections, mergeSavedDetections } from '../detection/queue';
import type { Detection } from '../detection/types';

jest.mock('../storage/drives', () => ({ mergeAutoDriveLabels: async () => ({ drives: 0, before: 0, after: 0 }) }));

const det = (drive: string, t: number, confidence: number): Detection => ({
  id: `${drive}-${t}`, drive_id: drive, t_ms: t, lat: 33.9, lon: 35.5, class: 'pothole', confidence, uploaded: false,
});

describe('mergeRepeats', () => {
  it('turns a train of detections 1.5 s apart into one, and keeps separate jolts apart', () => {
    const train = [0, 1500, 3000, 4500, 6000].map((t) => ({ t_ms: t }));
    const later = [{ t_ms: 20_000 }, { t_ms: 21_500 }];
    expect(mergeRepeats([...train, ...later])).toEqual([{ t_ms: 0 }, { t_ms: 20_000 }]);
  });

  it('never merges across groups, and keeps the better item when told how', () => {
    const items = [
      { t_ms: 0, g: 'a', c: 0.5 },
      { t_ms: 1000, g: 'a', c: 0.9 },
      { t_ms: 1500, g: 'b', c: 0.4 },
    ];
    const out = mergeRepeats(items, { group: (x) => x.g, better: (a, b) => a.c > b.c });
    expect(out).toEqual([{ t_ms: 1000, g: 'a', c: 0.9 }, { t_ms: 1500, g: 'b', c: 0.4 }]);
  });

  it('merges a gap of exactly 3 s but not a longer one', () => {
    expect(mergeRepeats([{ t_ms: 0 }, { t_ms: 3000 }]).length).toBe(1);
    expect(mergeRepeats([{ t_ms: 0 }, { t_ms: 3001 }]).length).toBe(2);
  });
});

describe('mergeSavedDetections', () => {
  beforeEach(async () => {
    await clearDetections();
  });

  it('merges repeats within a drive, keeps the most confident, and leaves a clean queue alone', async () => {
    for (const d of [det('a', 0, 0.5), det('a', 1500, 0.8), det('a', 3000, 0.6), det('a', 30_000, 0.7), det('b', 1000, 0.55)]) await addDetection(d);
    expect(await mergeSavedDetections()).toEqual({ before: 5, after: 3 });
    expect((await listDetections()).map((d) => d.id).sort()).toEqual(['a-1500', 'a-30000', 'b-1000']);
    expect(await mergeSavedDetections()).toEqual({ before: 3, after: 3 });
  });
});

describe('mergeOldRepeatsOnce', () => {
  it('merges the saved detections once and then leaves them alone', async () => {
    await clearDetections();
    for (const d of [det('a', 0, 0.5), det('a', 1500, 0.8), det('a', 3000, 0.6)]) await addDetection(d);
    await mergeOldRepeatsOnce();
    expect(await listDetections()).toHaveLength(1);
    await addDetection(det('a', 5000, 0.5));
    await mergeOldRepeatsOnce();
    expect(await listDetections()).toHaveLength(2); // already done once: new detections are not touched
  });
});
