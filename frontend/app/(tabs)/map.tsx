import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { View, Text, StyleSheet, Pressable, ActivityIndicator, Platform, FlatList, TextInput, ScrollView } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { WebView } from "react-native-webview";
import LumiWebMap from "@/src/lumi-web-map";
import Ionicons from "@react-native-vector-icons/ionicons";
import MaterialCommunityIcons from "@react-native-vector-icons/material-design-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font, titleFont, moodColor, BRAND_GREEN, TITLE, INK, LUCE, ON_DARK, WINE, monoFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { EventDay } from "@/src/components/EventText";
import { useDropDeleted } from "@/src/deletedEvents";
import { hasTime } from "@/src/eventTime";
import { BUSINESSES, Business, businessOf, closestPlace, eventsAround, lineOf } from "@/src/aziende";
import { t, localizedTitle, localizedMood, moodLabelStacked, Lang } from "@/src/i18n";

const DEFAULT_LOC = { lat: 40.5580, lon: 8.3180 };

type EventT = {
  id: string; title_it: string; title_en?: string; title_de?: string; title_fr?: string; title_es?: string;
  latitude: number; longitude: number; mood_ids: string[]; location_name: string;
  start_datetime: string; is_free: boolean; price?: number; image_url?: string | null;
};
type MoodT = { id: string; name_it: string; icon: string; color: string; [k: string]: any };
type PoiT = { id: string; name: string; kind: string; description?: string; latitude: number; longitude: number; source_name?: string; source_url?: string; distance_km?: number; image_url?: string | null };

