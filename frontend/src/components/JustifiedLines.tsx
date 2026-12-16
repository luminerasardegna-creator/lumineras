import React, { useState } from "react";
import { View, Text, TextStyle, StyleProp, StyleSheet, Platform } from "react-native";

/**
 * Lines of text ("\n"-separated) shown as a block of equal width, like a logo lockup:
 * - the font shrinks if the longest line doesn't fit the space available;
 * - shorter lines get extra space between letters to reach the same width.
 * On the web the widths are measured with a canvas (exact, no layout round-trip);
 * in the native app with an off-screen copy.
 */
let _canvas: any = null;
function measureWeb(text: string, family: string, size: number): number | null {
  try {
    if (typeof document === "undefined") return null;
    _canvas = _canvas || document.createElement("canvas");
    const ctx = _canvas.getContext("2d");
    ctx.font = `${size}px "${family}"`;
    return ctx.measureText(text).width;
  } catch {
    return null;
  }
}

export default function JustifiedLines({ text, style, testID }: { text: string; style?: StyleProp<TextStyle>; testID?: string }) {
  const lines = (text || "").split("\n").map((l) => l.trim()).filter(Boolean);
  const key = lines.join("|");
  const [nat, setNat] = useState<Record<string, number>>({});
  const [avail, setAvail] = useState(0);
  const flat = StyleSheet.flatten(style) || {};
  const baseSize = (flat.fontSize as number) || 14;
  const baseLH = (flat.lineHeight as number) || Math.round(baseSize * 1.2);
  const family = (flat.fontFamily as string) || "sans-serif";

  const ws = lines.map((l, i) => (Platform.OS === "web" ? measureWeb(l, family, baseSize) : null) ?? nat[`${key}#${i}`]);
  const ready = avail > 0 && ws.every((w) => w != null);
  const longest = ready ? Math.max(...(ws as number[])) : 0;
  const scale = ready && longest > avail - 2 ? (avail - 2) / longest : 1;
  const target = longest * scale;

  return (
    <View testID={testID} style={{ alignSelf: "stretch", minWidth: 0, overflow: "hidden" }} onLayout={(e) => setAvail(Math.floor(e.nativeEvent.layout.width))}>
      {Platform.OS !== "web" && (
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
      )}
      {lines.map((line, i) => {
        const w = ((ws[i] as number) || 0) * scale;
        // letterSpacing is added after every letter (the last one too)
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
