import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, TextInput, Pressable,
  ActivityIndicator, KeyboardAvoidingView, Platform,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useLocalSearchParams } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Rest = { id: string; name: string; latitude: number; longitude: number; address: string; distance_km: number; cuisine?: string };

const DEFAULT_LOC = { lat: 40.5580, lon: 8.3180 };
const TIME_SLOTS = [12, 13, 13.5, 14, 20, 21];

const daysAhead = (n: number) => { const d = new Date(); d.setDate(d.getDate() + n); return d; };

export default function CreateMesaScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const { editId } = useLocalSearchParams<{ editId?: string }>();
  const isEdit = !!editId;
  const [loc, setLoc] = useState(DEFAULT_LOC);
  const [restaurants, setRestaurants] = useState<Rest[]>([]);
  const [loadingR, setLoadingR] = useState(true);
  const [selected, setSelected] = useState<Rest | null>(null);
  const [search, setSearch] = useState("");
  const [searchResults, setSearchResults] = useState<Rest[]>([]);
  const [searching, setSearching] = useState(false);
  const [dayOffset, setDayOffset] = useState(1);
  const [hour, setHour] = useState<number>(13);
  const [seats, setSeats] = useState(4);
  const [note, setNote] = useState("");
  const [localFood, setLocalFood] = useState(false);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  // Load existing table when editing
  useEffect(() => {
    if (!editId) return;
    (async () => {
      const r = await apiFetch(`/api/mesa/${editId}`);
      if (!r.ok) return;
      const m = await r.json();
      setSelected({ id: "edit", name: m.restaurant_name, latitude: m.restaurant_lat, longitude: m.restaurant_lon, address: m.restaurant_address || "", distance_km: 0 });
      setSeats(m.seats_total);
      setNote(m.note || "");
      setLocalFood(!!m.local_food);
      const md = new Date(m.datetime);
      const today = new Date(); today.setHours(0, 0, 0, 0);
      const diff = Math.round((new Date(md.getFullYear(), md.getMonth(), md.getDate()).getTime() - today.getTime()) / 86400000);
      setDayOffset(Math.max(0, Math.min(6, diff)));
      setHour(md.getHours() + (md.getMinutes() >= 30 ? 0.5 : 0));
    })();
  }, [editId, apiFetch]);

  useEffect(() => {
    (async () => {
      try {
        // ask for the position (before it only checked, so most people stayed on the default place)
        const { status } = await Location.requestForegroundPermissionsAsync();
        if (status === "granted") {
          const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
          setLoc({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        }
      } catch { /* keep default */ }
    })();
  }, []);

  useEffect(() => {
    (async () => {
      setLoadingR(true);
      const r = await apiFetch(`/api/restaurants?lat=${loc.lat}&lon=${loc.lon}&radius_km=10&limit=40`);
      if (r.ok) setRestaurants(await r.json());
      setLoadingR(false);
    })();
  }, [loc, apiFetch]);

  // Debounced OSM restaurant name search
  useEffect(() => {
    const q = search.trim();
    if (q.length < 2) { setSearchResults([]); setSearching(false); return; }
    setSearching(true);
    const handle = setTimeout(async () => {
      try {
        const r = await apiFetch(`/api/restaurants/search?q=${encodeURIComponent(q)}&lat=${loc.lat}&lon=${loc.lon}`);
        if (r.ok) setSearchResults(await r.json());
        else setSearchResults([]);
      } catch { setSearchResults([]); }
      finally { setSearching(false); }
    }, 550);
    return () => clearTimeout(handle);
  }, [search, loc, apiFetch]);

  const pickRestaurant = (r: Rest) => {
    setSelected(r);
    setSearch(r.name);
    setSearchResults([]);
  };

  const save = async () => {
    if (!selected) { setMsg(t(lang, "mesa_pick_restaurant")); return; }
    setSaving(true); setMsg(null);
    const d = daysAhead(dayOffset);
    const h = Math.floor(hour); const m = hour % 1 === 0.5 ? 30 : 0;
    d.setHours(h, m, 0, 0);
    const body = {
      restaurant_name: selected.name,
      restaurant_lat: selected.latitude,
      restaurant_lon: selected.longitude,
      restaurant_address: selected.address || "",
      datetime: d.toISOString(),
      seats_total: seats,
      note,
      local_food: localFood,
    };
    const r = isEdit
      ? await apiFetch(`/api/mesa/${editId}`, { method: "PATCH", body: JSON.stringify(body) })
      : await apiFetch("/api/mesa", { method: "POST", body: JSON.stringify(body) });
    setSaving(false);
    if (r.ok) {
      if (isEdit) router.replace({ pathname: "/mesa/[id]", params: { id: String(editId) } });
      else router.back();
    } else { const e = await r.json().catch(() => ({})); setMsg(e.detail || "Errore"); }
  };

  const fmtHour = (x: number) => `${Math.floor(x)}:${x % 1 === 0.5 ? "30" : "00"}`;

  return (
    <SafeAreaView style={styles.container} testID="create-mesa-screen">
      <View style={styles.headerBar}>
        <Pressable onPress={() => router.back()} style={styles.closeBtn} testID="mesa-close"><Ionicons name="close" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.headerTitle}>{isEdit ? t(lang, "mesa_edit_title") : t(lang, "mesa_create")}</Text>
        <View style={{ width: 40 }} />
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <Text style={styles.label}>{t(lang, "mesa_search_restaurant")}</Text>
          <View style={styles.searchWrap}>
            <Ionicons name="search" size={18} color={colors.muted} />
            <TextInput
              value={search}
              onChangeText={(v) => { setSearch(v); if (selected) setSelected(null); }}
              style={styles.searchInput}
              placeholder={t(lang, "mesa_search_ph")}
              placeholderTextColor={colors.muted}
              autoCorrect={false}
              testID="mesa-restaurant-search"
            />
            {searching ? <ActivityIndicator size="small" color={colors.brandPrimary} /> : (search.length > 0 ? (
              <Pressable onPress={() => { setSearch(""); setSelected(null); setSearchResults([]); }} testID="mesa-search-clear">
                <Ionicons name="close-circle" size={18} color={colors.muted} />
              </Pressable>
            ) : null)}
          </View>
          {searchResults.length > 0 && (
            <View style={[styles.restList, { marginTop: spacing.sm }]} testID="mesa-search-results">
              {searchResults.map((r) => (
                <Pressable key={r.id} onPress={() => pickRestaurant(r)} style={styles.restRow} testID={`search-rest-${r.id}`}>
                  <Ionicons name="location-outline" size={18} color={colors.brandPrimary} />
                  <View style={{ flex: 1 }}>
                    <Text style={styles.restName} numberOfLines={1}>{r.name}</Text>
                    <Text style={styles.restMeta} numberOfLines={1}>{r.distance_km != null ? `${r.distance_km} km · ` : ""}{r.address}</Text>
                  </View>
                </Pressable>
              ))}
            </View>
          )}
          {search.trim().length >= 2 && !searching && searchResults.length === 0 && !selected && (
            <Text style={styles.noResults}>{t(lang, "mesa_no_results")}</Text>
          )}
          {selected && (
            <View style={styles.selectedBox} testID="mesa-selected-box">
              <Ionicons name="checkmark-circle" size={20} color={colors.success} />
              <View style={{ flex: 1 }}>
                <Text style={styles.restName} numberOfLines={1}>{selected.name}</Text>
                {!!selected.address && <Text style={styles.restMeta} numberOfLines={1}>{selected.address}</Text>}
              </View>
            </View>
          )}

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_nearby")}</Text>
          {loadingR ? (
            <View style={{ paddingVertical: spacing.xl }}><ActivityIndicator color={colors.brandPrimary} /></View>
          ) : (
            <View style={styles.restList}>
              {restaurants.slice(0, 25).map((r) => {
                const active = selected?.id === r.id;
                return (
                  <Pressable key={r.id} onPress={() => { setSelected(r); setSearch(""); setSearchResults([]); }} style={[styles.restRow, active && styles.restRowActive]} testID={`rest-${r.id}`}>
                    <Ionicons name={active ? "radio-button-on" : "radio-button-off"} size={18} color={active ? colors.brandPrimary : colors.muted} />
                    <View style={{ flex: 1 }}>
                      <Text style={styles.restName} numberOfLines={1}>{r.name}</Text>
                      <Text style={styles.restMeta} numberOfLines={1}>{r.distance_km} km{r.cuisine ? ` · ${r.cuisine}` : ""}{r.address ? ` · ${r.address}` : ""}</Text>
                    </View>
                  </Pressable>
                );
              })}
            </View>
          )}

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "field_when")}</Text>
          <View style={styles.dayRow}>
            {[0, 1, 2, 3, 4, 5, 6].map((n) => {
              const dd = daysAhead(n); const active = dayOffset === n;
              return (
                <Pressable key={n} onPress={() => setDayOffset(n)} style={[styles.dayCard, active && styles.dayCardActive]} testID={`mesa-day-${n}`}>
                  <Text style={[styles.dayNum, active && styles.dayNumActive]}>{dd.getDate()}</Text>
                  <Text style={[styles.dayLabel, active && styles.dayLabelActive]}>{dd.toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { weekday: "short" })}</Text>
                </Pressable>
              );
            })}
          </View>
          <View style={styles.pillsWrap}>
            {TIME_SLOTS.map((x) => {
              const active = hour === x;
              return (
                <Pressable key={x} onPress={() => setHour(x)} style={[styles.pill, active && styles.pillActive]} testID={`mesa-hour-${x}`}>
                  <Text style={[styles.pillText, active && styles.pillTextActive]}>{fmtHour(x)}</Text>
                </Pressable>
              );
            })}
          </View>

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_seats_total")}</Text>
          <View style={styles.stepper}>
            <Pressable onPress={() => setSeats((s) => Math.max(2, s - 1))} style={styles.stepBtn} testID="seats-minus"><Ionicons name="remove" size={20} color={colors.onSurface} /></Pressable>
            <Text style={styles.stepVal}>{seats}</Text>
            <Pressable onPress={() => setSeats((s) => Math.min(20, s + 1))} style={styles.stepBtn} testID="seats-plus"><Ionicons name="add" size={20} color={colors.onSurface} /></Pressable>
          </View>

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_note")}</Text>
          <TextInput value={note} onChangeText={setNote} style={[styles.input, { height: 70, textAlignVertical: "top" }]} multiline placeholder="Es: cucina di pesce, atmosfera informale..." placeholderTextColor={colors.muted} testID="mesa-note" />

          <Pressable onPress={() => setLocalFood((v) => !v)} style={[styles.localBox, localFood && styles.localBoxActive]} testID="mesa-local-food">
            <View style={[styles.localIcon, localFood && { backgroundColor: colors.success }]}>
              <Ionicons name="leaf" size={18} color={localFood ? "#fff" : colors.success} />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.localTitle}>{t(lang, "mesa_local_food")}</Text>
              <Text style={styles.localHint}>{t(lang, "mesa_local_food_hint")}</Text>
            </View>
            <Ionicons name={localFood ? "checkmark-circle" : "ellipse-outline"} size={22} color={localFood ? colors.success : colors.muted} />
          </Pressable>

          {msg && <Text style={styles.errorText}>{msg}</Text>}
          <View style={{ height: 40 }} />
        </ScrollView>
        <View style={styles.stickyBar}>
          <Pressable onPress={save} disabled={saving || !selected} style={[styles.saveBtn, (saving || !selected) && { opacity: 0.5 }]} testID="mesa-save-btn">
            {saving ? <ActivityIndicator color="#fff" /> : <Text style={styles.saveText}>{isEdit ? t(lang, "mesa_save_changes") : t(lang, "mesa_create")}</Text>}
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  headerBar: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  closeBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  headerTitle: { fontFamily: font(500), fontSize: 18, color: colors.onSurface },
  scroll: { padding: spacing.lg, paddingBottom: 120 },
  label: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary, marginBottom: spacing.sm },
  restList: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, overflow: "hidden" },
  searchWrap: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 10 },
  searchInput: { flex: 1, fontFamily: font(400), fontSize: 15, color: colors.onSurface, paddingVertical: 0 },
  noResults: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: spacing.sm },
  selectedBox: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.success + "14", borderWidth: 1, borderColor: colors.success + "40", borderRadius: radius.md, padding: spacing.md, marginTop: spacing.sm },
  restRow: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.md, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.divider },
  restRowActive: { backgroundColor: colors.brandTertiary + "40" },
  restName: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  restMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  dayRow: { flexDirection: "row", gap: spacing.sm, marginBottom: spacing.md },
  dayCard: { flex: 1, alignItems: "center", paddingVertical: spacing.md, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  dayCardActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  dayNum: { fontFamily: font(500), fontSize: 16, color: colors.onSurface },
  dayNumActive: { color: colors.onSurfaceInverse },
  dayLabel: { fontFamily: font(400), fontSize: 10, color: colors.onSurfaceTertiary, marginTop: 2, textTransform: "uppercase" },
  dayLabelActive: { color: colors.onSurfaceInverse, opacity: 0.7 },
  pillsWrap: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  pill: { paddingHorizontal: spacing.lg, paddingVertical: 8, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  pillActive: { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
  pillText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  pillTextActive: { color: colors.onBrandPrimary },
  stepper: { flexDirection: "row", alignItems: "center", gap: spacing.lg, alignSelf: "flex-start", backgroundColor: colors.surfaceSecondary, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, padding: 6 },
  stepBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  stepVal: { fontFamily: font(500), fontSize: 18, color: colors.onSurface, minWidth: 28, textAlign: "center" },
  input: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  errorText: { color: colors.error, fontFamily: font(500), fontSize: 13, marginTop: spacing.md },
  localBox: { flexDirection: "row", alignItems: "center", gap: spacing.md, marginTop: spacing.lg, padding: spacing.md, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  localBoxActive: { borderColor: colors.success, backgroundColor: colors.success + "10" },
  localIcon: { width: 38, height: 38, borderRadius: radius.md, backgroundColor: colors.success + "18", alignItems: "center", justifyContent: "center" },
  localTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  localHint: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  stickyBar: { position: "absolute", left: 0, right: 0, bottom: 0, padding: spacing.lg, backgroundColor: colors.surface, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  saveBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center" },
  saveText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 15 },
});
