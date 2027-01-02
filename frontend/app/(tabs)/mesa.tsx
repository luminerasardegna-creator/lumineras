import React, { useState, useCallback, useEffect, useMemo } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl, Platform, useWindowDimensions } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { WebView } from "react-native-webview";
import LumiWebMap from "@/src/lumi-web-map";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect, type Href } from "expo-router";
import * as Location from "expo-location";
import { spacing, radius } from "@/src/theme";
import { colors, font, oswald, monoFont, mottoFont, BORDEAUX, FUCHSIA, INK, LEMON, MESA_TONE, ON_GREEN, SOFT } from "@/src/mesaTheme";
import Segno, { type SegnoName } from "@/src/components/Segno";
import { localeOf, ROME, romeDay, upFirst } from "@/src/eventTime";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { MESA_HERO, tableArt, themeArt } from "@/src/venue";
import MesaShareCard from "@/src/components/MesaShareCard";
import { openOut } from "@/src/open-out";
import Seats from "@/src/components/Seats";
import DropMenu from "@/src/components/DropMenu";
import { ARTICLES, MESA_PAGE, THEMES, langNames, seatsText, tableName, themeName } from "@/src/tavoli";

type Mesa = {
  id: string; restaurant_name: string; restaurant_address: string;
  restaurant_lat: number; restaurant_lon: number; restaurant_image?: string | null; restaurant_kind?: string;
  datetime: string; seats_total: number; seats_taken: number;
  host_name: string; note: string; distance_km?: number;
  local_food?: boolean; sustainability_avg?: number; sustainability_count?: number;
  attendees?: { id: string; name: string; avatar?: string | null }[];
  title?: string; theme?: string; languages?: string[]; booked?: boolean; event_title?: string;
};

const WHENS = ["any", "today", "week", "weekend"] as const;
type WhenKey = (typeof WHENS)[number];

