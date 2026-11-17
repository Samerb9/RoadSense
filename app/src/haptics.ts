import * as H from 'expo-haptics';

import { getPrefs } from '@/settings/prefs';

/**
 * The same functions as expo-haptics, but silent when the user turned haptics off in Settings.
 * Import this instead of expo-haptics.
 */
export const ImpactFeedbackStyle = H.ImpactFeedbackStyle;
export const NotificationFeedbackType = H.NotificationFeedbackType;

const on = () => getPrefs().haptics;

export const impactAsync = (style?: H.ImpactFeedbackStyle) => (on() ? H.impactAsync(style) : Promise.resolve());
export const notificationAsync = (type?: H.NotificationFeedbackType) => (on() ? H.notificationAsync(type) : Promise.resolve());
export const selectionAsync = () => (on() ? H.selectionAsync() : Promise.resolve());
