import React from "react";
import { View, StyleSheet, useWindowDimensions, ViewStyle } from "react-native";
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

const TILE = 256;

// Lightweight static map preview built from the few OpenStreetMap tiles around the place (free, no API key): the place is always in the middle.
export default function OsmMapPreview({ lat, lon, zoom = 15, height = 120, borderRadius = 0, pinSize = 26, style }: Props) {
  const half = Math.min(useWindowDimensions().width, 900) / 2;
  if (lat == null || lon == null || Number.isNaN(lat) || Number.isNaN(lon)) return null;
  const { tileX, tileY, fx, fy } = tileCoords(lat, lon, zoom);
  const range = (f: number, side: number) => {
    const from = Math.floor(f - side / TILE), to = Math.floor(f + side / TILE);
    return Array.from({ length: to - from + 1 }, (_, i) => from + i);
  };
  return (
    <View style={[styles.wrap, { height, borderRadius }, style]}>
      {range(fy, height / 2).flatMap((dy) => range(fx, half).map((dx) => (
        <Image key={`${dx},${dy}`} source={{ uri: `https://tile.openstreetmap.org/${zoom}/${tileX + dx}/${tileY + dy}.png` }} transition={200}
          style={{ position: "absolute", width: TILE, height: TILE, left: "50%", top: "50%", marginLeft: (dx - fx) * TILE, marginTop: (dy - fy) * TILE }} />
      )))}
      <View
        style={[
          styles.pin,
          { left: "50%", top: "50%", transform: [{ translateX: -pinSize / 2 }, { translateY: -pinSize }] },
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
