import { beforeEach, describe, expect, it, jest } from '@jest/globals';

import { addDetection, clearDetections, pendingDetections } from '../detection/queue';
import type { Detection } from '../detection/types';
import { postDetections } from '../api/client';
import { uploadPending } from '../api/upload';

jest.mock('../api/client', () => ({ postDetections: jest.fn() }));
const post = postDetections as unknown as jest.Mock<(...a: unknown[]) => Promise<unknown>>;

const det = (id: string): Detection => ({ id, drive_id: 'd', t_ms: 1, lat: 33.9, lon: 35.5, class: 'pothole', confidence: 0.8, uploaded: false });
const server = { url: 'http://x', key: '', send: true } as never;

describe('upload when the server is unreachable', () => {
  beforeEach(async () => {
    await clearDetections();
    post.mockReset();
  });

  it('keeps every detection queued, reports the error, and sends them once the server is back', async () => {
    await addDetection(det('a'));
    await addDetection(det('b'));

    post.mockRejectedValue(new Error('Network request failed'));
    const down = await uploadPending(server);
    expect(down.sent).toBe(0);
    expect(down.remaining).toBe(2);
    expect(down.error).toMatch(/Network/);
    expect(await pendingDetections(10)).toHaveLength(2);

    post.mockResolvedValue({ accepted: 2, duplicates: 0 });
    const up = await uploadPending(server);
    expect(up.sent).toBe(2);
    expect(up.remaining).toBe(0);
    expect(await pendingDetections(10)).toHaveLength(0);
  });

  it('does nothing when sending is switched off', async () => {
    await addDetection(det('a'));
    const r = await uploadPending({ url: 'http://x', key: '', send: false } as never);
    expect(r.sent).toBe(0);
    expect(post).not.toHaveBeenCalled();
    expect(await pendingDetections(10)).toHaveLength(1);
  });
});

describe('upload when the server refuses one detection', () => {
  beforeEach(async () => {
    await clearDetections();
    post.mockReset();
  });

  it('sends the others and does not retry the refused one', async () => {
    await addDetection(det('bad'));
    await addDetection(det('good'));
    post.mockImplementation(async (_s: unknown, list: unknown) => {
      if ((list as Detection[]).some((d) => d.id === 'bad')) throw new Error('HTTP 422');
      return { accepted: 1, duplicates: 0 };
    });
    const r = await uploadPending(server);
    expect(r.sent).toBe(1);
    expect(r.error).toBeUndefined();
    expect(await pendingDetections(10)).toHaveLength(0);
  });
});
