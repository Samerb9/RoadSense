import type Ionicons from '@expo/vector-icons/Ionicons';

import type { LabelClass } from '@/lib/types';

type IconName = React.ComponentProps<typeof Ionicons>['name'];

/** Event types are told apart by icon and label, never by colour. */
export const CLASS_INFO: Record<LabelClass, { title: string; short: string; icon: IconName; sf: string }> = {
  pothole: { title: 'Pothole', short: 'pothole', icon: 'alert-circle', sf: 'exclamationmark.circle' },
  speed_bump: { title: 'Speed bump', short: 'bump', icon: 'trending-up', sf: 'chart.line.uptrend.xyaxis' },
  manhole: { title: 'Manhole', short: 'manhole', icon: 'radio-button-on', sf: 'circle.circle' },
  rough: { title: 'Rough patch', short: 'rough', icon: 'pulse', sf: 'waveform.path' },
  other: { title: 'Other', short: 'other', icon: 'ellipsis-horizontal-circle', sf: 'ellipsis.circle' },
};
