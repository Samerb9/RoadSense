import { View } from 'react-native';

import { Text } from './Text';

export function Stat({ label, value, tone }: { label: string; value: string; tone?: 'accent' | 'danger' }) {
  return (
    <View style={{ alignItems: 'center', minWidth: 64 }} accessible accessibilityLabel={`${label} ${value}`}>
      <Text variant="heading" tone={tone ?? 'default'} tabular>
        {value}
      </Text>
      <Text variant="caption" tone="muted">
        {label}
      </Text>
    </View>
  );
}

export const fmtDuration = (ms: number) => {
  const s = Math.floor(ms / 1000);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const p = (n: number) => String(n).padStart(2, '0');
  return h ? `${h}:${p(m)}:${p(s % 60)}` : `${m}:${p(s % 60)}`;
};