/** Is the table in that part of the calendar? Days are the Italian ones. */
function inWhen(iso: string, w: WhenKey): boolean {
  if (w === "any") return true;
  const today = romeDay(new Date()), day = romeDay(iso);
  const ahead = Math.round((Date.parse(day) - Date.parse(today)) / 86400000);
  if (w === "today") return ahead === 0;
  if (w === "week") return ahead >= 0 && ahead <= 7;
  const now = new Date(today).getUTCDay();            // 0 = Sunday
  const sunday = now === 0 ? 0 : 7 - now;             // days to the end of this weekend
  return ahead <= sunday && ahead >= sunday - 2;      // Friday, Saturday, Sunday
}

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
.marker-cluster div{background:#0E4B3D!important;color:#FFD23F!important;font:700 12px/30px LumiMono,monospace!important}
.leaflet-container{font-family:LumiMono,monospace}
.marker-cluster{background:rgba(255,210,63,.6)!important}
.pin{background:#0E4B3D;border-radius:50% 50% 50% 0;transform:rotate(-45deg);border:2px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.25);width:22px;height:22px;}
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
  const { width } = useWindowDimensions();
  const wide = width >= 820, columns = width >= 1180 ? 3 : width >= 700 ? 2 : 1;
  const [away, setAway] = useState(false);   // scrolled past the header: the round button takes the place of the big one
  const { lang, apiFetch, user } = useAuth();
  const [tables, setTables] = useState<Mesa[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loc, setLoc] = useState<{ lat: number; lon: number } | null>(null);   // null: we do not know where the person is
  const [radiusKm, setRadiusKm] = useState(ISLAND_KM);
  const [view, setView] = useState<"list" | "map">("list");
  const [when, setWhen] = useState<WhenKey>("any");
  const [theme, setTheme] = useState("");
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

  const shown = useMemo(() => tables.filter((m) => inWhen(m.datetime, when) && (!theme || m.theme === theme)), [tables, when, theme]);
  const mapHtml = useMemo(() => buildMesaMapHtml((loc || ISLAND).lat, (loc || ISLAND).lon, radiusKm, shown, !!loc), [loc, radiusKm, shown]);
  const createTable = (key = "") => {
    const page = key ? `/create-mesa?theme=${key}` : "/create-mesa";
    router.push((user ? page : `/auth?next=${encodeURIComponent(page)}`) as Href);
  };
  const openTable = (id: string) => router.push({ pathname: "/mesa/[id]", params: { id } });

  // how it works: on top while there is nothing to choose from, under the tables otherwise
  const intro = (
    <View style={styles.introBox}>
      <Text style={styles.introText}>{t(lang, "mesa_intro_1")}</Text>
      {(["sedia", "voci", "brindisi"] as const).map((icon, i) => (
        <View key={icon} style={styles.step}>
          <View style={styles.stepNum}><Segno name={icon} size={30} color={INK} /></View>
          <Text style={[styles.introText, { flex: 1 }]}>{t(lang, `mesa_how_${i + 1}`)}</Text>
        </View>
      ))}
      <Text style={[styles.introText, styles.free]}>{t(lang, "mesa_free")}</Text>
      <Pressable onPress={() => router.push("/community")} style={styles.communityBtn} testID="mesa-community-btn">
        <Ionicons name="people-outline" size={18} color={BORDEAUX} />
        <Text style={[styles.introText, { flex: 1, fontFamily: font(500) }]}>{t(lang, "com_open")}</Text>
        <Ionicons name="chevron-forward" size={16} color={BORDEAUX} />
      </Pressable>
    </View>
  );

  // the articles of the site: the titles are what one reads
  const articles = lang === "it" && (
    <View style={styles.readBox} testID="mesa-articles">
      <Text style={styles.ideasTitle}>Da leggere prima di sedersi</Text>
      <View style={styles.reads}>
        {ARTICLES.map((a) => (
          <Pressable key={a.url} onPress={() => openOut(a.url)} style={[styles.read, wide && { flexBasis: "45%" }]} accessibilityRole="link">
            <Image source={themeArt(a.art)} style={styles.readArt} contentFit="cover" />
            <Text style={styles.readTitle}>{a.title}</Text>
          </Pressable>
        ))}
      </View>
      <Pressable onPress={() => openOut(MESA_PAGE)} style={styles.communityBtn} accessibilityRole="link" testID="mesa-page-link">
        <Text style={[styles.introText, { flex: 1, fontFamily: font(500) }]}>Come funziona Sa Mesa</Text>
        <Ionicons name="open-outline" size={17} color={BORDEAUX} />
      </Pressable>
    </View>
  );

  const words = (
    <View style={[styles.words, wide && styles.wordsWide]}>
      <Text style={[styles.title, wide && { fontSize: 88, lineHeight: 94 }]}>{t(lang, "mesa_title")}</Text>
      <Text style={styles.subtitle}>{t(lang, "mesa_subtitle")}</Text>
      <Pressable onPress={() => createTable()} style={styles.bigBtn} accessibilityRole="button" testID="mesa-create-big">
        <Ionicons name="add" size={22} color={INK} /><Text style={styles.bigBtnText}>{t(lang, "mesa_create")}</Text>
      </Pressable>
    </View>
  );
  // people at the table, the name on the tablecloth; on the map only the controls stay
  const top = (
    <View>
      {view === "list" && (
        <View style={[styles.header, wide && { flexDirection: "row-reverse" }]}>
          <Image source={MESA_HERO} style={wide ? styles.heroWide : styles.hero} contentFit="cover" />
          {words}
        </View>
      )}
      <View style={styles.controls}>
        <View style={styles.toggle} testID="mesa-view-toggle">
          <Pressable onPress={() => setView("list")} style={[styles.toggleBtn, view === "list" && styles.toggleActive]} testID="mesa-toggle-list">
            <Ionicons name="list-outline" size={15} color={view === "list" ? "#FFFFFF" : INK} />
            <Text style={[styles.toggleText, view === "list" && styles.toggleTextActive]}>{t(lang, "view_list")}</Text>
          </Pressable>
          <Pressable onPress={() => setView("map")} style={[styles.toggleBtn, view === "map" && styles.toggleActive]} testID="mesa-toggle-map">
            <Ionicons name="map-outline" size={15} color={view === "map" ? "#FFFFFF" : INK} />
            <Text style={[styles.toggleText, view === "map" && styles.toggleTextActive]}>{t(lang, "view_map")}</Text>
          </Pressable>
        </View>
        {tables.length > 0 && (
          <View style={styles.filters}>
            <DropMenu tone={MESA_TONE} label={t(lang, when === "any" ? "mesa_when_all" : `mesa_when_${when}`)} lit={when !== "any"} style={styles.filter} testID="mesa-when"
              items={WHENS.map((k) => ({ key: k, label: t(lang, `mesa_when_${k}`), on: when === k }))} onPick={(k) => setWhen(k as WhenKey)} />
            <DropMenu tone={MESA_TONE} label={theme ? themeName(lang, theme) : t(lang, "mesa_theme")} lit={!!theme} style={styles.filter} testID="mesa-theme"
              items={[{ key: "", label: t(lang, "mesa_theme_any"), on: !theme }, ...THEMES.map((x) => ({ key: x.key, label: themeName(lang, x.key), on: theme === x.key, n: tables.filter((m) => m.theme === x.key).length }))]} onPick={setTheme} />
          </View>
        )}
      </View>
    </View>
  );

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="mesa-screen">
      {view === "map" && top}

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
          data={shown}
          keyExtractor={(m) => m.id}
          key={`c${columns}`}
          numColumns={columns}
          columnWrapperStyle={columns > 1 ? styles.line : undefined}
          contentContainerStyle={{ paddingBottom: 120, gap: spacing.lg }}
          onScroll={(e) => setAway(e.nativeEvent.contentOffset.y > 340)}
          scrollEventThrottle={100}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          ListHeaderComponent={top}
          ListFooterComponent={<View style={{ gap: spacing.lg }}>{articles}{intro}</View>}
          ListEmptyComponent={
            tables.length > 0 ? (
              <View style={styles.centerPad}>
                <Text style={styles.emptyText}>{t(lang, "mesa_empty_filter")}</Text>
                <Pressable onPress={() => { setWhen("any"); setTheme(""); }} style={styles.communityBtn} testID="mesa-clear-filters">
                  <Text style={[styles.introText, { fontFamily: font(500) }]}>{t(lang, "mesa_clear")}</Text>
                </Pressable>
              </View>
            ) : (
              <View style={styles.ideasBox} testID="mesa-ideas">
                <Text style={styles.ideasTitle}>{t(lang, "mesa_empty")}</Text>
                <View style={styles.ideas}>
                  {THEMES.map((x) => (
                    <Pressable key={x.key} onPress={() => createTable(x.key)} style={[styles.idea, { flexBasis: wide ? "22%" : "45%" }]} accessibilityRole="button" testID={`mesa-idea-${x.key}`}>
                      <Image source={themeArt(x.key)} style={styles.ideaArt} contentFit="cover" />
                      <Text style={styles.ideaText}>{themeName(lang, x.key)}</Text>
                    </Pressable>
                  ))}
                </View>
              </View>
            )
          }
          renderItem={({ item }) => {
            const dt = new Date(item.datetime);
            const full = item.seats_taken >= item.seats_total;
            const name = tableName(lang, item), langs = langNames(item.languages), loca = localeOf(lang);
            const soon = inWhen(item.datetime, "today");
            return (
              <Pressable onPress={() => openTable(item.id)} style={[styles.card, columns === 1 && { marginHorizontal: spacing.lg }]} testID={`mesa-card-${item.id}`}>
                <View>
                  <Image source={tableArt(item)} style={styles.cardImg} contentFit="cover" transition={150} />
                  <View style={[styles.day, soon && { backgroundColor: LEMON }]}>
                    <Text style={styles.dayText}>{soon ? t(lang, "mesa_when_today") : upFirst(dt.toLocaleDateString(loca, { weekday: "short", day: "numeric", month: "short", ...ROME }))} · {dt.toLocaleTimeString(loca, { hour: "2-digit", minute: "2-digit", ...ROME })}</Text>
                  </View>
                  <Pressable onPress={() => setShareMesa(item)} hitSlop={6} style={styles.shareIconBtn} accessibilityRole="button" accessibilityLabel={t(lang, "mesa_share")} testID={`mesa-share-${item.id}`}>
                    <Ionicons name="share-social" size={18} color={BORDEAUX} />
                  </Pressable>
                </View>
                <View style={styles.cardBody}>
                  <Text style={styles.cardTitle} numberOfLines={2}>{name}</Text>
                  {name !== item.restaurant_name && <Meta icon="luogo" text={`${item.restaurant_name}${item.distance_km != null ? ` · ${item.distance_km} km` : ""}`} />}
                  {!!item.event_title && <Meta icon="biglietto" text={`${t(lang, "mesa_around")}: ${item.event_title}`} />}
                  <Meta icon="persona" text={`${t(lang, "mesa_host")}: ${item.host_name}`} />
                  {!!langs && <Meta icon="voci" text={langs} />}
                  {(item.booked || item.local_food || (item.sustainability_count || 0) > 0) && (
                    <View style={styles.seatsRow}>
                      {item.booked ? <View style={styles.leafBadge}><Ionicons name="checkmark-circle" size={14} color={colors.success} /><Text style={styles.leafText}>{t(lang, "mesa_booked")}</Text></View> : null}
                      {item.local_food ? <View style={styles.leafBadge}><Ionicons name="leaf" size={13} color={colors.success} /><Text style={styles.leafText}>{t(lang, "mesa_local_short")}</Text></View> : null}
                      {(item.sustainability_count || 0) > 0 ? <View style={styles.ratingBadge}><Ionicons name="star" size={13} color="#B87400" /><Text style={styles.ratingText}>{item.sustainability_avg} ({item.sustainability_count})</Text></View> : null}
                    </View>
                  )}
                  <View style={styles.chairs}>
                    <Seats people={item.attendees} total={item.seats_total} max={6} />
                    <Text style={[styles.left, full && { color: colors.muted }]}>{seatsText(lang, item)}</Text>
                  </View>
                </View>
              </Pressable>
            );
          }}
        />
      )}

      <MesaShareCard mesa={shareMesa} visible={!!shareMesa} onClose={() => setShareMesa(null)} lang={lang} />

      {(away || view === "map") && (
        <Pressable onPress={() => createTable()} accessibilityRole="button" accessibilityLabel={t(lang, "mesa_create")} style={styles.fab} testID="mesa-fab-create">
          <Ionicons name="add" size={32} color={INK} />
        </Pressable>
      )}
    </SafeAreaView>
  );
}

