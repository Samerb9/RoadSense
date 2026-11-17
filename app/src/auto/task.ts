import type { LocationObject } from 'expo-location';

import { getTaskManager } from './native';
import { AUTO_TASK, handleLocations } from './service';

/**
 * Registers the background location task. This file must be imported when the app starts (it is the
 * first import in the root layout), because iOS wakes the app and expects the task to be defined already.
 */
const tm = getTaskManager();
if (tm && !tm.isTaskDefined(AUTO_TASK)) {
  tm.defineTask<{ locations: LocationObject[] }>(AUTO_TASK, async ({ data, error }) => {
    if (error || !data?.locations) return;
    handleLocations(data.locations);
  });
}
