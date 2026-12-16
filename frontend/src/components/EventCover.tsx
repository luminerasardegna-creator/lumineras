import React from "react";
import { View, Text, StyleSheet, StyleProp, ViewStyle } from "react-native";
import { Image, ImageStyle } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";

// Colours of the cover drawn when an event has no picture of its own:
// each event gets one from its id, so cards next to each other look different.
const PALETTE = ["#7A2812", "#2E4D40", "#5B4B8A", "#3A6B8C", "#8A5A1F", "#8A3B5B", "#4E6B3A", "#6B3A2E"];

const MOOD_ICON: Record<string, string> = {
  "mood-newyear": "sparkles",
  "mood-nightlife": "musical-notes",
  "mood-food": "wine",
  "mood-wild": "leaf",
  "mood-cinema": "film",
  "mood-kids": "happy",
  "mood-culture": "library",
  "mood-tradition": "color-palette",
};

function hash(s: string): number {
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0;
  return Math.abs(h);
}

type Props = {
  uri?: string | null;
  seed: string;
  label?: string;
  moodId?: string;
  style?: StyleProp<ViewStyle | ImageStyle>;
  transition?: number;
  small?: boolean;
};

/** The event's picture, or a coloured cover with an icon and the place when there is none. */
export default function EventCover({ uri, seed, label, moodId, style, transition, small }: Props) {
  if (uri) {
    return <Image source={{ uri }} style={style as StyleProp<ImageStyle>} contentFit="cover" transition={transition} />;
  }
  const h = hash(seed || label || "lumi");
  const bg = PALETTE[h % PALETTE.length];
  const icon = (moodId && MOOD_ICON[moodId]) || "sparkles";
  return (
    <View style={[style as StyleProp<ViewStyle>, styles.box, { backgroundColor: bg }]}>
      <View style={[styles.dot, { top: "12%", left: `${10 + (h % 50)}%` }]} />
      <View style={[styles.dot, styles.dotSmall, { top: "30%", left: `${55 + (h % 30)}%` }]} />
      <View style={[styles.dot, styles.dotSmall, { top: "8%", left: `${70 - (h % 40)}%` }]} />
      <Ionicons name={icon as any} size={small ? 26 : 40} color="rgba(250,250,247,0.9)" />
      {!!label && (
        <Text style={[styles.label, small && { fontSize: 11 }]} numberOfLines={2}>{label}</Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  box: { alignItems: "center", justifyContent: "center", overflow: "hidden", paddingHorizontal: 8 },
  label: { marginTop: 6, color: "#FAFAF7", fontWeight: "700", fontSize: 14, textAlign: "center", letterSpacing: 0.3 },
  dot: { position: "absolute", width: 6, height: 6, borderRadius: 3, backgroundColor: "rgba(250,250,247,0.35)" },
  dotSmall: { width: 4, height: 4, borderRadius: 2 },
});
