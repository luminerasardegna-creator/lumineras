import React from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, Linking } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { Ionicons, MaterialCommunityIcons } from "@expo/vector-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN } from "@/src/theme";
import { t } from "@/src/i18n";
import { useAuth } from "@/src/auth";

const KIND_LABEL: Record<string, string> = {
  beach: "Spiaggia", cove: "Caletta", viewpoint: "Punto panoramico",
  restaurant: "Ristorante", museum: "Museo", attraction: "Attrazione",
};

export default function PoiScreen() {
  const router = useRouter();
  const { lang } = useAuth();
  const p = useLocalSearchParams<{
    name: string; kind: string; description: string; source_name: string;
    source_url: string; distance_km: string; image_url: string; lat: string; lon: string;
  }>();

  const isMuseum = p.kind === "museum";
  const icon = p.kind === "beach" ? "umbrella" : p.kind === "viewpoint" ? "telescope" : p.kind === "restaurant" ? "restaurant" : "location";
  const kindLabel = KIND_LABEL[p.kind as string] || p.kind;

  const KindIcon = ({ size, color }: { size: number; color: string }) =>
    isMuseum ? <MaterialCommunityIcons name="bank" size={size} color={color} /> : <Ionicons name={icon as any} size={size} color={color} />;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="poi-screen">
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.iconBtn} testID="poi-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.headerTitle} numberOfLines={1}>{kindLabel}</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView contentContainerStyle={styles.scroll}>
        {p.image_url ? (
          <Image source={{ uri: p.image_url }} style={styles.hero} contentFit="cover" />
        ) : (
          <View style={[styles.hero, styles.heroPlaceholder]}>
            <KindIcon size={54} color={colors.brandPrimary} />
          </View>
        )}

        <View style={styles.kindBadge}><KindIcon size={12} color="#fff" /><Text style={styles.kindText}>{kindLabel}</Text></View>
        <Text style={styles.title}>{p.name}</Text>
        {p.distance_km ? (
          <View style={styles.metaRow}>
            <Ionicons name="navigate-outline" size={14} color={colors.onSurfaceTertiary} />
            <Text style={styles.metaText}>{Number(p.distance_km).toFixed(1)} km</Text>
          </View>
        ) : null}

        {p.description ? <Text style={styles.desc}>{p.description}</Text> : null}

        {p.source_url ? (
          <Pressable onPress={() => Linking.openURL(String(p.source_url))} style={styles.primaryBtn} testID="poi-official-site">
            <Ionicons name="open-outline" size={18} color={colors.onBrandPrimary} />
            <Text style={styles.primaryText}>{t(lang, "poi_official_site")}{p.source_name ? ` · ${p.source_name}` : ""}</Text>
          </Pressable>
        ) : null}

        {p.lat && p.lon ? (
          <Pressable onPress={() => Linking.openURL(`https://www.openstreetmap.org/?mlat=${p.lat}&mlon=${p.lon}#map=16/${p.lat}/${p.lon}`)} style={styles.secondaryBtn} testID="poi-open-map">
            <Ionicons name="map-outline" size={18} color={BRAND_GREEN} />
            <Text style={styles.secondaryText}>{t(lang, "poi_open_map")}</Text>
          </Pressable>
        ) : null}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  iconBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  headerTitle: { fontFamily: titleFont(700), fontSize: 18, color: BRAND_GREEN, flex: 1, textAlign: "center" },
  scroll: { padding: spacing.lg, paddingBottom: 60 },
  hero: { width: "100%", height: 200, borderRadius: radius.lg, backgroundColor: colors.surfaceTertiary },
  heroPlaceholder: { alignItems: "center", justifyContent: "center", backgroundColor: colors.brandPrimary + "18" },
  kindBadge: { flexDirection: "row", alignItems: "center", gap: 4, alignSelf: "flex-start", backgroundColor: BRAND_GREEN, paddingHorizontal: spacing.sm, paddingVertical: 4, borderRadius: radius.pill, marginTop: spacing.md },
  kindText: { fontFamily: font(500), fontSize: 11, color: "#fff", textTransform: "uppercase" },
  title: { fontFamily: titleFont(700), fontSize: 24, color: colors.onSurface, marginTop: spacing.sm },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 5, marginTop: spacing.xs },
  metaText: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary },
  desc: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurfaceSecondary, marginTop: spacing.md },
  primaryBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, marginTop: spacing.xl },
  primaryText: { fontFamily: font(600), fontSize: 15, color: colors.onBrandPrimary },
  secondaryBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, borderRadius: radius.pill, paddingVertical: 14, marginTop: spacing.md, borderWidth: 1, borderColor: BRAND_GREEN },
  secondaryText: { fontFamily: font(600), fontSize: 15, color: BRAND_GREEN },
});
