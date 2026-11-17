import { useColorScheme } from 'react-native';

/**
 * RoadSense design tokens. Follows the system appearance. Neutral surfaces and one brand colour,
 * a light blue (`accent`), for actions, selection and progress. Red (`danger`) is only for
 * destructive actions and errors. There are no other colours: event types are told apart by
 * icon and label, never by colour. Use these tokens, never hard-coded values.
 */
export const lightColors = {
  page: '#FFFFFF',
  /** Filled cards and grouped settings. */
  surface: '#F3F6F9',
  /** Floating map controls and the detail card sitting on the map. */
  mapControl: '#FFFFFF',
  border: '#DCE3EA',
  text: '#12171D',
  textMuted: '#5B6672',
  /** The brand light blue. Fills use `onAccent` text. */
  accent: '#5BB8F5',
  /** The same blue as small text or an icon on the page (contrast safe). */
  accentText: '#1A73AE',
  onAccent: '#0A2536',
  danger: '#C23B32',
  onDanger: '#FFFFFF',
  overlay: 'rgba(18, 23, 29, 0.45)',
};

export const darkColors: typeof lightColors = {
  page: '#0F1216',
  surface: '#1A1F25',
  mapControl: '#1A1F25',
  border: '#2B323A',
  text: '#F1F4F7',
  textMuted: '#98A2AD',
  accent: '#5BB8F5',
  accentText: '#7CC8FA',
  onAccent: '#0A2536',
  danger: '#FF6B63',
  onDanger: '#2B0B09',
  overlay: 'rgba(0, 0, 0, 0.55)',
};

export type Colors = typeof lightColors;

export const radii = { sm: 10, md: 14, lg: 20, pill: 999 } as const;
export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 24, xxl: 32 } as const;

export const type = {
  title: { fontSize: 32, lineHeight: 38, fontWeight: '800' as const },
  heading: { fontSize: 22, lineHeight: 28, fontWeight: '700' as const },
  body: { fontSize: 17, lineHeight: 24, fontWeight: '400' as const },
  bodyStrong: { fontSize: 17, lineHeight: 24, fontWeight: '600' as const },
  caption: { fontSize: 14, lineHeight: 19, fontWeight: '400' as const },
  label: { fontSize: 12, lineHeight: 16, fontWeight: '700' as const, letterSpacing: 0.6 },
};

/** Minimum touch target, in points. */
export const MIN_TOUCH = 44;

export function useTheme() {
  const dark = useColorScheme() === 'dark';
  return { colors: dark ? darkColors : lightColors, dark, radii, spacing };
}
