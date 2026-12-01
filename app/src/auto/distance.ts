import { haversineKm } from '@/recording/align';

/**
 * Distance of an Auto trip from its location fixes, the same way a Record drive counts it: fixes with an accuracy worse
 * than 30 m are ignored, and the position only advances after a move of more than 2 m, so a phone sitting still does not
 * add up GPS jitter. Auto drives hold only short clips around detections, so this cannot come from the clips.
 */
export class DistanceMeter {
  km = 0;
  private last: { lat: number; lon: number } | null = null;

  add(lat: number, lon: number, accM: number | null) {
    if (accM != null && accM > 30) return;
    if (!this.last) {
      this.last = { lat, lon };
      return;
    }
    const d = haversineKm(this.last.lat, this.last.lon, lat, lon);
    if (d > 0.002) {
      this.km += d;
      this.last = { lat, lon };
    }
  }
}
