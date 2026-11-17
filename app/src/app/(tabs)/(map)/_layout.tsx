import { Stack } from 'expo-router';

/** The map fills the screen. Its header is transparent, so the native glass buttons float over it. */
export default function MapStack() {
  return (
    <Stack screenOptions={{ headerTransparent: true, headerShadowVisible: false, title: '' }}>
      <Stack.Screen name="index" options={{ title: '' }} />
    </Stack>
  );
}
