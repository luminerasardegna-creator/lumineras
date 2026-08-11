import React, { useEffect, useMemo, useRef, useState } from "react";
import { View, Text, StyleSheet, Pressable, ActivityIndicator, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { WebView } from "react-native-webview";
import LumiWebMap from "@/src/lumi-web-map";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font, moodColor } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedTitle, Lang } from "@/src/i18n";

const DEFAULT_LOC = { lat: 40.5580, lon: 8.3180 };

type EventT = {
  id: string; title_it: string; title_en?: string; title_de?: string;
  latitude: number; longitude: number; mood_ids: string[]; location_name: string;
  start_datetime: string; is_free: boolean; price?: number;
};

export default function MapScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [center, setCenter] = useState(DEFAULT_LOC);
  const [radiusKm, setRadiusKm] = useState(30);
  const [events, setEvents] = useState<EventT[]>([]);
  const [selected, setSelected] = useState<EventT | null>(null);
  const [loading, setLoading] = useState(true);
  const webRef = useRef<WebView>(null);

  useEffect(() => {
    (async () => {
      try {
        const { status } = await Location.requestForegroundPermissionsAsync();
        if (status === "granted") {
          const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
          setCenter({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        }
      } catch { /* silent */ }
    })();
  }, []);

  useEffect(() => {
    (async () => {
      setLoading(true);
      const params = new URLSearchParams({
        lat: String(center.lat), lon: String(center.lon), radius_km: String(radiusKm), when: "week",
      });
      const r = await apiFetch(`/api/events?${params.toString()}`);
      if (r.ok) setEvents(await r.json());
      setLoading(false);
    })();
  }, [center, radiusKm, apiFetch]);

  const html = useMemo(() => buildMapHtml(center.lat, center.lon, radiusKm, events, lang as Lang), [center, radiusKm, events, lang]);

  const onMessage = (e: any) => {
    try {
      const msg = JSON.parse(e.nativeEvent.data);
      if (msg.type === "select") {
        const ev = events.find((x) => x.id === msg.id);
        if (ev) setSelected(ev);
      }
    } catch { /* ignore */ }
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="map-screen">
      <View style={styles.header}>
        <Text style={styles.headerTitle}>{t(lang, "tab_map")}</Text>
        <View style={styles.radiusPills}>
          {[10, 30, 50, 100].map((r) => (
            <Pressable
              key={r}
              onPress={() => setRadiusKm(r)}
              style={[styles.radPill, radiusKm === r && styles.radPillActive]}
              testID={`radius-${r}`}
            >
              <Text style={[styles.radText, radiusKm === r && styles.radTextActive]}>{r}km</Text>
            </Pressable>
          ))}
        </View>
      </View>

      <View style={styles.mapContainer}>
        {Platform.OS === "web" ? (
          <LumiWebMap
            html={html}
            onSelect={(id) => {
              const ev = events.find((x) => x.id === id);
              if (ev) setSelected(ev);
            }}
          />
        ) : (
          <WebView
            ref={webRef}
            originWhitelist={["*"]}
            source={{ html }}
            style={styles.map}
            onMessage={onMessage}
            javaScriptEnabled
            domStorageEnabled
          />
        )}
        {loading && (
          <View style={styles.loadingOverlay}>
            <ActivityIndicator color={colors.brandPrimary} />
          </View>
        )}
      </View>

      {selected && (
        <View style={styles.detailSheet} testID="map-selected-sheet">
          <Pressable
            style={styles.sheetHandle}
            onPress={() => setSelected(null)}
          />
          <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "flex-start", gap: spacing.md }}>
            <View style={{ flex: 1 }}>
              <Text style={styles.sheetTitle} numberOfLines={2}>{localizedTitle(lang as Lang, selected)}</Text>
              <View style={{ flexDirection: "row", alignItems: "center", gap: 4, marginTop: 4 }}>
                <Ionicons name="location-outline" size={13} color={colors.onSurfaceTertiary} />
                <Text style={styles.sheetMeta} numberOfLines={1}>{selected.location_name}</Text>
              </View>
              <Text style={styles.sheetTime}>
                {new Date(selected.start_datetime).toLocaleString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}
              </Text>
            </View>
            <Pressable
              onPress={() => router.push({ pathname: "/event/[id]", params: { id: selected.id } })}
              style={styles.openBtn}
              testID="sheet-open-event"
            >
              <Text style={styles.openBtnText}>{t(lang, "get_tickets")}</Text>
            </Pressable>
          </View>
        </View>
      )}
    </SafeAreaView>
  );
}

