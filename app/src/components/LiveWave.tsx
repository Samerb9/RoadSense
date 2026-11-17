import { useEffect, useState } from 'react';
import { View, type LayoutChangeEvent } from 'react-native';
import Svg, { Line, Path } from 'react-native-svg';

import { useTheme } from '@/theme';

/**
 * The last few seconds of shaking as a line, so you can see the phone feeling the road.
 * It reads the values ten times a second, never per sample, so it costs almost nothing.
 */
export function LiveWave({ source, height = 56 }: { source: () => number[]; height?: number }) {
  const { colors } = useTheme();
  const [w, setW] = useState(0);
  const [values, setValues] = useState<number[]>([]);

  useEffect(() => {
    const id = setInterval(() => setValues(source()), 100);
    return () => clearInterval(id);
  }, [source]);

  const mid = height / 2;
  let peak = 3;
  for (const v of values) if (Math.abs(v) > peak) peak = Math.abs(v);
  const scale = (mid - 4) / Math.min(peak, 12);
  const n = values.length;
  let d = '';
  if (w > 0 && n > 1) {
    const step = w / 199;
    const offset = w - (n - 1) * step;
    for (let i = 0; i < n; i++) {
      const y = mid - Math.max(-12, Math.min(12, values[i])) * scale;
      d += `${i === 0 ? 'M' : 'L'}${(offset + i * step).toFixed(1)} ${y.toFixed(1)}`;
    }
  }

  return (
    <View style={{ height }} onLayout={(e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width)} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      {w > 0 ? (
        <Svg width={w} height={height}>
          <Line x1={0} x2={w} y1={mid} y2={mid} stroke={colors.border} strokeWidth={1} />
          {d ? <Path d={d} stroke={colors.accent} strokeWidth={2} fill="none" strokeLinejoin="round" strokeLinecap="round" /> : null}
        </Svg>
      ) : null}
    </View>
  );
}
