import { markRejected, markUploaded, pendingDetections } from '@/detection/queue';
import { postDetections } from './client';
import { loadServer, type ServerSettings } from './config';

const BATCH = 200;

export type UploadResult = { sent: number; remaining: number; error?: string };

const refused = (e: unknown) => e instanceof Error && e.message === 'HTTP 422';

/** Sends queued detections in batches. Does nothing unless a server is set and sending is on. */
export async function uploadPending(settings?: ServerSettings): Promise<UploadResult> {
  const s = settings ?? (await loadServer());
  if (!s.url || !s.send) return { sent: 0, remaining: (await pendingDetections(10_000)).length };
  let sent = 0;
  try {
    for (;;) {
      const batch = await pendingDetections(BATCH);
      if (!batch.length) break;
      try {
        await postDetections(s, batch);
        await markUploaded(batch.map((d) => d.id));
        sent += batch.length;
      } catch (e) {
        if (!refused(e)) throw e;
        // One bad item makes the server refuse the whole batch, so send them one by one.
        for (const d of batch) {
          try {
            await postDetections(s, [d]);
            await markUploaded([d.id]);
            sent += 1;
          } catch (one) {
            if (!refused(one)) throw one;
            await markRejected([d.id]);
          }
        }
      }
    }
    return { sent, remaining: 0 };
  } catch (e) {
    return { sent, remaining: (await pendingDetections(10_000)).length, error: e instanceof Error ? e.message : 'failed' };
  }
}
