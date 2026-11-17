import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';

import { pendingDetections } from '@/detection/queue';
import { checkHealth } from './client';
import { loadServer } from './config';
import { uploadPending } from './upload';

export type ServerState = 'none' | 'checking' | 'ok' | 'offline';
export type ServerStatus = { state: ServerState; pending: number };

/**
 * Where the server link stands. When a screen comes into view this checks the server quickly and,
 * if sending is on and the server answers, sends what is waiting. Nothing happens without a server.
 */
export function useServerStatus(): ServerStatus & { refresh: () => Promise<void> } {
  const [status, setStatus] = useState<ServerStatus>({ state: 'none', pending: 0 });

  const refresh = useCallback(async () => {
    const s = await loadServer();
    if (!s.url) {
      setStatus({ state: 'none', pending: 0 });
      return;
    }
    let pending = (await pendingDetections(10_000)).length;
    setStatus({ state: 'checking', pending });
    try {
      await checkHealth(s, 3000);
    } catch {
      setStatus({ state: 'offline', pending });
      return;
    }
    if (s.send && pending > 0) {
      await uploadPending(s);
      pending = (await pendingDetections(10_000)).length;
    }
    setStatus({ state: 'ok', pending });
  }, []);

  useFocusEffect(
    useCallback(() => {
      refresh();
    }, [refresh]),
  );

  return { ...status, refresh };
}
