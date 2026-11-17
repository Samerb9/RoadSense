import { StyleSheet, View } from 'react-native';

import { Button } from './Button';
import { BrandMark } from './BrandMark';
import { Text } from './Text';

/** A short "No X yet" title, the brand mark, and when there is one, a single action. */
export function EmptyState({
  title,
  body,
  actionTitle,
  onAction,
}: {
  title: string;
  body?: string;
  actionTitle?: string;
  onAction?: () => void;
}) {
  return (
    <View style={styles.wrap}>
      <BrandMark size={72} style={{ opacity: 0.9 }} />
      <Text variant="heading" style={{ textAlign: 'center' }}>
        {title}
      </Text>
      {body ? (
        <Text tone="muted" style={{ textAlign: 'center' }}>
          {body}
        </Text>
      ) : null}
      {actionTitle && onAction ? <Button title={actionTitle} onPress={onAction} style={{ alignSelf: 'stretch', marginTop: 8 }} /> : null}
    </View>
  );
}

const styles = StyleSheet.create({ wrap: { alignItems: 'center', gap: 12, paddingVertical: 48, paddingHorizontal: 24 } });
