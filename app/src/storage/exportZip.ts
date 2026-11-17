import { File, Paths } from 'expo-file-system';
import * as Sharing from 'expo-sharing';
import { zipSync } from 'fflate';

import { dataFile, driveDir, labelsFile, metaFile } from './drives';

/**
 * Zip the data.csv, labels.csv and meta.json of one or more drives (each in its own folder inside
 * the zip) and open the share sheet. Light compression, so a long drive does not take long to pack.
 */
export async function shareDrivesZip(ids: string[]): Promise<void> {
  const entries: Record<string, Uint8Array> = {};
  for (const id of ids) {
    // labels_raw.csv holds the passenger's original taps, when the labels were later corrected.
    for (const f of [dataFile(id), labelsFile(id), metaFile(id), new File(driveDir(id), 'labels_raw.csv')]) {
      if (f.exists) entries[`${id}/${f.name}`] = await f.bytes();
    }
  }
  const zipped = zipSync(entries, { level: 1 });
  const name = ids.length === 1 ? `roadsense-${ids[0]}.zip` : `roadsense-${ids.length}-drives.zip`;
  const out = new File(Paths.cache, name);
  if (out.exists) out.delete();
  await out.write(zipped);
  await Sharing.shareAsync(out.uri, { mimeType: 'application/zip', dialogTitle: ids.length === 1 ? `RoadSense drive ${ids[0]}` : 'RoadSense drives', UTI: 'public.zip-archive' });
}

export const shareDriveZip = (id: string) => shareDrivesZip([id]);
