import React from "react";
import { View, StyleSheet, ViewStyle } from "react-native";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors } from "@/src/theme";

function tileCoords(lat: number, lon: number, z: number) {
  const n = Math.pow(2, z);
  const x = ((lon + 180) / 360) * n;
  const latRad = (lat * Math.PI) / 180;
  const y = ((1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2) * n;
  const tileX = Math.floor(x);
  const tileY = Math.floor(y);
  return { tileX, tileY, fx: x - tileX, fy: y - tileY };
}

type Props = {
  lat?: number | null;
  lon?: number | null;
  zoom?: number;
  height?: number;
  borderRadius?: number;
  pinSize?: number;
  style?: ViewStyle;
};

// Lightweight static map preview built from a single OpenStreetMap tile (free, no API key).
// The pin is placed at the exact fractional position of the coordinate inside the tile.
export default function OsmMapPreview({ lat, lon, zoom = 15, height = 120, borderRadius = 0, pinSize = 26, style }: Props) {
  if (lat == null || lon == null || Number.isNaN(lat) || Number.isNaN(lon)) return null;
  const { tileX, tileY, fx, fy } = tileCoords(lat, lon, zoom);
  const uri = `https://tile.openstreetmap.org/${zoom}/${tileX}/${tileY}.png`;
  return (
    <View style={[styles.wrap, { height, borderRadius }, style]}>
      <Image source={{ uri }} style={StyleSheet.absoluteFill} contentFit="cover" transition={200} />
      <View
        style={[
          styles.pin,
          { left: `${fx * 100}%`, top: `${fy * 100}%`, transform: [{ translateX: -pinSize / 2 }, { translateY: -pinSize }] },
        ]}
      >
        <Ionicons name="location" size={pinSize} color={colors.brandPrimary} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { overflow: "hidden", backgroundColor: colors.surfaceTertiary },
  pin: { position: "absolute", alignItems: "center", justifyContent: "center" },
});