function buildMapHtml(lat: number, lon: number, radiusKm: number, events: EventT[], lang: Lang): string {
  const markers = events.map((e) => ({
    id: e.id,
    lat: e.latitude,
    lon: e.longitude,
    title: (lang === "en" ? e.title_en : lang === "de" ? e.title_de : null) || e.title_it,
    color: moodColor(e.mood_ids?.[0] || ""),
  }));
  return `<!DOCTYPE html><html><head>
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<style>
html,body,#map{margin:0;padding:0;height:100%;width:100%;background:#F0F0EA;}
.pin{border-radius:50%;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.25);width:24px;height:24px;}
.you{background:#1C1C1A;width:16px;height:16px;border-radius:50%;border:3px solid #E05A47;box-shadow:0 0 0 6px rgba(224,90,71,0.2);}
</style></head><body>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
var map=L.map('map',{zoomControl:false}).setView([${lat},${lon}],${radiusKm>50?9:radiusKm>20?10:12});
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OSM'}).addTo(map);
L.circle([${lat},${lon}],{radius:${radiusKm*1000},color:'#E05A47',weight:1,fillColor:'#E05A47',fillOpacity:0.06}).addTo(map);
L.marker([${lat},${lon}],{icon:L.divIcon({className:'',html:'<div class="you"></div>',iconSize:[16,16],iconAnchor:[8,8]})}).addTo(map);
var data=${JSON.stringify(markers)};
data.forEach(function(m){
  var icon=L.divIcon({className:'',html:'<div class="pin" style="background:'+m.color+'"></div>',iconSize:[24,24],iconAnchor:[12,12]});
  var mk=L.marker([m.lat,m.lon],{icon:icon}).addTo(map);
  mk.on('click',function(){window.ReactNativeWebView.postMessage(JSON.stringify({type:'select',id:m.id}));});
});
</script></body></html>`;
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: {
    paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md,
    gap: spacing.md,
  },
  headerTitle: { fontFamily: font(500), fontSize: 22, color: colors.onSurface },
  radiusPills: { flexDirection: "row", gap: spacing.sm },
  radPill: {
    paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill,
    borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary,
  },
  radPillActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  radText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  radTextActive: { color: colors.onSurfaceInverse },
  mapContainer: { flex: 1, position: "relative", marginHorizontal: spacing.lg, borderRadius: radius.lg, overflow: "hidden", marginBottom: 100 },
  map: { flex: 1, backgroundColor: colors.surfaceTertiary },
  loadingOverlay: { ...StyleSheet.absoluteFillObject, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(240,240,234,0.4)" },
  detailSheet: {
    position: "absolute", bottom: 100, left: spacing.lg, right: spacing.lg,
    backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg,
    padding: spacing.lg,
    shadowColor: "#000", shadowOffset: { width: 0, height: 4 }, shadowOpacity: 0.15, shadowRadius: 12,
    elevation: 8,
  },
  sheetHandle: { alignSelf: "center", width: 40, height: 4, borderRadius: 2, backgroundColor: colors.border, marginBottom: spacing.md },
  sheetTitle: { fontFamily: font(500), fontSize: 16, color: colors.onSurface },
  sheetMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, flex: 1 },
  sheetTime: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 4 },
  openBtn: { backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.pill },
  openBtnText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 12 },
});