const Meta = ({ icon, text }: { icon: SegnoName; text: string }) => (
  <View style={styles.metaRow}>
    <Segno name={icon} size={19} />
    <Text style={styles.metaText} numberOfLines={1}>{text}</Text>
  </View>
);

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { backgroundColor: BORDEAUX },
  toggle: { flexDirection: "row", borderRadius: radius.pill, padding: 4, alignSelf: "flex-start", backgroundColor: SOFT },
  toggleBtn: { flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 18, minHeight: 42, borderRadius: radius.pill },
  toggleActive: { backgroundColor: BORDEAUX },
  toggleText: { fontFamily: monoFont(), fontSize: 15, color: INK },
  toggleTextActive: { color: "#FFFFFF" },
  mapContainer: { flex: 1, marginTop: spacing.sm, marginHorizontal: spacing.lg, marginBottom: 112, borderRadius: radius.lg, overflow: "hidden", borderWidth: 1, borderColor: colors.border },
  cardImg: { width: "100%", aspectRatio: 1.95, backgroundColor: SOFT },
  title: { fontFamily: oswald(700), fontSize: 70, lineHeight: 74, color: "#FFFFFF" },
  subtitle: { fontFamily: mottoFont(), fontSize: 18, lineHeight: 25, color: ON_GREEN },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  centerPad: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: 64 },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  card: { flex: 1, backgroundColor: colors.surfaceSecondary, borderRadius: 22, overflow: "hidden", boxShadow: "0px 6px 22px rgba(11,51,43,0.14)", elevation: 3 },
  stepperRow: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: spacing.md },
  stepBtn: { width: 40, height: 40, borderRadius: 20, borderWidth: 1, borderColor: BORDEAUX, alignItems: "center", justifyContent: "center", backgroundColor: colors.surfaceSecondary },
  stepBtnDisabled: { borderColor: colors.border, backgroundColor: colors.surfaceTertiary },
  stepValue: { flexDirection: "row", alignItems: "center", gap: 6, minWidth: 110, height: 40, paddingHorizontal: spacing.lg, borderRadius: 20, backgroundColor: SOFT, borderWidth: 1, borderColor: BORDEAUX + "40", justifyContent: "center" },
  stepValueText: { fontFamily: oswald(600), fontSize: 20, color: BORDEAUX, letterSpacing: 0.5 },
  cardTitle: { fontFamily: oswald(600), fontSize: 30, lineHeight: 35, letterSpacing: 0.2, color: BORDEAUX, marginBottom: 2 },
  metaRow: { flexDirection: "row", alignItems: "center", gap: 7 },
  metaText: { fontFamily: font(400), fontSize: 15, lineHeight: 21, color: colors.onSurfaceTertiary, flex: 1 },
  seatsRow: { flexDirection: "row", alignItems: "center", flexWrap: "wrap", gap: 6, marginTop: 4 },
  leafBadge: { flexDirection: "row", alignItems: "center", gap: 5, backgroundColor: colors.success + "18", paddingHorizontal: spacing.sm, paddingVertical: 5, borderRadius: radius.pill },
  leafText: { fontFamily: font(500), fontSize: 13, color: colors.success },
  ratingBadge: { flexDirection: "row", alignItems: "center", gap: 5, backgroundColor: "#E0A93B22", paddingHorizontal: spacing.sm, paddingVertical: 5, borderRadius: radius.pill },
  ratingText: { fontFamily: font(500), fontSize: 13, color: "#7A5200" },
  fab: { position: "absolute", right: spacing.lg, bottom: 92, width: 60, height: 60, borderRadius: 30, backgroundColor: LEMON, alignItems: "center", justifyContent: "center", boxShadow: "0px 6px 20px rgba(11,51,43,0.35)", elevation: 6 },
  shareIconBtn: { position: "absolute", right: 12, top: 12, width: 42, height: 42, borderRadius: 21, backgroundColor: "#FFFFFF", alignItems: "center", justifyContent: "center" },
  filters: { flexDirection: "row", gap: spacing.sm, width: "100%", maxWidth: 560 },
  filter: { flex: 1 },
  step: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  stepNum: { width: 52, height: 52, borderRadius: 16, backgroundColor: LEMON, alignItems: "center", justifyContent: "center" },
  free: { fontFamily: font(600) },
  ideasTitle: { fontFamily: oswald(600), fontSize: 33, lineHeight: 38, letterSpacing: 0.2, color: BORDEAUX },
  ideas: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  idea: { flexGrow: 1, borderRadius: 20, overflow: "hidden", backgroundColor: colors.surfaceSecondary, boxShadow: "0px 4px 16px rgba(11,51,43,0.12)" },
  ideaText: { fontFamily: oswald(600), fontSize: 24, lineHeight: 28, letterSpacing: 0.3, color: BORDEAUX, paddingHorizontal: spacing.md, paddingVertical: 12 },
  introBox: { backgroundColor: SOFT, borderRadius: 22, padding: spacing.xl, gap: spacing.md, margin: spacing.lg, marginBottom: 0, maxWidth: 760 },
  communityBtn: { flexDirection: "row", alignItems: "center", gap: spacing.sm, minHeight: 44, marginTop: spacing.xs, paddingVertical: 6, paddingHorizontal: spacing.md, borderRadius: radius.pill, borderWidth: 1, borderColor: BORDEAUX + "55" },
  introText: { fontFamily: font(400), fontSize: 16, lineHeight: 23, color: colors.onSurface },
  hero: { width: "100%", aspectRatio: 2, backgroundColor: BORDEAUX },
  heroWide: { width: "56%", aspectRatio: 2, maxHeight: 420, backgroundColor: BORDEAUX },
  words: { paddingHorizontal: spacing.lg, paddingTop: spacing.xs, paddingBottom: spacing.xl, gap: 2 },
  wordsWide: { flex: 1, justifyContent: "center", padding: spacing.xxxl, gap: spacing.sm },
  bigBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, minHeight: 56, marginTop: spacing.lg, paddingHorizontal: spacing.xl, borderRadius: radius.pill, backgroundColor: LEMON, maxWidth: 420 },
  bigBtnText: { fontFamily: font(600), fontSize: 18, lineHeight: 24, color: INK },
  controls: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: spacing.xs, gap: spacing.md },
  line: { gap: spacing.lg, paddingHorizontal: spacing.lg },
  day: { position: "absolute", left: 12, top: 12, minHeight: 42, justifyContent: "center", paddingHorizontal: 15, borderRadius: 21, backgroundColor: "#FFFFFF" },
  dayText: { fontFamily: font(600), fontSize: 15, color: INK },
  cardBody: { padding: spacing.lg, gap: 5 },
  chairs: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: spacing.sm, marginTop: spacing.sm, paddingTop: spacing.md, borderTopWidth: 1, borderTopColor: colors.border },
  left: { fontFamily: font(600), fontSize: 15, color: FUCHSIA },
  ideasBox: { gap: spacing.lg, paddingHorizontal: spacing.lg },
  readBox: { gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: spacing.lg },
  reads: { flexDirection: "row", flexWrap: "wrap", gap: spacing.md },
  read: { flexGrow: 1, flexBasis: "100%", flexDirection: "row", alignItems: "center", minHeight: 104, borderRadius: 20, overflow: "hidden", backgroundColor: colors.surfaceSecondary, boxShadow: "0px 4px 16px rgba(11,51,43,0.12)" },
  readArt: { width: 104, alignSelf: "stretch" },
  readTitle: { flex: 1, fontFamily: oswald(600), fontSize: 24, lineHeight: 28, letterSpacing: 0.3, color: BORDEAUX, padding: spacing.md },
  ideaArt: { width: "100%", aspectRatio: 1.6 },
});
