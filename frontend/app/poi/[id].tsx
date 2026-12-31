import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable } from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import MaterialCommunityIcons from "@react-native-vector-icons/material-design-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, LIME } from "@/src/theme";
import { t } from "@/src/i18n";
import { useAuth } from "@/src/auth";
import OsmMapPreview from "@/src/components/OsmMapPreview";

const KIND_LABEL: Record<string, string> = {
  beach: "Spiaggia", cove: "Caletta", viewpoint: "Punto panoramico",
  restaurant: "Ristorante", museum: "Museo", attraction: "Attrazione",
};

// audience suggestions per place kind
const REC_FOR: Record<string, string[]> = {
  museum: ["adults", "children", "schools", "teachers", "families"],
  beach: ["adults", "children", "families"],
  cove: ["adults", "children", "families"],
  viewpoint: ["adults", "families"],
  restaurant: ["adults", "families"],
};
const REC_ICON: Record<string, string> = {
  adults: "person-outline", children: "happy-outline", schools: "school-outline",
  teachers: "book-outline", families: "people-outline",
};
const WEATHER_ICON: Record<string, string> = {
  clear: "sunny", mainly_clear: "partly-sunny", partly_cloudy: "partly-sunny",
  overcast: "cloud", fog: "cloud", drizzle: "rainy", rain: "rainy",
  snow: "snow", showers: "rainy", thunderstorm: "thunderstorm", unknown: "cloud-outline",
};

export default function PoiScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const p = useLocalSearchParams<{
    name: string; kind: string; description: string; source_name: string;
    source_url: string; distance_km: string; image_url: string; lat: string; lon: string;
  }>();

  const [weather, setWeather] = useState<{ temperature: number | null; condition: string } | null>(null);
  const lat = p.lat ? Number(p.lat) : NaN;
  const lon = p.lon ? Number(p.lon) : NaN;

  useEffect(() => {
    if (Number.isNaN(lat) || Number.isNaN(lon)) return;
    (async () => {
      try {
        const r = await apiFetch(`/api/weather?lat=${lat}&lon=${lon}`);
        if (r.ok) setWeather(await r.json());
      } catch { /* silent */ }
    })();
  }, [lat, lon, apiFetch]);

  const isMuseum = p.kind === "museum";
  const icon = p.kind === "beach" ? "umbrella" : p.kind === "viewpoint" ? "telescope" : p.kind === "restaurant" ? "restaurant" : "location";
  const kindLabel = KIND_LABEL[p.kind as string] || p.kind;
  const audiences = REC_FOR[p.kind as string] || ["adults", "children", "schools", "teachers", "families"];

  const KindIcon = ({ size, color }: { size: number; color: string }) =>
    isMuseum ? <MaterialCommunityIcons name="bank" size={size} color={color} /> : <Ionicons name={icon as any} size={size} color={color} />;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="poi-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="poi-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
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

        {!Number.isNaN(lat) && !Number.isNaN(lon) ? (
          <View style={styles.section} testID="poi-map-section">
            <View style={styles.sectionHead}>
              <Ionicons name="map-outline" size={16} color={BRAND_GREEN} />
              <Text style={styles.sectionTitle}>{t(lang, "poi_location")}{p.distance_km ? ` · ${Number(p.distance_km).toFixed(1)} km` : ""}</Text>
            </View>
            <OsmMapPreview lat={lat} lon={lon} zoom={14} height={150} borderRadius={radius.md} />
          </View>
        ) : null}

        <View style={styles.section} testID="poi-weather-section">
          <View style={styles.sectionHead}>
            <Ionicons name="partly-sunny-outline" size={16} color={BRAND_GREEN} />
            <Text style={styles.sectionTitle}>{t(lang, "poi_weather")}</Text>
          </View>
          <View style={styles.weatherCard}>
            <Ionicons name={(WEATHER_ICON[weather?.condition || "unknown"] || "cloud-outline") as any} size={34} color={colors.warning} />
            <View style={{ flex: 1 }}>
              <Text style={styles.weatherTemp}>{weather?.temperature != null ? `${Math.round(weather.temperature)}°C` : "—"}</Text>
              <Text style={styles.weatherCond}>{t(lang, `weather_${weather?.condition || "unknown"}`)}</Text>
            </View>
          </View>
        </View>

        <View style={styles.section} testID="poi-recommended-section">
          <View style={styles.sectionHead}>
            <Ionicons name="heart-outline" size={16} color={BRAND_GREEN} />
            <Text style={styles.sectionTitle}>{t(lang, "poi_recommended")}</Text>
          </View>
          <View style={styles.recWrap}>
            {audiences.map((a) => (
              <View key={a} style={styles.recChip} testID={`poi-rec-${a}`}>
                <Ionicons name={(REC_ICON[a] || "person-outline") as any} size={15} color={BRAND_GREEN} />
                <Text style={styles.recText}>{t(lang, `rec_${a}`)}</Text>
              </View>
            ))}
          </View>
        </View>

        {p.source_url ? (
          <Pressable onPress={() => openOut(String(p.source_url))} style={styles.primaryBtn} testID="poi-official-site">
            <Ionicons name="open-outline" size={18} color={colors.onBrandPrimary} />
            <Text style={styles.primaryText}>{t(lang, "poi_official_site")}{p.source_name ? ` · ${p.source_name}` : ""}</Text>
          </Pressable>
        ) : null}

        {p.lat && p.lon ? (
          <Pressable onPress={() => openOut(`https://www.openstreetmap.org/?mlat=${p.lat}&mlon=${p.lon}#map=16/${p.lat}/${p.lon}`)} style={styles.secondaryBtn} testID="poi-open-map">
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
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  headerTitle: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK, textAlign: "center" },
  scroll: { padding: spacing.lg, paddingBottom: 60 },
  hero: { width: "100%", height: 200, borderRadius: radius.lg, backgroundColor: colors.surfaceTertiary },
  heroPlaceholder: { alignItems: "center", justifyContent: "center", backgroundColor: "#FBE1E8" },
  kindBadge: { flexDirection: "row", alignItems: "center", gap: 4, alignSelf: "flex-start", backgroundColor: BRAND_GREEN, paddingHorizontal: spacing.sm, paddingVertical: 4, borderRadius: radius.pill, marginTop: spacing.md },
  kindText: { fontFamily: font(500), fontSize: 11, color: "#fff", textTransform: "uppercase" },
  title: { fontFamily: titleFont(700), fontSize: 21, color: TITLE, marginTop: spacing.sm },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 5, marginTop: spacing.xs },
  metaText: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary },
  desc: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurfaceSecondary, marginTop: spacing.md },
  section: { marginTop: spacing.xl },
  sectionHead: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: spacing.sm },
  sectionTitle: { fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  weatherCard: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  weatherTemp: { fontFamily: titleFont(700), fontSize: 19, color: TITLE },
  weatherCond: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: 2 },
  recWrap: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  recChip: { flexDirection: "row", alignItems: "center", gap: 5, backgroundColor: "#E9F0E2", borderWidth: 1, borderColor: colors.brandPrimary, borderRadius: radius.pill, paddingHorizontal: spacing.md, paddingVertical: 7 },
  recText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  primaryBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, marginTop: spacing.xl },
  primaryText: { fontFamily: font(600), fontSize: 15, color: colors.onBrandPrimary },
  secondaryBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, borderRadius: radius.pill, paddingVertical: 14, marginTop: spacing.md, borderWidth: 1, borderColor: BRAND_GREEN },
  secondaryText: { fontFamily: font(600), fontSize: 15, color: BRAND_GREEN },
});
