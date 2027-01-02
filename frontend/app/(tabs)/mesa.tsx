import React, { useState, useCallback, useEffect, useMemo } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl, ScrollView, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { WebView } from "react-native-webview";
import LumiWebMap from "@/src/lumi-web-map";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font, titleFont, oswald, BORDEAUX, NIGHT, INK, LIME, LUCE, ON_DARK, monoFont, mottoFont } from "@/src/theme";
import { localeOf, ROME } from "@/src/eventTime";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { venuePicture } from "@/src/venue";
import MesaShareCard from "@/src/components/MesaShareCard";

type Mesa = {
  id: string; restaurant_name: string; restaurant_address: string;
  restaurant_lat: number; restaurant_lon: number; restaurant_image?: string | null; restaurant_kind?: string;
  datetime: string; seats_total: number; seats_taken: number;
  host_name: string; note: string; distance_km?: number;
  local_food?: boolean; sustainability_avg?: number; sustainability_count?: number;
};

const ISLAND = { lat: 40.07, lon: 8.98 };   // the middle of Sardinia
const ISLAND_KM = 300;   // from any point, the whole island

function buildMesaMapHtml(lat: number, lon: number, radiusKm: number, tables: Mesa[], placed: boolean): string {
  const markers = tables.map((m) => ({ id: m.id, lat: m.restaurant_lat, lon: m.restaurant_lon, title: m.restaurant_name }));
  return `<!DOCTYPE html><html><head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.Default.css"/>
<style>
html,body,#map{margin:0;padding:0;height:100%;width:100%;background:#E3ECDA;}
.leaflet-tile-pane{filter:saturate(.6)}
.marker-cluster div{background:#143A68!important;color:#FFF0A6!important;font:700 12px/30px LumiMono,monospace!important}
.leaflet-container{font-family:LumiMono,monospace}
.marker-cluster{background:rgba(255,240,166,.6)!important}
.pin{background:#1F5697;border-radius:50% 50% 50% 0;transform:rotate(-45deg);border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.25);width:22px;height:22px;}
.you{background:#143A68;width:16px;height:16px;border-radius:50%;border:3px solid #FFF0A6;box-shadow:0 0 0 2px #143A68,0 0 16px 8px rgba(255,240,166,.7);}
</style></head><body>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>
<script>
var map=L.map('map',{zoomControl:false}).setView([${lat},${lon}],${radiusKm >= ISLAND_KM ? 7 : radiusKm > 100 ? 8 : radiusKm > 50 ? 9 : radiusKm > 20 ? 10 : 12});
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OSM'}).addTo(map);
if(${placed})L.marker([${lat},${lon}],{icon:L.divIcon({className:'',html:'<div class="you"></div>',iconSize:[16,16],iconAnchor:[8,8]})}).addTo(map);
var cluster=L.markerClusterGroup({maxClusterRadius:45,showCoverageOnHover:false});
var data=${JSON.stringify(markers)};
data.forEach(function(m){
  var icon=L.divIcon({className:'',html:'<div class="pin"></div>',iconSize:[22,22],iconAnchor:[11,22]});
  var mk=L.marker([m.lat,m.lon],{icon:icon});
  mk.on('click',function(){window.ReactNativeWebView.postMessage(JSON.stringify({type:'select',id:m.id}));});
  cluster.addLayer(mk);
});
map.addLayer(cluster);
</script></body></html>`;
}

