import { useState } from 'react';
import { Pressable, View, type LayoutChangeEvent } from 'react-native';
import Svg, { Circle, Line, Path } from 'react-native-svg';

import { useTheme } from '@/theme';

export type ChartMarker = { at: number; selected: boolean };

/**
 * A min and max envelope of a signal with label markers. `at` and the tap position are fractions
 * (0 to 1) of the chart width. No animation, so it stays smooth while you tap through a drive.
 */
export function ReviewChart({
  min,
  max,
  yMax,
  markers,
  height = 120,
  onPress,
  label,
}: {
  min: number[];
  max: number[];
  yMax: number;
  markers: ChartMarker[];
  height?: number;
  onPress?: (fraction: number) => void;
  label: string;
}) {
  const { colors } = useTheme();
  const [w, setW] = useState(0);
  const onLayout = (e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width);

  const mid = height / 2;
  const y = (v: number) => mid - (Math.max(-yMax, Math.min(yMax, v)) / yMax) * (mid - 6);
  const cols = min.length;
  const step = cols > 1 ? w / (cols - 1) : w;

  let d = '';
  for (let c = 0; c < cols; c++) {
    const x = c * step;
    const lo = y(min[c]);
    const hi = y(max[c]);
    // At least one point of height, so a flat stretch still shows as a line.
    d += `M${x.toFixed(1)} ${hi.toFixed(1)}L${x.toFixed(1)} ${Math.max(lo, hi + 1).toFixed(1)}`;
  }

  return (
    <Pressable
      accessibilityRole="image"
      accessibilityLabel={label}
      onPress={onPress ? (e) => onPress(w > 0 ? Math.max(0, Math.min(1, e.nativeEvent.locationX / w)) : 0) : undefined}
      onLayout={onLayout}
      style={{ height }}
    >
      <View pointerEvents="none">
        {w > 0 ? (
          <Svg width={w} height={height}>
            <Line x1={0} x2={w} y1={mid} y2={mid} stroke={colors.border} strokeWidth={1} />
            <Path d={d} stroke={colors.textMuted} strokeWidth={1.2} fill="none" />
            {markers.map((m, i) => (
              <Line
                key={`l${i}`}
                x1={m.at * w}
                x2={m.at * w}
                y1={0}
                y2={height}
                stroke={m.selected ? colors.text : colors.accent}
                strokeWidth={m.selected ? 2 : 1.5}
              />
            ))}
            {markers.map((m, i) => (
              <Circle key={`c${i}`} cx={m.at * w} cy={6} r={m.selected ? 5 : 3.5} fill={m.selected ? colors.text : colors.accent} />
            ))}
          </Svg>
        ) : null}
      </View>
    </Pressable>
  );
}
