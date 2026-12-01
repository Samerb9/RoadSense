import '@/auto/task';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';

import { session } from '@/recording/session';
import { recoverUnfinished } from '@/storage/drives';
import { restoreAuto } from '@/auto/service';
import { loadModel } from '@/detection/model';
import { mergeOldRepeatsOnce } from '@/detection/migrate';
import { loadPrefs } from '@/settings/prefs';
import { useTheme } from '@/theme';

export default function RootLayout() {
  const { colors } = useTheme();

  useEffect(() => {
    loadPrefs();
    // The imported model first, so Auto uses it. Then watch again if Auto was on.
    loadModel().finally(() => restoreAuto());
    // Interrupted drives are repaired quietly. Their rows say "recovered".
    recoverUnfinished(session.driveId ?? undefined)
      .catch((e) => console.warn('recovery failed', e))
      .finally(() => mergeOldRepeatsOnce());
  }, []);

  return (
    <>
      <StatusBar style="auto" />
      <Stack
        screenOptions={{
          headerTintColor: colors.text,
          headerBackButtonDisplayMode: 'minimal',
          headerShadowVisible: false,
          headerStyle: { backgroundColor: colors.page },
          contentStyle: { backgroundColor: colors.page },
        }}
      >
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="drive/new" options={{ title: 'Record' }} />
        <Stack.Screen name="drive/record" options={{ title: 'Recording', headerBackVisible: false, gestureEnabled: false, animation: 'fade' }} />
        <Stack.Screen name="drive/[id]" options={{ title: 'Drive' }} />
        <Stack.Screen name="drive/review" options={{ title: 'Review' }} />
        <Stack.Screen name="debug/sensors" options={{ title: 'Sensor check' }} />
        <Stack.Screen name="detect" options={{ title: 'Detect' }} />
        <Stack.Screen name="performance" options={{ title: 'Performance' }} />
        <Stack.Screen name="server" options={{ title: 'Server' }} />
        <Stack.Screen name="settings" options={{ title: 'Settings' }} />
      </Stack>
    </>
  );
}
