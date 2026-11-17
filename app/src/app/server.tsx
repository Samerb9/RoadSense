import { useCallback, useEffect, useState } from 'react';
import { ScrollView, Switch, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import * as Haptics from '@/haptics';

import { checkHealth } from '@/api/client';
import { DEFAULT_SERVER, loadServer, saveServer, type ServerSettings } from '@/api/config';
import { uploadPending } from '@/api/upload';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { SectionLabel } from '@/components/SectionLabel';
import { SettingsRow } from '@/components/SettingsRow';
import { Text } from '@/components/Text';
import { TextField } from '@/components/TextField';
import { pendingDetections } from '@/detection/queue';
import { useTheme } from '@/theme';

type Status = { kind: 'idle' } | { kind: 'busy' } | { kind: 'ok'; text: string } | { kind: 'error'; text: string };

export default function ServerScreen() {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const [s, setS] = useState<ServerSettings>(DEFAULT_SERVER);
  const [loaded, setLoaded] = useState(false);
  const [pending, setPending] = useState(0);
  const [status, setStatus] = useState<Status>({ kind: 'idle' });

  const refreshPending = useCallback(async () => setPending((await pendingDetections(10_000)).length), []);

  useEffect(() => {
    loadServer().then((v) => {
      setS(v);
      setLoaded(true);
    });
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refreshPending();
  }, [refreshPending]);

  const update = (next: ServerSettings) => {
    setS(next);
    saveServer(next);
  };

  const test = async () => {
    setStatus({ kind: 'busy' });
    try {
      const r = await checkHealth(s);
      setStatus(r.status === 'ok' ? { kind: 'ok', text: 'Connected' } : { kind: 'error', text: 'The server answered, but not as expected.' });
    } catch {
      setStatus({ kind: 'error', text: 'Couldn’t reach the server. Check the address and that the phone is on the same Wi-Fi.' });
    }
  };

  const sendNow = async () => {
    setStatus({ kind: 'busy' });
    const r = await uploadPending(s);
    await refreshPending();
    setStatus(r.error ? { kind: 'error', text: `Sent ${r.sent}. ${r.error}` } : { kind: 'ok', text: r.sent ? `Sent ${r.sent}` : 'Nothing to send' });
  };

  if (!loaded) return <View style={{ flex: 1 }} />;

  return (
    <ScrollView
      contentInsetAdjustmentBehavior="automatic"
      keyboardShouldPersistTaps="handled"
      contentContainerStyle={{ padding: 16, paddingBottom: insets.bottom + 24, gap: 16 }}
    >
      <Card style={{ gap: 16 }}>
        <TextField
          label="Server address"
          value={s.url}
          onChangeText={(url) => update({ ...s, url })}
          placeholder="http://192.168.1.20:8000"
          autoCapitalize="none"
          autoCorrect={false}
          keyboardType="url"
        />
        <TextField label="API key (optional)" value={s.apiKey} onChangeText={(apiKey) => update({ ...s, apiKey })} autoCapitalize="none" autoCorrect={false} secureTextEntry />
      </Card>

      <View style={{ gap: 8 }}>
        <SectionLabel>Sharing</SectionLabel>
        <Card style={{ paddingVertical: 0 }}>
          <View style={{ minHeight: 56, flexDirection: 'row', alignItems: 'center', gap: 12 }}>
            <Text style={{ flex: 1 }}>Send detections</Text>
            <View style={{ height: 56, justifyContent: 'center' }}>
              <Switch
                value={s.send}
                onValueChange={(send) => {
                  Haptics.selectionAsync();
                  update({ ...s, send });
                }}
                trackColor={{ true: colors.accent, false: colors.border }}
                ios_backgroundColor={colors.border}
                accessibilityLabel="Send detections"
              />
            </View>
          </View>
          <SettingsRow divider title="Waiting to send" value={String(pending)} />
        </Card>
        <Text variant="caption" tone="muted">
          Only the position, type and confidence of a detection are sent, never raw sensor data. Nothing is sent while this is off.
        </Text>
      </View>

      {status.kind === 'ok' || status.kind === 'error' ? (
        <Text variant="caption" tone={status.kind === 'ok' ? 'accent' : 'danger'} accessibilityLiveRegion="polite">
          {status.text}
        </Text>
      ) : null}

      <View style={{ gap: 10 }}>
        <Button title={status.kind === 'busy' ? 'Working…' : 'Test connection'} kind="secondary" onPress={test} disabled={!s.url.trim() || status.kind === 'busy'} />
        <Button title="Send now" haptic onPress={sendNow} disabled={!s.url.trim() || !s.send || pending === 0 || status.kind === 'busy'} />
      </View>
    </ScrollView>
  );
}
