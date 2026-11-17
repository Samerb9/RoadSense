import type { Detection } from '@/detection/types';
import type { LabelClass, MapPoint } from '@/lib/types';
import type { ServerSettings } from './config';
import { cleanUrl } from './config';

/** The request and response shapes are the contract in docs/API_CONTRACT.md. */
export type ApiPothole = {
  id: string;
  lat: number;
  lon: number;
  class: LabelClass;
  confidence: number;
  confirmations: number;
  first_seen: string;
  last_seen: string;
  rank: number;
  feedback: 'false_alarm' | 'fixed' | null;
};

const TIMEOUT_MS = 8000;

async function call<T>(s: ServerSettings, path: string, init?: RequestInit, timeoutMs = TIMEOUT_MS): Promise<T> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const res = await fetch(`${cleanUrl(s.url)}${path}`, {
      ...init,
      signal: ctl.signal,
      headers: { 'Content-Type': 'application/json', ...(s.apiKey ? { 'X-API-Key': s.apiKey } : {}), ...(init?.headers ?? {}) },
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

export const checkHealth = (s: ServerSettings, timeoutMs?: number) => call<{ status: string }>(s, '/health', undefined, timeoutMs);

/** Only the detection fields are sent. `uploaded` is a local flag and is left out. */
export function postDetections(s: ServerSettings, list: Detection[]) {
  const detections = list.map(({ id, drive_id, t_ms, lat, lon, class: cls, confidence }) => ({ id, drive_id, t_ms, lat, lon, class: cls, confidence }));
  return call<{ accepted: number; duplicates: number }>(s, '/detections', { method: 'POST', body: JSON.stringify({ detections }) });
}

export async function fetchPotholes(s: ServerSettings): Promise<ApiPothole[]> {
  return (await call<{ potholes: ApiPothole[] }>(s, '/potholes')).potholes;
}

export function postFeedback(s: ServerSettings, potholeId: string, kind: 'false_alarm' | 'fixed' | null) {
  return call<{ ok: boolean }>(s, '/feedback', { method: 'POST', body: JSON.stringify({ pothole_id: potholeId, kind }) });
}

export const toMapPoint = (p: ApiPothole): MapPoint => ({
  id: p.id,
  lat: p.lat,
  lon: p.lon,
  class: p.class,
  confidence: p.confidence,
  confirmations: p.confirmations,
  source: 'merged',
  first_seen: p.first_seen,
  last_seen: p.last_seen,
});
