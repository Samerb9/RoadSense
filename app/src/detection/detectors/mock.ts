import type { Detector } from '../types';

/** Reports a pothole every `every` windows. For trying the app without a real model or a real road. */
export function createMockDetector(every = 8): Detector {
  let n = 0;
  return {
    id: 'mock',
    name: 'Mock',
    predict() {
      n++;
      return n % every === 0 ? { class: 'pothole', confidence: 0.8 } : { class: 'normal', confidence: 0.9 };
    },
  };
}