export default function MapScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [center, setCenter] = useState(DEFAULT_LOC);
  const [radiusKm, setRadiusKm] = useState(100);
  const [events, setEvents] = useState<EventT[]>([]);
  const [featured, setFeatured] = useState<EventT[]>([]);
  const [moods, setMoods] = useState<MoodT[]>([]);
  const [activeMoods, setActiveMoods] = useState<Set<string>>(new Set());
  const [museums, setMuseums] = useState<PoiT[]>([]);
  const [showMuseums, setShowMuseums] = useState(false);
  const [view, setView] = useState<"map" | "list">("map");
  const [selected, setSelected] = useState<EventT | null>(null);
  const { azienda } = useLocalSearchParams<{ azienda?: string }>();
  const [showBiz, setShowBiz] = useState(true);
  const [biz, setBiz] = useState<Business | null>(() => businessOf(azienda) || null);
  useEffect(() => {   // «Vedi sulla mappa» from a card: its line is already lit
    const b = businessOf(azienda);
    if (b) { setBiz(b); setSelected(null); setShowBiz(true); setView("map"); }
  }, [azienda]);
  useDropDeleted(useCallback((keep) => {
    setEvents((p) => p.filter(keep));
    setFeatured((p) => p.filter(keep));
    setSelected((p) => (p && keep(p) ? p : null));
  }, []));
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const webRef = useRef<WebView>(null);

  useEffect(() => {
    const id = setTimeout(() => setDebouncedQ(search.trim()), 400);
    return () => clearTimeout(id);
  }, [search]);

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
      const r = await apiFetch("/api/moods");
      if (r.ok) { const m = await r.json(); setMoods(m); setActiveMoods(new Set(m.map((x: MoodT) => x.id))); }
    })();
  }, [apiFetch]);

  useEffect(() => {
    (async () => {
      const r = await apiFetch("/api/pois?kind=museum");
      if (r.ok) setMuseums(await r.json());
    })();
  }, [apiFetch]);

  useEffect(() => {
    (async () => {
      setLoading(true);
      const params = new URLSearchParams({
        lat: String(center.lat), lon: String(center.lon), radius_km: String(radiusKm), when: "week",
      });
      if (debouncedQ) params.set("q", debouncedQ);
      const r = await apiFetch(`/api/events?${params.toString()}`);
      if (r.ok) setEvents(await r.json());
      setLoading(false);
    })();
  }, [center, radiusKm, debouncedQ, apiFetch]);

  useEffect(() => {
    apiFetch("/api/events/featured").then(async (r) => { if (r.ok) setFeatured(await r.json()); }).catch(() => { /* the map works without */ });
  }, [apiFetch]);

  const openFeatured = (ev: EventT) => {
    apiFetch(`/api/events/${ev.id}/click?kind=map`, { method: "POST" }).catch(() => { /* counting must never disturb the visitor */ });
    router.push({ pathname: "/event/[id]", params: { id: ev.id } });
  };

  const toggleMood = (id: string) => {
    setActiveMoods((prev) => {
      const n = new Set(prev);
      if (n.has(id)) n.delete(id); else n.add(id);
      return n;
    });
  };

  const filtered = useMemo(
    () => events.filter((e) => (e.mood_ids || []).some((m) => activeMoods.has(m)) || (e.mood_ids || []).length === 0),
    [events, activeMoods]
  );

  // featured events come first whatever the distance; a search shows only what it found
  const top = useMemo(() => (debouncedQ ? featured.filter((f) => events.some((e) => e.id === f.id)) : featured), [featured, events, debouncedQ]);
  const others = useMemo(() => filtered.filter((e) => !top.some((f) => f.id === e.id)), [filtered, top]);

  const shownMuseums = useMemo(() => {
    if (!showMuseums) return [];
    if (!debouncedQ) return museums;
    const qq = debouncedQ.toLowerCase();
    return museums.filter((m) => (m.name || "").toLowerCase().includes(qq));
  }, [showMuseums, museums, debouncedQ]);

  const html = useMemo(() => buildMapHtml(center.lat, center.lon, radiusKm, others, top, shownMuseums, lang as Lang, showBiz ? BUSINESSES : [], azienda), [center, radiusKm, others, top, shownMuseums, lang, showBiz, azienda]);
  const bizEvents = useMemo(() => (biz ? nearestKind(biz, eventsAround(biz, [...top, ...others])).slice(0, 2) : []), [biz, top, others]);

  // a line of the map: "biz:<id>"; the empty map: "none"
  const pick = (id: string) => {
    if (id === "none") { setBiz(null); return; }
    if (id.startsWith("biz:")) { setBiz(businessOf(id.slice(4)) || null); setSelected(null); return; }
    const ev = [...top, ...others].find((x) => x.id === id);
    if (ev) { setSelected(ev); setBiz(null); }
  };

  const onMessage = (e: any) => {
    try {
      const msg = JSON.parse(e.nativeEvent.data);
      if (msg.type === "select") {
        if (String(msg.id).startsWith("museum-")) {
          const p = museums.find((x) => x.id === msg.id);
          if (p) router.push({ pathname: "/poi/[id]", params: { id: p.id, name: p.name, kind: p.kind, description: p.description || "", source_name: p.source_name || "", source_url: p.source_url || "", distance_km: p.distance_km != null ? String(p.distance_km) : "", lat: String(p.latitude), lon: String(p.longitude) } });
          return;
        }
        pick(String(msg.id));
      }
    } catch { /* ignore */ }
  };

  const dtStr = (iso: string) =>
    new Date(iso).toLocaleString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT", { day: "2-digit", month: "short", ...(hasTime(iso) ? { hour: "2-digit", minute: "2-digit" } as const : {}) });

  const featuredCard = (e: EventT, width?: number) => (
    <Pressable key={e.id} onPress={() => openFeatured(e)} style={[styles.topCard, width ? { width } : null]} testID={`featured-${e.id}`}>
      <EventDay id={e.id} start={e.start_datetime} lang={lang} />
      <View style={{ flex: 1 }}>
        <View style={styles.topLabelRow}>
          <Ionicons name="star" size={11} color={WINE} />
          <Text style={styles.topLabel}>{t(lang, "featured_label")}</Text>
        </View>
        <Text style={styles.topTitle} numberOfLines={1}>{localizedTitle(lang as Lang, e)}</Text>
        <Text style={styles.listMeta} numberOfLines={1}>{dtStr(e.start_datetime)} · {e.location_name}</Text>
      </View>
      <Ionicons name="chevron-forward" size={16} color={colors.muted} />
    </Pressable>
  );

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="map-screen">
      <View style={styles.header}>
        <View style={styles.headerRow}>
          <Text style={styles.headerTitle}>{t(lang, "tab_map")}</Text>
          <View style={styles.toggle} testID="map-view-toggle">
            <Pressable onPress={() => setView("list")} style={[styles.toggleBtn, view === "list" && styles.toggleActive]} testID="toggle-list">
              <Ionicons name="list-outline" size={15} color={view === "list" ? "#FFFFFF" : INK} />
              <Text style={[styles.toggleText, view === "list" && styles.toggleTextActive]}>{t(lang, "view_list")}</Text>
            </Pressable>
            <Pressable onPress={() => setView("map")} style={[styles.toggleBtn, view === "map" && styles.toggleActive]} testID="toggle-map">
              <Ionicons name="map-outline" size={15} color={view === "map" ? "#FFFFFF" : INK} />
              <Text style={[styles.toggleText, view === "map" && styles.toggleTextActive]}>{t(lang, "view_map")}</Text>
            </Pressable>
          </View>
        </View>

        <View style={styles.searchBar} testID="map-search-bar">
          <Ionicons name="search" size={16} color={colors.onSurfaceTertiary} />
          <TextInput
            value={search}
            onChangeText={setSearch}
            placeholder={t(lang, "search_placeholder")}
            placeholderTextColor={colors.muted}
            style={styles.searchInput}
            returnKeyType="search"
            autoCorrect={false}
            testID="map-search-input"
          />
          {search.length > 0 && (
            <Pressable onPress={() => setSearch("")} hitSlop={8} testID="map-search-clear">
              <Ionicons name="close-circle" size={18} color={colors.muted} />
            </Pressable>
          )}
        </View>

        <FlatList
          horizontal
          showsHorizontalScrollIndicator={false}
          data={moods}
          keyExtractor={(m) => m.id}
          contentContainerStyle={styles.catRow}
          ListHeaderComponent={
            <View style={{ flexDirection: "row" }}>
            <Pressable
              onPress={() => { setShowBiz((v) => !v); setBiz(null); }}
              style={[styles.catChip, { marginRight: spacing.sm }, showBiz && styles.catOn]}
              testID="cat-business"
            >
              <Ionicons name={showBiz ? "checkbox" : "square-outline"} size={15} color={showBiz ? "#FFFFFF" : INK} />
              <View style={[styles.bizDash, showBiz && { backgroundColor: LUCE }]} />
              <Text style={[styles.catText, showBiz && { color: "#FFFFFF" }]}>{t(lang, "biz_title")}</Text>
            </Pressable>
            <Pressable
              onPress={() => setShowMuseums((v) => !v)}
              style={[styles.catChip, { marginRight: spacing.sm }, showMuseums && styles.catOn]}
              testID="cat-museums"
            >
              <Ionicons name={showMuseums ? "checkbox" : "square-outline"} size={15} color={showMuseums ? "#FFFFFF" : INK} />
              <MaterialCommunityIcons name="bank" size={14} color={showMuseums ? "#FFFFFF" : INK} />
              <Text style={[styles.catText, showMuseums && { color: "#FFFFFF" }]}>{t(lang, "museums_title")}</Text>
            </Pressable>
            </View>
          }
          renderItem={({ item }) => {
            const on = activeMoods.has(item.id);
            return (
              <Pressable onPress={() => toggleMood(item.id)} style={[styles.catChip, on && styles.catOn]} testID={`cat-${item.id}`}>
                <Ionicons name={on ? "checkbox" : "square-outline"} size={15} color={on ? "#FFFFFF" : INK} />
                <Ionicons name={item.icon as any} size={13} color={on ? LUCE : INK} />
                <Text style={[styles.catText, on && { color: "#FFFFFF" }]}>{moodLabelStacked(localizedMood(lang as Lang, item))}</Text>
              </Pressable>
            );
          }}
        />

        <View style={styles.stepperRow}>
          <Pressable
            onPress={() => setRadiusKm((v) => Math.max(50, v - 50))}
            disabled={radiusKm <= 50}
            style={[styles.stepBtn, radiusKm <= 50 && styles.stepBtnDisabled]}
            testID="map-radius-minus"
          >
            <Ionicons name="remove" size={22} color={radiusKm <= 50 ? "#7E9CC0" : INK} />
          </Pressable>
          <Pressable onPress={() => setRadiusKm(100)} style={styles.stepValue} testID="map-radius-value">
            <Ionicons name="location" size={15} color={WINE} />
            <Text style={styles.stepValueText}>{radiusKm} km</Text>
          </Pressable>
          <Pressable
            onPress={() => setRadiusKm((v) => Math.min(500, v + 50))}
            disabled={radiusKm >= 500}
            style={[styles.stepBtn, radiusKm >= 500 && styles.stepBtnDisabled]}
            testID="map-radius-plus"
          >
            <Ionicons name="add" size={22} color={radiusKm >= 500 ? "#7E9CC0" : INK} />
          </Pressable>
        </View>
      </View>

      {view === "list" ? (
        <FlatList
          data={others}
          ListHeaderComponent={top.length ? <View style={{ gap: spacing.sm }}>{top.map((e) => featuredCard(e))}</View> : undefined}
          keyExtractor={(e) => e.id}
          contentContainerStyle={styles.listContent}
          testID="map-list"
          ListEmptyComponent={top.length ? undefined : <Text style={styles.emptyText}>{t(lang, "empty_events")}</Text>}
          renderItem={({ item }) => (
            <Pressable style={styles.listRow} onPress={() => router.push({ pathname: "/event/[id]", params: { id: item.id } })} testID={`list-event-${item.id}`}>
              <View style={[styles.listDot, { backgroundColor: moodColor(item.mood_ids?.[0] || "") }]} />
              <View style={{ flex: 1 }}>
                <Text style={styles.listTitle} numberOfLines={1}>{localizedTitle(lang as Lang, item)}</Text>
                <Text style={styles.listMeta} numberOfLines={1}>{item.location_name} · {dtStr(item.start_datetime)}</Text>
              </View>
              <Text style={styles.listPrice}>{item.is_free ? t(lang, "free") : item.price ? `€${item.price}` : ""}</Text>
              <Ionicons name="chevron-forward" size={16} color={colors.muted} />
            </Pressable>
          )}
        />
      ) : (
        <View style={styles.mapContainer}>
          {Platform.OS === "web" ? (
            <LumiWebMap
              key={`map-web-${radiusKm}`}
              html={html}
              onSelect={pick}
            />
          ) : (
            <WebView
              key={`map-native-${radiusKm}`}
              ref={webRef}
              originWhitelist={["*"]}
              source={{ html }}
              style={styles.map}
              onMessage={onMessage}
              javaScriptEnabled
              domStorageEnabled
            />
          )}
          {top.length === 1 && <View style={[styles.topStrip, styles.topStripIn]} testID="map-featured">{featuredCard(top[0])}</View>}
          {top.length > 1 && (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.topStrip} contentContainerStyle={styles.topStripIn} testID="map-featured">
              {top.map((e) => featuredCard(e, 304))}
            </ScrollView>
          )}
          {loading && (
            <View style={styles.loadingOverlay} pointerEvents="none">
              <ActivityIndicator color={colors.brandPrimary} />
            </View>
          )}
        </View>
      )}

      {biz && !selected && view === "map" && (
        <View style={styles.detailSheet} testID="map-business-sheet">
          <Pressable style={styles.sheetHandle} onPress={() => setBiz(null)} />
          <View style={{ flexDirection: "row", alignItems: "flex-start", gap: spacing.md }}>
            <View style={{ flex: 1 }}>
              <Text style={styles.sheetTitle}>{biz.name}</Text>
              <Text style={[styles.sheetMeta, { flex: 0, marginTop: 2 }]}>{biz.kind}</Text>
            </View>
            <Pressable onPress={() => router.push({ pathname: "/azienda/[id]", params: { id: biz.id } })} style={styles.openBtn} testID="sheet-open-business">
              <Text style={styles.openBtnText}>{t(lang, "biz_open")}</Text>
            </Pressable>
          </View>
          {bizEvents.length > 0 && <Text style={[styles.sheetTime, { marginTop: spacing.md, color: INK }]}>{t(lang, biz.events.includes(bizEvents[0].id) ? "biz_own" : "biz_near")}</Text>}
          {bizEvents.map((e) => (
            <Pressable key={e.id} onPress={() => router.push({ pathname: "/event/[id]", params: { id: e.id } })} style={styles.bizEvent} testID={`sheet-business-event-${e.id}`}>
              <View style={{ flex: 1 }}>
                <Text style={styles.topTitle} numberOfLines={1}>{localizedTitle(lang as Lang, e)}</Text>
                <Text style={styles.listMeta} numberOfLines={1}>{dtStr(e.start_datetime)} · {e.location_name}</Text>
              </View>
              <Ionicons name="chevron-forward" size={16} color={colors.muted} />
            </Pressable>
          ))}
        </View>
      )}

      {selected && view === "map" && (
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
              <Text style={styles.sheetTime}>{dtStr(selected.start_datetime)}</Text>
            </View>
            <Pressable
              onPress={() => (top.some((f) => f.id === selected.id) ? openFeatured(selected) : router.push({ pathname: "/event/[id]", params: { id: selected.id } }))}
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

/** Its own events when it has some, otherwise the ones around: the sheet has one heading. */
function nearestKind(b: Business, list: EventT[]) {
  const own = list.filter((e) => b.events.includes(e.id));
  return own.length ? own : list;
}

function buildMapHtml(lat: number, lon: number, radiusKm: number, events: EventT[], featured: EventT[], museums: PoiT[], lang: Lang, businesses: Business[] = [], lit = ""): string {
  const toMarker = (e: EventT) => ({
    id: e.id,
    lat: e.latitude,
    lon: e.longitude,
    title: (lang === "en" ? e.title_en : lang === "de" ? e.title_de : lang === "fr" ? e.title_fr : lang === "es" ? e.title_es : null) || e.title_it,
    color: moodColor(e.mood_ids?.[0] || ""),
  });
  const markers = events.map(toMarker);
  const stars = featured.map(toMarker);
  const museumMarkers = (museums || []).map((m) => ({ id: m.id, lat: m.latitude, lon: m.longitude }));
  const lines = businesses.map((b) => ({
    id: b.id, name: b.name, places: b.places, line: lineOf(b),
    near: eventsAround(b, [...featured, ...events]).map((e) => { const { p } = closestPlace(b, e.latitude, e.longitude); return [[p.lat, p.lon], [e.latitude, e.longitude]]; }),
  }));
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
.pin{border-radius:50%;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.25);width:24px;height:24px;}
.mpin{width:30px;height:30px;border-radius:50%;background:#7DC8C4;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.3);display:flex;align-items:center;justify-content:center;font-size:16px;line-height:1;}
.bizname{background:#143A68;color:#FFF0A6;border:0;border-radius:8px;padding:3px 7px;font:600 11px/1.3 LumiMono,monospace;box-shadow:none}
.bizname:before{display:none}
.bizhit{width:56px;height:24px;display:flex;align-items:center;justify-content:center}
.bizdash{width:46px;height:9px;border-radius:6px;background:#143A68;border:3px solid #FFF0A6;box-shadow:0 0 0 2px #143A68,0 0 12px 5px rgba(255,240,166,.9)}
.star{filter:drop-shadow(0 0 7px rgba(255,240,166,.95));}
.you{background:#143A68;width:16px;height:16px;border-radius:50%;border:3px solid #FFF0A6;box-shadow:0 0 0 2px #143A68,0 0 16px 8px rgba(255,240,166,.7);}
</style></head><body>
<div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>
<script>
var map=L.map('map',{zoomControl:false}).setView([${lat},${lon}],10);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OSM'}).addTo(map);
var circle=L.circle([${lat},${lon}],{radius:${radiusKm*1000},color:'#0A6875',weight:1,fillColor:'#0A6875',fillOpacity:0.06}).addTo(map);
map.fitBounds(circle.getBounds(),{padding:[24,24],animate:${!lit}});
L.marker([${lat},${lon}],{icon:L.divIcon({className:'',html:'<div class="you"></div>',iconSize:[16,16],iconAnchor:[8,8]})}).addTo(map);
var cluster=L.markerClusterGroup({maxClusterRadius:45,showCoverageOnHover:false});
var data=${JSON.stringify(markers)};
data.forEach(function(m){
  var icon=L.divIcon({className:'',html:'<div class="pin" style="background:'+m.color+'"></div>',iconSize:[24,24],iconAnchor:[12,12]});
  var mk=L.marker([m.lat,m.lon],{icon:icon});
  mk.on('click',function(){window.ReactNativeWebView.postMessage(JSON.stringify({type:'select',id:m.id}));});
  cluster.addLayer(mk);
});
map.addLayer(cluster);
var stars=${JSON.stringify(stars)};
stars.forEach(function(m){
  var icon=L.divIcon({className:'',html:'<svg class="star" width="46" height="46" viewBox="-12 -12 24 24"><path d="M0-10.5C1.2-3 3-1.2 10.5 0C3 1.2 1.2 3 0 10.5C-1.2 3-3 1.2-10.5 0C-3-1.2-1.2-3 0-10.5Z" fill="#FFF0A6" stroke="#143A68" stroke-width="1.6" stroke-linejoin="round"/></svg>',iconSize:[46,46],iconAnchor:[23,23]});
  var mk=L.marker([m.lat,m.lon],{icon:icon,zIndexOffset:2000});
  mk.on('click',function(){window.ReactNativeWebView.postMessage(JSON.stringify({type:'select',id:m.id}));});
  mk.addTo(map);
});
var museums=${JSON.stringify(museumMarkers)};
museums.forEach(function(m){
  var icon=L.divIcon({className:'',html:'<div class="mpin">🏛️</div>',iconSize:[30,30],iconAnchor:[15,15]});
  var mk=L.marker([m.lat,m.lon],{icon:icon,zIndexOffset:1000});
  mk.on('click',function(){window.ReactNativeWebView.postMessage(JSON.stringify({type:'select',id:m.id}));});
  mk.addTo(map);
});
// The businesses: a dash that joins their places. Touched, it lights up, names its places and reaches the events around with a dotted line.
var lines=${JSON.stringify(lines).replace(/</g, "\\u003c")},off=null;
function esc(s){var d=document.createElement('i');d.textContent=s;return d.innerHTML;}
function dark(){if(off){off();off=null;}}
// a soft curve through the places (Catmull-Rom)
function curve(p){
  var out=[];
  for(var i=0;i<p.length-1;i++){
    var a=p[i-1]||p[i],b=p[i],c=p[i+1],d=p[i+2]||c;
    for(var k=0;k<12;k++){
      var t=k/12,f=function(n){return .5*(2*b[n]+(c[n]-a[n])*t+(2*a[n]-5*b[n]+4*c[n]-d[n])*t*t+(3*b[n]-a[n]-3*c[n]+d[n])*t*t*t);};
      out.push([f(0),f(1)]);
    }
  }
  out.push(p[p.length-1]);
  return out;
}
// from far away the dashes of neighbours would cover each other: each one looks for a free spot, a little above or below
var spots=[];map.on('zoomend',function(){spots=[];});
function free(p){
  var tries=[0,-20,20,-40,40,-60,60];
  for(var i=0;i<tries.length;i++){var q=L.point(p.x,p.y+tries[i]);if(!spots.some(function(o){return Math.abs(o.x-q.x)<50&&Math.abs(o.y-q.y)<20;})){spots.push(q);return q;}}
  spots.push(p);return p;
}
lines.forEach(function(b){
  var pts=b.line.map(function(p){return [p.lat,p.lon];}),way=curve(pts);
  var glow=L.polyline(way,{color:'#FFF0A6',weight:11,opacity:.95,lineCap:'round',interactive:false}).addTo(map);
  var line=L.polyline(way,{color:'#143A68',weight:5,lineCap:'round',interactive:false}).addTo(map);
  var hand=L.polyline(way,{weight:34,opacity:0,lineCap:'round',bubblingMouseEvents:false}).addTo(map);
  // from far away the real line would be a speck under the events: a dash of fixed length takes its place, with the same slope
  var dash=null,shown=null;
  function sizeUp(){
    var a=map.latLngToLayerPoint(pts[0]),z=map.latLngToLayerPoint(pts[pts.length-1]),small=a.distanceTo(z)<70;
    if(dash){map.removeLayer(dash);dash=null;}
    [glow,line,hand].forEach(function(l){if(small)map.removeLayer(l);else if(!map.hasLayer(l))l.addTo(map);});
    if(shown)shown.eachLayer(function(l){if(l.bringToFront)l.bringToFront();});
    if(!small)return;
    var deg=Math.max(-25,Math.min(25,Math.atan((z.y-a.y)/((z.x-a.x)||1))*180/Math.PI));
    dash=L.marker(map.layerPointToLatLng(free(a.add(z).divideBy(2))),{zIndexOffset:1500,bubblingMouseEvents:false,icon:L.divIcon({className:'',html:'<div class="bizhit"><div class="bizdash" style="transform:rotate('+deg+'deg)"></div></div>',iconSize:[56,24],iconAnchor:[28,12]})}).addTo(map);
    dash.on('click',function(){light(true);});
  }
  function light(say){
    dark();
    var g=shown=L.layerGroup().addTo(map),all=pts.slice();
    glow.setStyle({weight:20});
    b.near.forEach(function(s){all.push(s[1]);L.polyline(s,{color:'#A63A5E',weight:3,dashArray:'1 8',lineCap:'round',interactive:false}).addTo(g);
      L.circleMarker(s[1],{radius:7,color:'#FFFFFF',weight:2,fillColor:'#A63A5E',fillOpacity:1,interactive:false}).addTo(g);});
    var mid=L.latLngBounds(pts).getCenter().lng;
    b.places.forEach(function(p,i){
      var far=b.places.length!==2&&i===0,side=far?'bottom':p.lon<mid?'right':'left';
      L.circleMarker([p.lat,p.lon],{radius:p.base?9:6,color:'#143A68',weight:3,fillColor:p.base?'#FFF0A6':'#FFFFFF',fillOpacity:1,interactive:false})
        .bindTooltip(esc(p.name),{permanent:true,direction:side,offset:far?[0,12]:[side==='right'?10:-10,0],className:'bizname'}).addTo(g);
    });
    var h=map.getSize().y;
    map.fitBounds(all,{paddingTopLeft:[50,Math.min(90,h*.18)],paddingBottomRight:[50,Math.min(230,h*.46)],maxZoom:13,animate:say});
    off=function(){map.removeLayer(g);shown=null;glow.setStyle({weight:11});};
    if(say)window.ReactNativeWebView.postMessage(JSON.stringify({type:'select',id:'biz:'+b.id}));
  }
  hand.on('click',function(){light(true);});
  map.on('zoomend',sizeUp);sizeUp();
  if(b.id===${JSON.stringify(lit)})light(false);
});
map.on('click',function(){if(off){dark();window.ReactNativeWebView.postMessage(JSON.stringify({type:'select',id:'none'}));}});
</script></body></html>`;
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: {
    paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md,
    gap: spacing.md, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8",
  },
  headerRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  headerTitle: { fontFamily: titleFont(700), fontSize: 30, lineHeight: 36, color: INK },
  searchBar: {
    flexDirection: "row", alignItems: "center", gap: spacing.sm,
    paddingHorizontal: spacing.md, height: 46,
    borderRadius: radius.md, backgroundColor: "#FFFFFF",
  },
  searchInput: { flex: 1, fontFamily: font(400), fontSize: 16, color: INK, paddingVertical: 0, height: 46, minWidth: 0 },
  toggle: { flexDirection: "row", borderWidth: 1, borderColor: "rgba(20,58,104,0.6)", borderRadius: radius.pill, padding: 3 },
  toggleBtn: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 14, minHeight: 38, borderRadius: radius.pill },
  toggleActive: { backgroundColor: INK },
  toggleText: { fontFamily: monoFont(), fontSize: 13, color: INK },
  toggleTextActive: { color: LUCE },
  catRow: { gap: spacing.sm, paddingRight: spacing.lg },
  catChip: { flexDirection: "row", alignItems: "center", gap: 5, paddingHorizontal: spacing.md, minHeight: 42, borderRadius: radius.pill, borderWidth: 1, borderColor: "rgba(20,58,104,0.6)" },
  catOn: { backgroundColor: INK, borderColor: INK },
  bizDash: { width: 18, height: 5, borderRadius: 3, backgroundColor: INK },
  bizEvent: { flexDirection: "row", alignItems: "center", gap: spacing.sm, borderTopWidth: 1, borderTopColor: colors.border, paddingTop: spacing.sm, marginTop: spacing.sm },
  catText: { fontFamily: font(500), fontSize: 11, lineHeight: 13, textAlign: "center", color: INK },
  topStrip: { position: "absolute", top: 10, left: 0, right: 0, flexGrow: 0 },
  topStripIn: { paddingHorizontal: 10, gap: spacing.sm },
  topCard: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.sm, paddingRight: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: INK, boxShadow: "0px 0px 14px rgba(255,240,166,0.8)" },
  topLabelRow: { flexDirection: "row", alignItems: "center", gap: 4 },
  topLabel: { fontFamily: font(600), fontSize: 11, color: WINE },
  topTitle: { fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  listContent: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: 110, gap: spacing.sm },
  listRow: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  listDot: { width: 10, height: 10, borderRadius: 5 },
  listTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  listMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  listPrice: { fontFamily: font(500), fontSize: 12, color: colors.moodWild },
  emptyText: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: spacing.xxl },
  stepperRow: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.md, marginTop: 2 },
  stepBtn: { width: 44, height: 44, borderRadius: 22, borderWidth: 1, borderColor: INK, alignItems: "center", justifyContent: "center" },
  stepBtnDisabled: { borderColor: "rgba(20,58,104,0.25)" },
  stepValue: { flexDirection: "row", alignItems: "center", gap: 6, minWidth: 110, height: 44, paddingHorizontal: spacing.lg, justifyContent: "center" },
  stepValueText: { fontFamily: titleFont(), fontSize: 19, lineHeight: 24, color: INK },
  mapContainer: { flex: 1, position: "relative", overflow: "hidden", marginBottom: 72 },
  map: { flex: 1, backgroundColor: colors.surfaceTertiary },
  loadingOverlay: { ...StyleSheet.absoluteFill, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(240,240,234,0.4)" },
  detailSheet: {
    position: "absolute", bottom: 100, left: spacing.lg, right: spacing.lg,
    backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg,
    padding: spacing.lg,
    boxShadow: "0px 4px 12px rgba(0,0,0,0.15)",
    elevation: 8,
  },
  sheetHandle: { alignSelf: "center", width: 40, height: 4, borderRadius: 2, backgroundColor: colors.border, marginBottom: spacing.md },
  sheetTitle: { fontFamily: titleFont(), fontSize: 17, lineHeight: 22, color: colors.onSurface },
  sheetMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, flex: 1 },
  sheetTime: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 4 },
  openBtn: { backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.pill },
  openBtnText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 12 },
});
