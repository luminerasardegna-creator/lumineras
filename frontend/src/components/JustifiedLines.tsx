import React, { useState } from "react";
import { View, Text, TextStyle, StyleProp } from "react-native";

/**
 * Two (or more) lines of text made the same width: the shorter lines get extra space
 * between their letters, so the block looks "justified" like a logo lockup.
 * Lines are separated by "\n" in the text. Works on web and in the app (measures with onLayout).
 */
export default function JustifiedLines({ text, style, testID }: { text: string; style?: StyleProp<TextStyle>; testID?: string }) {
  const lines = (text || "").split("\n").map((l) => l.trim()).filter(Boolean);
  const [widths, setWidths] = useState<Record<string, number>>({});
  const key = lines.join("|");
  const measured = lines.every((l, i) => widths[`${key}#${i}`] != null);
  const target = measured ? Math.max(...lines.map((_, i) => widths[`${key}#${i}`])) : 0;

  return (
    <View testID={testID} style={{ alignSelf: "flex-start" }}>
      {lines.map((line, i) => {
        const w = widths[`${key}#${i}`];
        const gaps = Math.max(1, line.length); // letterSpacing is added after every letter, the last one too
        const spacing = measured && w != null ? Math.max(0, (target - w) / gaps) : 0;
        return (
          <View key={i}>
            {/* invisible copy at natural width, used only to measure */}
            <Text
              style={[style, { position: "absolute", opacity: 0, letterSpacing: 0 }]}
              numberOfLines={1}
              onLayout={(e) => {
                const nw = e.nativeEvent.layout.width;
                setWidths((p) => (Math.abs((p[`${key}#${i}`] ?? -1) - nw) < 0.5 ? p : { ...p, [`${key}#${i}`]: nw }));
              }}
            >
              {line}
            </Text>
            <Text style={[style, { letterSpacing: spacing }]} numberOfLines={1}>{line}</Text>
          </View>
        );
      })}
    </View>
  );
}
