/**
 * The task manager is a native module. A build made before it was added does not have it, and
 * importing it then throws, so it is loaded defensively. Auto reports "unavailable" instead of crashing.
 */
type TaskManagerModule = typeof import('expo-task-manager');

let tm: TaskManagerModule | null = null;
let tried = false;

export function getTaskManager(): TaskManagerModule | null {
  if (!tried) {
    tried = true;
    try {
      // eslint-disable-next-line @typescript-eslint/no-require-imports
      tm = require('expo-task-manager') as TaskManagerModule;
    } catch {
      tm = null;
    }
  }
  return tm;
}

export const autoAvailable = () => getTaskManager() != null;
