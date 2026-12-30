import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { SEA, INK, titleFont } from "@/src/theme";
import type { Light } from "@/src/island/lights";

export type LumiIslandProps = {
  lights: Light[] | null;                       // null while the events are loading
  focus: { lat: number; lon: number } | null;   // the town to fly to
  replay: number;                               // +1 plays the opening again
  reset: number;                                // +1 goes back to the whole island
  label: string;
  onSelect: (key: string) => void;
  onZoomed: (zoomed: boolean) => void;
};

/** Phone builds have no canvas: the word only. The web version is LumiIsland.web.tsx. */
export default function LumiIsland({ label }: LumiIslandProps) {
  return (
    <View style={[StyleSheet.absoluteFill, { backgroundColor: SEA, alignItems: "center", justifyContent: "center" }]} accessibilityLabel={label}>
      <Text style={{ fontFamily: titleFont(), fontSize: 122, lineHeight: 139, color: INK }}>LUMI</Text>
    </View>
  );
}
