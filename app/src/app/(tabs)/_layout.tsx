import { NativeTabs } from 'expo-router/native-tabs';

import { useTheme } from '@/theme';

/** Native UITabBarController, so iOS 26 draws the Liquid Glass bar itself. */
export default function TabsLayout() {
  const { colors } = useTheme();
  return (
    <NativeTabs tintColor={colors.accent}>
      <NativeTabs.Trigger name="(drives)">
        <NativeTabs.Trigger.Label>Drives</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon sf={{ default: 'car', selected: 'car.fill' }} />
      </NativeTabs.Trigger>
      <NativeTabs.Trigger name="(map)">
        <NativeTabs.Trigger.Label>Map</NativeTabs.Trigger.Label>
        <NativeTabs.Trigger.Icon sf={{ default: 'map', selected: 'map.fill' }} />
      </NativeTabs.Trigger>
    </NativeTabs>
  );
}
