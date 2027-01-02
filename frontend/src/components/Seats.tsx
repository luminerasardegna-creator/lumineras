import React from "react";
import { StyleSheet, View } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { Avatar } from "@/src/avatars";
import { BORDEAUX, LUCE, PINK } from "@/src/mesaTheme";

/** The chairs of a table, one after the other: who already sits there, then the free ones. */
export default function Seats({ people, total, size = 34, max = 8 }: { people?: { id: string; name: string; avatar?: string | null }[]; total: number; size?: number; max?: number }) {
  const here = (people || []).slice(0, max), round = { width: size, height: size, borderRadius: size / 2, marginLeft: -size * 0.16 };
  const free = Math.max(0, Math.min(total, max) - here.length);
  return (
    <View style={[styles.row, { paddingLeft: size * 0.16 }]} accessible={false} importantForAccessibility="no-hide-descendants" aria-hidden>
      {here.map((p) => (
        <View key={p.id} style={[styles.seat, round]}>
          {p.name ? <Avatar avatar={p.avatar} name={p.name} size={size - 4} /> : <View style={[styles.who, { width: size - 4, height: size - 4, borderRadius: size / 2 }]}><Ionicons name="person" size={size * 0.48} color={BORDEAUX} /></View>}
        </View>
      ))}
      {Array.from({ length: free }, (_, i) => <View key={i} style={[styles.seat, styles.free, round]} />)}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", flexShrink: 1 },
  seat: { alignItems: "center", justifyContent: "center", backgroundColor: "#FFFFFF" },
  who: { alignItems: "center", justifyContent: "center", backgroundColor: LUCE },
  free: { borderWidth: 2, borderStyle: "dashed", borderColor: "#E58CA4", backgroundColor: PINK },
});
