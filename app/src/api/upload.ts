import { markUploaded, pendingDetections } from '@/detection/queue';
import { postDetections } from './client';
import { loadServer, type ServerSettings } from './config';

const BATCH = 200;

export type UploadResult = { sent: number; remaining: number; error?: string };

/** Sends queued detections in batches. Does nothing unless a server is set and sending is on. */
export async function uploadPending(settings?: ServerSettings): Promise<UploadResult> {
  const s = settings ?? (await loadServer());
  if (!s.url || !s.send) return { sent: 0, remaining: (await pendingDetections(10_000)).length };
  let sent = 0;
  try {
    for (;;) {
      const batch = await pendingDetections(BATCH);
      if (!batch.length) break;
      await postDetections(s, batch);
      await markUploaded(batch.map((d) => d.id));
      sent += batch.length;
    }
    return { sent, remaining: 0 };
  } catch (e) {
    return { sent, remaining: (await pendingDetections(10_000)).length, error: e instanceof Error ? e.message : 'failed' };
  }
}
