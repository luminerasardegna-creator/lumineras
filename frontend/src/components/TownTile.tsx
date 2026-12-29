import React from "react";
import { StyleSheet, View } from "react-native";
import { INK } from "@/src/theme";
import type { Light } from "@/src/island/lights";

export type TownTileProps = { name: string; lat: number; lon: number; scale?: number; lights: Light[] };

/** Phone builds: a plain tile. The web version draws the island. */
export default function TownTile(_: TownTileProps) {
  return <View style={[StyleSheet.absoluteFill, { backgroundColor: INK }]} />;
}
