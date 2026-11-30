import Ionicons from "@expo/vector-icons/Ionicons";
import { useKeepAwake } from "expo-keep-awake";
import { useEffect, useRef, useState } from "react";
import { Linking, ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useServerStatus } from "@/api/status";
import { uploadPending } from "@/api/upload";
import { Button } from "@/components/Button";
import { Card } from "@/components/Card";
import { LiveWave } from "@/components/LiveWave";
import { PressableScale } from "@/components/PressableScale";
import { ServerNotice } from "@/components/ServerNotice";
import { SettingsRow } from "@/components/SettingsRow";
import { fmtDuration, Stat } from "@/components/Stat";
import { Text } from "@/components/Text";
import { detection, type DetectionStats } from "@/detection/runner";
import {
  buildDetector,
  DEFAULT_SETTINGS,
  detectorChoices,
  loadDetectorSettings,
  presetOf,
  saveDetectorSettings,
  SENSITIVITY,
  type DetectorSettings,
} from "@/detection/settings";
import { CLASS_INFO } from "@/labeling/classes";
import * as Haptics from "@/haptics";
import { ensureLocationPermission } from "@/sensors/location";
import { ensureMotionPermission } from "@/sensors/motion";
import { MIN_TOUCH, radii, useTheme } from "@/theme";

const K_MIN = 1;
const K_MAX = 10;

/** Signal-bar icon: more bars means more sensitive. */
function Bars({ count, color }: { count: number; color: string }) {
  return (
    <View
      style={{
        flexDirection: "row",
        alignItems: "flex-end",
        gap: 3,
        height: 22,
      }}
    >
      {[1, 2, 3].map((i) => (
        <View
          key={i}
          style={{
            width: 6,
            height: 6 + i * 5,
            borderRadius: 2,
            backgroundColor: color,
            opacity: i <= count ? 1 : 0.28,
          }}
        />
      ))}
    </View>
  );
}

