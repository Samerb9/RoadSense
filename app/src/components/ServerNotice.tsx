import Ionicons from '@expo/vector-icons/Ionicons';
import { StyleSheet, View } from 'react-native';

import type { ServerStatus } from '@/api/status';
import { useTheme } from '@/theme';
import { Text } from './Text';

/**
 * Shown only when something needs attention: the server is not answering, or detections are
 * waiting to be sent. An icon and a number, no sentence.
 */
export function ServerNotice({ status }: { status: ServerStatus }) {
  const { colors } = useTheme();
  const offline = status.state === 'offline';
  if (status.state === 'none' || status.state === 'checking' || (!offline && status.pending === 0)) return null;
  return (
    <View
      style={styles.row}
      accessible
      accessibilityLabel={offline ? `Server offline, ${status.pending} waiting to send` : `${status.pending} waiting to send`}
    >
      <Ionicons name={offline ? 'cloud-offline-outline' : 'cloud-upload-outline'} size={18} color={offline ? colors.danger : colors.accentText} />
      {status.pending > 0 ? (
        <Text variant="caption" tabular tone={offline ? 'danger' : 'accent'}>
          {status.pending}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({ row: { flexDirection: 'row', alignItems: 'center', gap: 6 } });
