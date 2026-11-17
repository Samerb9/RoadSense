import AsyncStorage from '@react-native-async-storage/async-storage';

export type ServerSettings = {
  /** Base URL of the RoadSense server, for example http://192.168.1.20:8000. Empty means no server. */
  url: string;
  apiKey: string;
  /** Off by default. Detections only leave the phone when this is on. */
  send: boolean;
};

const KEY = 'roadsense.server.v1';
export const DEFAULT_SERVER: ServerSettings = { url: '', apiKey: '', send: false };

export const cleanUrl = (u: string) => u.trim().replace(/\/+$/, '');

export async function loadServer(): Promise<ServerSettings> {
  try {
    const raw = await AsyncStorage.getItem(KEY);
    return raw ? { ...DEFAULT_SERVER, ...JSON.parse(raw) } : DEFAULT_SERVER;
  } catch {
    return DEFAULT_SERVER;
  }
}

export async function saveServer(s: ServerSettings) {
  await AsyncStorage.setItem(KEY, JSON.stringify({ ...s, url: cleanUrl(s.url) }));
}
