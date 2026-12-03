import AsyncStorage from '@react-native-async-storage/async-storage';
import { beforeEach, describe, expect, it } from '@jest/globals';

import { addDetection, clearDetections, listDetections, markUploaded, pendingDetections } from '../detection/queue';
import type { Detection } from '../detection/types';

const det = (id: string, uploaded = false): Detection => ({
  id,
  drive_id: 'det-1',
  t_ms: 1000,
  lat: 33.9,
  lon: 35.5,
  class: 'pothole',
  confidence: 0.8,
  uploaded,
});

describe('detection queue', () => {
  beforeEach(async () => {
    await clearDetections();
  });

  it('stores a detection once even if added twice', async () => {
    await addDetection(det('a'));
    await addDetection(det('a'));
    expect(await listDetections()).toHaveLength(1);
  });

  it('lists only pending detections and marks them uploaded', async () => {
    await addDetection(det('a'));
    await addDetection(det('b'));
    await addDetection(det('c'));
    expect((await pendingDetections()).map((d) => d.id)).toEqual(['a', 'b', 'c']);
    await markUploaded(['a', 'c']);
    expect((await pendingDetections()).map((d) => d.id)).toEqual(['b']);
    expect(await listDetections()).toHaveLength(3);
  });

  it('respects the batch limit', async () => {
    for (let i = 0; i < 5; i++) await addDetection(det(`x${i}`));
    expect(await pendingDetections(2)).toHaveLength(2);
  });

  it('drops uploaded detections before unsent ones when the queue is full', async () => {
    const old = Array.from({ length: 1995 }, (_, i) => det(`up${i}`, true));
    await AsyncStorage.setItem('roadsense.detections.v1', JSON.stringify(old));
    for (let i = 0; i < 20; i++) await addDetection(det(`new${i}`));
    expect(await listDetections()).toHaveLength(2000);
    expect(await pendingDetections()).toHaveLength(20);
  });
});
