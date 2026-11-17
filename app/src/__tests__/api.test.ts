import { afterEach, describe, expect, it, jest } from '@jest/globals';

import { postDetections, toMapPoint, type ApiPothole } from '../api/client';
import { cleanUrl } from '../api/config';
import type { Detection } from '../detection/types';

const settings = { url: 'http://10.0.0.5:8000/', apiKey: 'k', send: true };

afterEach(() => {
  jest.restoreAllMocks();
});

describe('api client', () => {
  it('sends only detection fields, never the local uploaded flag or anything else', async () => {
    const calls: { url: string; init: RequestInit }[] = [];
    jest.spyOn(globalThis, 'fetch').mockImplementation((async (url: string, init: RequestInit) => {
      calls.push({ url, init });
      return { ok: true, json: async () => ({ accepted: 1, duplicates: 0 }) } as Response;
    }) as typeof fetch);

    const d = { id: 'a', drive_id: 'd', t_ms: 1, lat: 33.9, lon: 35.5, class: 'pothole', confidence: 0.8, uploaded: false, samples: [1, 2, 3] } as unknown as Detection;
    await postDetections(settings, [d]);

    expect(calls[0].url).toBe('http://10.0.0.5:8000/detections');
    const sent = JSON.parse(calls[0].init.body as string);
    expect(Object.keys(sent)).toEqual(['detections']);
    expect(Object.keys(sent.detections[0]).sort()).toEqual(['class', 'confidence', 'drive_id', 'id', 'lat', 'lon', 't_ms']);
    expect((calls[0].init.headers as Record<string, string>)['X-API-Key']).toBe('k');
  });

  it('turns an API pothole into a map point', () => {
    const p: ApiPothole = {
      id: 'p-1', lat: 1, lon: 2, class: 'pothole', confidence: 0.9, confirmations: 3,
      first_seen: '2026-11-01T00:00:00Z', last_seen: '2026-11-02T00:00:00Z', rank: 1.2, feedback: null,
    };
    const m = toMapPoint(p);
    expect(m.source).toBe('merged');
    expect(m.sample).toBeUndefined();
    expect(m.confirmations).toBe(3);
  });

  it('removes trailing slashes from the address', () => {
    expect(cleanUrl(' http://a.b:8000// ')).toBe('http://a.b:8000');
  });
});
