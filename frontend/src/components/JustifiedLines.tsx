import React, { useState } from "react";
import { View, Text, TextStyle, StyleProp, StyleSheet } from "react-native";

/**
 * Lines of text ("\n"-separated) shown as a block of equal width, like a logo lockup:
 * - the font shrinks if the longest line doesn't fit the space available;
 * - shorter lines get extra space between letters to reach the same width.
 * Measures the natural widths off-screen (no clipping), then lays out. Web and app.
 */
export default function JustifiedLines({ text, style, testID }: { text: string; style?: StyleProp<TextStyle>; testID?: string }) {
  const lines = (text || "").split("\n").map((l) => l.trim()).filter(Boolean);
  const key = lines.join("|");
  const [nat, setNat] = useState<Record<string, number>>({});
  const [avail, setAvail] = useState(0);
  const flat = StyleSheet.flatten(style) || {};
  const baseSize = (flat.fontSize as number) || 14;
  const baseLH = (flat.lineHeight as number) || Math.round(baseSize * 1.2);

  const ws = lines.map((_, i) => nat[`${key}#${i}`]);
  const ready = avail > 0 && ws.every((w) => w != null);
  const longest = ready ? Math.max(...(ws as number[])) : 0;
  const scale = ready && longest > avail ? avail / longest : 1;
  const target = longest * scale;

  return (
    <View testID={testID} style={{ alignSelf: "stretch", minWidth: 0 }} onLayout={(e) => setAvail(Math.floor(e.nativeEvent.layout.width))}>
      {/* off-screen copies at natural size, only to measure */}
      <View style={{ position: "absolute", left: -10000, top: 0, width: 4000, opacity: 0 }} pointerEvents="none">
        {lines.map((line, i) => (
          <Text key={`m${i}`} style={[style, { letterSpacing: 0, alignSelf: "flex-start" }]}
            onLayout={(e) => {
              const w = e.nativeEvent.layout.width;
              setNat((p) => (Math.abs((p[`${key}#${i}`] ?? -1) - w) < 0.5 ? p : { ...p, [`${key}#${i}`]: w }));
            }}>
            {line}
          </Text>
        ))}
      </View>
      {lines.map((line, i) => {
        const w = (ws[i] || 0) * scale;
        const spacing = ready ? Math.max(0, (target - w) / Math.max(1, line.length)) : 0;
        return (
          <Text key={i} numberOfLines={1}
            style={[style, { fontSize: baseSize * scale, lineHeight: baseLH * scale, letterSpacing: spacing, opacity: ready ? 1 : 0 }]}>
            {line}
          </Text>
        );
      })}
    </View>
  );
}
