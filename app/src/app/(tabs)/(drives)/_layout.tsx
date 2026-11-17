import { Stack } from 'expo-router';

import { useTheme } from '@/theme';

/** The page title is drawn in the screen (like the other primary pages), the header keeps the glass buttons. */
export default function DrivesStack() {
  const { colors } = useTheme();
  return (
    <Stack
      screenOptions={{
        headerShadowVisible: false,
        headerTintColor: colors.text,
        headerStyle: { backgroundColor: colors.page },
        contentStyle: { backgroundColor: colors.page },
        title: '',
      }}
    >
      <Stack.Screen name="index" options={{ title: '' }} />
    </Stack>
  );
}