export default function MesaScreen() {
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [tables, setTables] = useState<Mesa[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loc, setLoc] = useState<{ lat: number; lon: number } | null>(null);   // null: we do not know where the person is
  const [radiusKm, setRadiusKm] = useState(ISLAND_KM);
  const [view, setView] = useState<"list" | "map">("list");
  const [shareMesa, setShareMesa] = useState<Mesa | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const { status } = await Location.getForegroundPermissionsAsync();
        if (status === "granted") {
          const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
          setLoc({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        }
      } catch { /* keep default */ }
    })();
  }, []);

  const load = useCallback(async () => {
    const r = await apiFetch(loc ? `/api/mesa?lat=${loc.lat}&lon=${loc.lon}&radius_km=${radiusKm}` : "/api/mesa");
    if (r.ok) setTables(await r.json());
    setLoading(false);
    setRefreshing(false);
  }, [apiFetch, loc, radiusKm]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const mapHtml = useMemo(() => buildMesaMapHtml((loc || ISLAND).lat, (loc || ISLAND).lon, radiusKm, tables, !!loc), [loc, radiusKm, tables]);
  const openTable = (id: string) => router.push({ pathname: "/mesa/[id]", params: { id } });

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="mesa-screen">
      <View style={styles.header}>
        <View style={styles.toggle} testID="mesa-view-toggle">
          <Pressable onPress={() => setView("list")} style={[styles.toggleBtn, view === "list" && styles.toggleActive]} testID="mesa-toggle-list">
            <Ionicons name="list-outline" size={15} color={view === "list" ? ON_DARK : INK} />
            <Text style={[styles.toggleText, view === "list" && styles.toggleTextActive]}>{t(lang, "view_list")}</Text>
          </Pressable>
          <Pressable onPress={() => setView("map")} style={[styles.toggleBtn, view === "map" && styles.toggleActive]} testID="mesa-toggle-map">
            <Ionicons name="map-outline" size={15} color={view === "map" ? ON_DARK : INK} />
            <Text style={[styles.toggleText, view === "map" && styles.toggleTextActive]}>{t(lang, "view_map")}</Text>
          </Pressable>
        </View>

        <View style={styles.titleBlock}>
          <Text style={styles.title} numberOfLines={1} adjustsFontSizeToFit>{t(lang, "mesa_title")}</Text>
          <Text style={styles.subtitle}>{t(lang, "mesa_subtitle")}</Text>
        </View>
      </View>

      {view === "map" && loc && (
        <View style={styles.stepperRow}>
          <Pressable
            onPress={() => setRadiusKm((v) => Math.max(50, v - 50))}
            disabled={radiusKm <= 50}
            style={[styles.stepBtn, radiusKm <= 50 && styles.stepBtnDisabled]}
            testID="mesa-radius-minus"
          >
            <Ionicons name="remove" size={22} color={radiusKm <= 50 ? colors.muted : BORDEAUX} />
          </Pressable>
          <Pressable onPress={() => setRadiusKm(ISLAND_KM)} style={styles.stepValue} testID="mesa-radius-value">
            <Ionicons name="location" size={15} color={BORDEAUX} />
            <Text style={styles.stepValueText}>{radiusKm >= ISLAND_KM ? t(lang, "home_island") : `${radiusKm} km`}</Text>
          </Pressable>
          <Pressable
            onPress={() => setRadiusKm((v) => Math.min(ISLAND_KM, v + 50))}
            disabled={radiusKm >= ISLAND_KM}
            style={[styles.stepBtn, radiusKm >= ISLAND_KM && styles.stepBtnDisabled]}
            testID="mesa-radius-plus"
          >
            <Ionicons name="add" size={22} color={radiusKm >= ISLAND_KM ? colors.muted : BORDEAUX} />
          </Pressable>
        </View>
      )}

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : view === "map" ? (
        <View style={styles.mapContainer} testID="mesa-map">
          {Platform.OS === "web" ? (
            <LumiWebMap html={mapHtml} onSelect={(id) => openTable(id)} />
          ) : (
            <WebView
              originWhitelist={["*"]}
              source={{ html: mapHtml }}
              style={{ flex: 1 }}
              javaScriptEnabled
              domStorageEnabled
              onMessage={(e) => {
                try { const msg = JSON.parse(e.nativeEvent.data); if (msg.type === "select") openTable(msg.id); } catch { /* ignore */ }
              }}
            />
          )}
        </View>
      ) : (
        <FlatList
          data={tables}
          keyExtractor={(m) => m.id}
          contentContainerStyle={{ padding: spacing.lg, paddingBottom: 120, gap: spacing.md }}
          ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          ListHeaderComponent={
            <View style={styles.introBox}>
              <Text style={styles.introText}>{t(lang, "mesa_intro_1")}</Text>
              <Text style={styles.introText}>{t(lang, "mesa_intro_2")}</Text>
              <Pressable onPress={() => router.push("/community")} style={styles.communityBtn} testID="mesa-community-btn">
                <Ionicons name="people-outline" size={18} color={BORDEAUX} />
                <Text style={[styles.introText, { flex: 1, fontFamily: font(500) }]}>{t(lang, "com_open")}</Text>
                <Ionicons name="chevron-forward" size={16} color={BORDEAUX} />
              </Pressable>
            </View>
          }
          ListEmptyComponent={
            <View style={styles.centerPad}>
              <Ionicons name="restaurant-outline" size={56} color={colors.muted} />
              <Text style={styles.emptyText}>{t(lang, "mesa_empty")}</Text>
            </View>
          }
          renderItem={({ item }) => {
            const dt = new Date(item.datetime);
            const full = item.seats_taken >= item.seats_total;
            return (
              <Pressable onPress={() => openTable(item.id)} style={styles.card} testID={`mesa-card-${item.id}`}>
                <Image source={venuePicture(item)} style={styles.cardImg} contentFit="cover" transition={150} />
                <View style={{ flex: 1 }}>
                  <Text style={styles.cardTitle} numberOfLines={1}>{item.restaurant_name}</Text>
                  <View style={styles.metaRow}>
                    <Ionicons name="calendar-outline" size={13} color={colors.onSurfaceTertiary} />
                    <Text style={styles.metaText}>{dt.toLocaleString(localeOf(lang), { weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", ...ROME })}</Text>
                  </View>
                  <View style={styles.metaRow}>
                    <Ionicons name="person-outline" size={13} color={colors.onSurfaceTertiary} />
                    <Text style={styles.metaText} numberOfLines={1}>{item.host_name}{item.distance_km != null ? ` · ${item.distance_km} km` : ""}</Text>
                  </View>
                  <View style={styles.seatsRow}>
                    <View style={[styles.seatsBadge, full && { backgroundColor: colors.surfaceTertiary }]}>
                      <Ionicons name="people-outline" size={13} color={full ? colors.muted : colors.success} />
                      <Text style={[styles.seatsText, { color: full ? colors.muted : colors.success }]}>
                        {full ? t(lang, "mesa_full") : `${item.seats_taken}/${item.seats_total} ${t(lang, "mesa_seats")}`}
                      </Text>
                    </View>
                    {item.local_food ? (
                      <View style={styles.leafBadge}><Ionicons name="leaf" size={11} color={colors.success} /><Text style={styles.leafText}>{t(lang, "mesa_local_short")}</Text></View>
                    ) : null}
                    {(item.sustainability_count || 0) > 0 ? (
                      <View style={styles.ratingBadge}><Ionicons name="star" size={11} color="#E0A93B" /><Text style={styles.ratingText}>{item.sustainability_avg} ({item.sustainability_count})</Text></View>
                    ) : null}
                  </View>
                </View>
                <View style={{ alignItems: "center", gap: spacing.sm }}>
                  <Pressable onPress={() => setShareMesa(item)} hitSlop={6} style={styles.shareIconBtn} testID={`mesa-share-${item.id}`}>
                    <Ionicons name="share-social-outline" size={16} color={colors.brandPrimary} />
                  </Pressable>
                  <Ionicons name="chevron-forward" size={18} color={colors.muted} />
                </View>
              </Pressable>
            );
          }}
        />
      )}

      <MesaShareCard mesa={shareMesa} visible={!!shareMesa} onClose={() => setShareMesa(null)} lang={lang} />

      <Pressable onPress={() => router.push(user ? "/create-mesa" : "/auth?next=/create-mesa")} style={styles.fab} testID="mesa-fab-create">
        <Ionicons name="add" size={30} color={INK} />
      </Pressable>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: NIGHT },
  header: { paddingHorizontal: spacing.lg, paddingTop: spacing.md, paddingBottom: spacing.lg, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  headerRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: spacing.md },
  titleBlock: { marginTop: spacing.md },
  toggle: { flexDirection: "row", borderWidth: 1, borderColor: INK, borderRadius: radius.pill, padding: 3, alignSelf: "flex-start" },
  toggleBtn: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 14, minHeight: 38, borderRadius: radius.pill },
  toggleActive: { backgroundColor: INK },
  toggleText: { fontFamily: monoFont(), fontSize: 13, color: INK },
  toggleTextActive: { color: ON_DARK },
  mapContainer: { flex: 1, marginHorizontal: spacing.lg, marginBottom: 112, borderRadius: radius.lg, overflow: "hidden", borderWidth: 1, borderColor: colors.border },
  cardImg: { width: 56, height: 56, borderRadius: radius.md, backgroundColor: colors.surfaceTertiary },
  title: { fontFamily: oswald(700), fontSize: 30, lineHeight: 36, color: INK },
  subtitle: { fontFamily: mottoFont(), fontSize: 16, lineHeight: 21, color: INK },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  centerPad: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: 64 },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  card: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  cardIcon: { width: 44, height: 44, borderRadius: radius.md, backgroundColor: "#FBE1E8", alignItems: "center", justifyContent: "center" },
  stepperRow: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: spacing.md },
  stepBtn: { width: 40, height: 40, borderRadius: 20, borderWidth: 1, borderColor: BORDEAUX, alignItems: "center", justifyContent: "center", backgroundColor: colors.surfaceSecondary },
  stepBtnDisabled: { borderColor: colors.border, backgroundColor: colors.surfaceTertiary },
  stepValue: { flexDirection: "row", alignItems: "center", gap: 6, minWidth: 110, height: 40, paddingHorizontal: spacing.lg, borderRadius: 20, backgroundColor: "#FBE1E8", borderWidth: 1, borderColor: BORDEAUX + "40", justifyContent: "center" },
  stepValueText: { fontFamily: oswald(600), fontSize: 17, color: BORDEAUX, letterSpacing: 0.5 },
  cardTitle: { fontFamily: oswald(600), fontSize: 17, lineHeight: 22, color: BORDEAUX },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 3 },
  metaText: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, flex: 1 },
  seatsRow: { flexDirection: "row", alignItems: "center", flexWrap: "wrap", gap: spacing.xs, marginTop: spacing.sm },
  seatsBadge: { flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: colors.success + "18", paddingHorizontal: spacing.sm, paddingVertical: 4, borderRadius: radius.pill },
  seatsText: { fontFamily: font(500), fontSize: 11 },
  leafBadge: { flexDirection: "row", alignItems: "center", gap: 3, backgroundColor: colors.success + "18", paddingHorizontal: spacing.sm, paddingVertical: 4, borderRadius: radius.pill },
  leafText: { fontFamily: font(500), fontSize: 11, color: colors.success },
  ratingBadge: { flexDirection: "row", alignItems: "center", gap: 3, backgroundColor: "#E0A93B22", paddingHorizontal: spacing.sm, paddingVertical: 4, borderRadius: radius.pill },
  ratingText: { fontFamily: font(500), fontSize: 11, color: "#A63A5E" },
  fab: { position: "absolute", right: spacing.lg, bottom: 92, width: 56, height: 56, borderRadius: 28, backgroundColor: "#E691A8", alignItems: "center", justifyContent: "center", boxShadow: "0px 0px 26px rgba(255,240,166,0.7)", elevation: 6 },
  shareIconBtn: { width: 32, height: 32, borderRadius: 16, backgroundColor: "#FBE1E8", alignItems: "center", justifyContent: "center" },
  introBox: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: BORDEAUX + "22", padding: spacing.lg, gap: spacing.sm, marginBottom: spacing.xs },
  communityBtn: { flexDirection: "row", alignItems: "center", gap: spacing.sm, minHeight: 44, marginTop: spacing.xs, paddingVertical: 6, paddingHorizontal: spacing.md, borderRadius: radius.pill, borderWidth: 1, borderColor: BORDEAUX + "55" },
  introText: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurface },
});