export default function DetectScreen() {
  useKeepAwake();
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const [stats, setStats] = useState<DetectionStats>(detection.stats());
  const [settings, setSettings] = useState<DetectorSettings>(DEFAULT_SETTINGS);
  const [advanced, setAdvanced] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsSettings, setNeedsSettings] = useState(false);
  const [hint, setHint] = useState(false);
  const hintTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const server = useServerStatus();

  useEffect(() => detection.subscribe(setStats), []);
  useEffect(() => {
    loadDetectorSettings().then(setSettings);
    return () => {
      if (hintTimer.current) clearTimeout(hintTimer.current);
    };
  }, []);

  const change = (next: DetectorSettings) => {
    setSettings(next);
    saveDetectorSettings(next);
    // A running detector switches over at once.
    if (detection.running) detection.setDetector(buildDetector(next));
  };

  const start = async () => {
    setError(null);
    const okMotion = await ensureMotionPermission();
    const okGps = await ensureLocationPermission();
    if (!okMotion || !okGps) {
      setNeedsSettings(true);
      setError(!okMotion ? "Motion access is off." : "Location access is off.");
      return;
    }
    setNeedsSettings(false);
    try {
      await detection.start(buildDetector(settings), () =>
        Haptics.notificationAsync(Haptics.NotificationFeedbackType.Warning),
      );
    } catch {
      setError("Couldn’t start. Try again.");
    }
  };

  const stop = () => {
    Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    detection.stop();
    // Sends only if a server is set and sending is on. Failures stay queued for next time.
    uploadPending().catch(() => undefined);
  };

  const last = stats.lastDetection;
  const usesThreshold =
    settings.id === "threshold" || settings.id === "threshold-speed";
  // The learned models decide for themselves, so the jolt-size tiles only apply to the threshold detectors.
  const showSensitivity = usesThreshold || settings.id === "mock";
  const preset = presetOf(settings.k);

  return (
    <ScrollView
      contentInsetAdjustmentBehavior="automatic"
      contentContainerStyle={{
        padding: 16,
        paddingBottom: insets.bottom + 24,
        gap: 16,
      }}
    >
      <Card
        style={{
          alignItems: "center",
          gap: 4,
          paddingTop: 24,
          paddingBottom: 12,
        }}
      >
        <Text
          variant="title"
          tabular
          style={{ fontSize: 64, lineHeight: 70 }}
          accessibilityLiveRegion="polite"
        >
          {stats.detections}
        </Text>
        <View style={styles.lastRow} accessibilityLiveRegion="polite">
          {last ? (
            <>
              <Ionicons
                name={CLASS_INFO[last.class].icon}
                size={20}
                color={colors.accentText}
              />
              <Text variant="caption">
                {Math.round(last.confidence * 100)}%
              </Text>
            </>
          ) : null}
        </View>
        <View style={{ alignSelf: "stretch", marginTop: 8 }}>
          <LiveWave source={() => detection.wave.values()} height={64} />
        </View>
      </Card>

      {stats.running ? (
        <Card style={styles.stats}>
          <Stat label="time" value={fmtDuration(stats.elapsedMs)} />
          <Stat
            label="Hz"
            value={stats.hz.toFixed(0)}
            tone={stats.hz >= 45 ? "accent" : "danger"}
          />
          <Stat
            label="GPS ±m"
            value={stats.gpsAccM != null ? stats.gpsAccM.toFixed(0) : "–"}
            tone={stats.gpsAccM == null ? "danger" : undefined}
          />
        </Card>
      ) : null}

      {showSensitivity ? (
        <View style={styles.tiles}>
          {SENSITIVITY.map((p) => {
            const on = preset === p.id;
            return (
              <PressableScale
                key={p.id}
                scaleTo={0.96}
                accessibilityRole="radio"
                accessibilityLabel={`${p.title} sensitivity`}
                accessibilityState={{ selected: on }}
                onPress={() => {
                  Haptics.selectionAsync();
                  change({
                    ...settings,
                    k: p.k,
                    id: settings.id === "mock" ? "threshold" : settings.id,
                  });
                }}
                style={[
                  styles.tile,
                  { backgroundColor: on ? colors.accent : colors.surface },
                ]}
              >
                <Bars
                  count={p.bars}
                  color={on ? colors.onAccent : colors.accentText}
                />
                <Text
                  variant="bodyStrong"
                  style={{ color: on ? colors.onAccent : colors.text }}
                >
                  {p.title}
                </Text>
              </PressableScale>
            );
          })}
        </View>
      ) : null}

      <Card style={{ paddingVertical: 0 }}>
        <SettingsRow
          title="Advanced"
          icon="options-outline"
          value={advanced ? "" : undefined}
          onPress={() => setAdvanced((a) => !a)}
        />
        {advanced ? (
          <View style={{ gap: 12, paddingBottom: 16 }}>
            <View style={styles.chips}>
              {detectorChoices().map((c) => {
                const on = settings.id === c.id;
                return (
                  <PressableScale
                    key={c.id}
                    scaleTo={0.95}
                    accessibilityRole="radio"
                    accessibilityState={{ selected: on }}
                    onPress={() => {
                      Haptics.selectionAsync();
                      change({ ...settings, id: c.id });
                    }}
                    style={[
                      styles.chip,
                      { backgroundColor: on ? colors.accent : colors.page },
                    ]}
                  >
                    <Text
                      variant="caption"
                      style={{
                        color: on ? colors.onAccent : colors.text,
                        fontWeight: "600",
                      }}
                    >
                      {c.title}
                    </Text>
                  </PressableScale>
                );
              })}
            </View>
            {usesThreshold ? (
              <View style={styles.stepper}>
                <Text style={{ flex: 1 }}>Threshold</Text>
                <PressableScale
                  accessibilityRole="button"
                  accessibilityLabel="Lower threshold"
                  disabled={settings.k <= K_MIN}
                  onPress={() => {
                    Haptics.selectionAsync();
                    change({
                      ...settings,
                      k: Math.max(
                        K_MIN,
                        Math.round((settings.k - 0.5) * 10) / 10,
                      ),
                    });
                  }}
                  style={[styles.step, { backgroundColor: colors.page }]}
                >
                  <Ionicons name="remove" size={20} color={colors.text} />
                </PressableScale>
                <Text
                  variant="bodyStrong"
                  tabular
                  style={{ minWidth: 76, textAlign: "center" }}
                >
                  {settings.k.toFixed(1)} m/s²
                </Text>
                <PressableScale
                  accessibilityRole="button"
                  accessibilityLabel="Raise threshold"
                  disabled={settings.k >= K_MAX}
                  onPress={() => {
                    Haptics.selectionAsync();
                    change({
                      ...settings,
                      k: Math.min(
                        K_MAX,
                        Math.round((settings.k + 0.5) * 10) / 10,
                      ),
                    });
                  }}
                  style={[styles.step, { backgroundColor: colors.page }]}
                >
                  <Ionicons name="add" size={20} color={colors.text} />
                </PressableScale>
              </View>
            ) : null}
          </View>
        ) : null}
      </Card>

      <View style={{ alignItems: "center" }}>
        <ServerNotice status={server} />
      </View>

      {error ? (
        <Text variant="caption" tone="danger">
          {error}
        </Text>
      ) : null}
      {needsSettings ? (
        <Button
          title="Open Settings"
          kind="secondary"
          onPress={() => Linking.openSettings()}
        />
      ) : null}

      {stats.running ? (
        <Button
          key="stop"
          title={hint ? "Keep holding" : "Hold to stop"}
          kind="danger"
          onPress={() => {
            setHint(true);
            if (hintTimer.current) clearTimeout(hintTimer.current);
            hintTimer.current = setTimeout(() => setHint(false), 2000);
          }}
          onLongPress={stop}
          delayLongPress={700}
          style={styles.big}
        />
      ) : (
        // A separate key from the stop button, so releasing a long press never counts as a tap on Start.
        <Button
          key="start"
          title="Start"
          haptic
          onPress={start}
          style={styles.big}
        />
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  lastRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    minHeight: 24,
  },
  stats: {
    flexDirection: "row",
    justifyContent: "space-around",
    paddingVertical: 14,
  },
  tiles: { flexDirection: "row", gap: 12 },
  tile: {
    flex: 1,
    minHeight: 92,
    borderRadius: radii.lg,
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    minHeight: MIN_TOUCH,
    justifyContent: "center",
    borderRadius: radii.pill,
    paddingHorizontal: 16,
  },
  stepper: {
    minHeight: 56,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  step: {
    width: MIN_TOUCH,
    height: MIN_TOUCH,
    borderRadius: MIN_TOUCH / 2,
    alignItems: "center",
    justifyContent: "center",
  },
  big: { minHeight: 64 },
});
