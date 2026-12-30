import React, { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import MaterialCommunityIcons from "@react-native-vector-icons/material-design-icons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, INK, LIME, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Poi = {
  id: string; name: string; kind: string; description?: string;
  latitude: number; longitude: number; source_name?: string; source_url?: string; distance_km?: number; image_url?: string | null;
};

const DEFAULT_LOC = { lat: 40.5580, lon: 8.3180 };

export default function MuseumsScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [items, setItems] = useState<Poi[]>([]);
  const [loading, setLoading] = useState(true);
  const [city, setCity] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    const cq = city ? `&city=${encodeURIComponent(city)}` : "";
    const r = await apiFetch(`/api/pois?kind=museum&lat=${DEFAULT_LOC.lat}&lon=${DEFAULT_LOC.lon}${cq}`);
    if (r.ok) setItems(await r.json());
    setLoading(false);
  }, [apiFetch, city]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="museums-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="museums-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.headerTitle}>{t(lang, "museums_title")}</Text>
        <View style={{ width: 40 }} />
      </View>
      <Text style={styles.subtitle}>{t(lang, "museums_subtitle")}</Text>

      <View style={styles.cityRow}>
        {[null, "Cagliari", "Sassari", "Nuoro", "Oristano", "Olbia", "Pula", "Porto Torres"].map((c) => {
          const active = city === c;
          return (
            <Pressable key={c ?? "all"} onPress={() => setCity(c)} style={[styles.cityChip, active && styles.cityChipActive]} testID={`mcity-${c ?? "all"}`}>
              <Text style={[styles.cityText, active && styles.cityTextActive]}>{c ?? t(lang, "city_all")}</Text>
            </Pressable>
          );
        })}
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <ScrollView contentContainerStyle={styles.scroll}>
          {items.map((p) => (
            <Pressable
              key={p.id}
              onPress={() => router.push({ pathname: "/poi/[id]", params: { id: p.id, name: p.name, kind: p.kind, description: p.description || "", source_name: p.source_name || "", source_url: p.source_url || "", distance_km: p.distance_km != null ? String(p.distance_km) : "", image_url: p.image_url || "", lat: String(p.latitude), lon: String(p.longitude) } })}
              style={styles.card}
              testID={`museum-${p.id}`}
            >
              {p.image_url ? (
                <Image source={{ uri: p.image_url }} style={styles.cardThumb} contentFit="cover" />
              ) : (
                <View style={styles.cardIcon}><MaterialCommunityIcons name="bank" size={22} color={BRAND_GREEN} /></View>
              )}
              <View style={{ flex: 1 }}>
                <Text style={styles.cardTitle} numberOfLines={2}>{p.name}</Text>
                {p.description ? <Text style={styles.cardDesc} numberOfLines={2}>{p.description}</Text> : null}
              </View>
              <Ionicons name="chevron-forward" size={18} color={colors.muted} />
            </Pressable>
          ))}
          <View style={{ height: 40 }} />
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  headerTitle: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  subtitle: { fontFamily: mottoFont(), fontSize: 14, color: colors.onSurfaceTertiary, paddingHorizontal: spacing.lg, marginTop: spacing.md, marginBottom: spacing.sm },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  scroll: { paddingHorizontal: spacing.lg, paddingBottom: 40 },
  card: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.md, marginBottom: spacing.sm },
  cardIcon: { width: 44, height: 44, borderRadius: radius.md, backgroundColor: BRAND_GREEN + "18", alignItems: "center", justifyContent: "center" },
  cardThumb: { width: 56, height: 56, borderRadius: radius.md, backgroundColor: colors.surfaceTertiary },
  cityRow: { flexDirection: "row", flexWrap: "wrap", paddingHorizontal: spacing.lg, gap: spacing.xs, paddingBottom: spacing.sm },
  cityChip: { paddingHorizontal: spacing.md, height: 30, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary, alignItems: "center", justifyContent: "center", marginRight: spacing.xs },
  cityChipActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  cityText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  cityTextActive: { color: colors.onSurfaceInverse },
  cardTitle: { fontFamily: font(600), fontSize: 15, color: colors.onSurface },
  cardDesc: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 3 },
});
