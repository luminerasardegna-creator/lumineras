import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, TextInput, Pressable,
  ActivityIndicator, KeyboardAvoidingView, Platform, useWindowDimensions,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useLocalSearchParams } from "expo-router";
import * as Location from "expo-location";
import { Image } from "expo-image";
import { spacing, radius, font, titleFont } from "@/src/theme";
import { colors, BORDEAUX, INK, LUCE, MESA_TONE, ROSE } from "@/src/mesaTheme";
import { MESA_HERO, themeArt } from "@/src/venue";
import { useAuth } from "@/src/auth";
import { useNeedsLogin } from "@/src/needs-login";
import { upFirst, romeDate, romeDay, romeTime, hasTime, lastDay as lastDayOf } from "@/src/eventTime";
import { isoDay } from "@/src/components/MonthCalendar";
import { t, localizedTitle } from "@/src/i18n";
import DropMenu from "@/src/components/DropMenu";
import { TABLE_LANGS, THEMES, langNames, themeName } from "@/src/tavoli";

type Rest = { id: string; name: string; latitude: number; longitude: number; address: string; distance_km: number; cuisine?: string };

const TIME_SLOTS = [12, 13, 13.5, 14, 20, 21];

const daysAhead = (n: number) => { const d = new Date(); d.setDate(d.getDate() + n); return d; };
const startOfDay = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
const MAX_DAYS_AHEAD = 365;

export default function CreateMesaScreen() {
  const { width } = useWindowDimensions();
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const { editId, eventId, theme: wanted } = useLocalSearchParams<{ editId?: string; eventId?: string; theme?: string }>();
  const isEdit = !!editId;
  const [loc, setLoc] = useState<{ lat: number; lon: number } | null>(null);   // null: we do not know where the person is
  const [restaurants, setRestaurants] = useState<Rest[]>([]);
  const [loadingR, setLoadingR] = useState(false);
  const [selected, setSelected] = useState<Rest | null>(null);
  const [search, setSearch] = useState("");
  const [searchResults, setSearchResults] = useState<Rest[]>([]);
  const [searching, setSearching] = useState(false);
  // chosen day (any day in the next year, from a month calendar) and time (preset or typed)
  const [day, setDay] = useState<Date>(() => startOfDay(daysAhead(1)));
  const [month, setMonth] = useState<Date>(() => { const d = daysAhead(1); return new Date(d.getFullYear(), d.getMonth(), 1); });
  const [hour, setHour] = useState<number>(13);
  const [customTime, setCustomTime] = useState("");
  const [seats, setSeats] = useState(4);
  const [note, setNote] = useState("");
  const [localFood, setLocalFood] = useState(false);
  const [title, setTitle] = useState("");
  const [theme, setTheme] = useState(THEMES.some((x) => x.key === wanted) ? String(wanted) : "");
  const [chosenLangs, setLangs] = useState<string[] | null>(null);
  const langs = chosenLangs ?? [lang];   // until they choose: the language they use LUMI in
  const [budget, setBudget] = useState(0);
  const [event, setEvent] = useState<any>(null);   // the event the table is around
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  // Load existing table when editing
  useEffect(() => {
    if (!editId) return;
    (async () => {
      const r = await apiFetch(`/api/mesa/${editId}`);
      if (!r.ok) return;
      const m = await r.json();
      setSelected({ id: "edit", name: m.restaurant_name, latitude: m.restaurant_lat, longitude: m.restaurant_lon, address: m.restaurant_address || "", distance_km: 0, cuisine: m.restaurant_kind });
      setSeats(m.seats_total);
      setNote(m.note || "");
      setLocalFood(!!m.local_food);
      setTitle(m.title || "");
      setTheme(m.theme || "");
      setLangs(m.languages || []);
      setBudget(m.budget || 0);
      const clock = romeTime(m.datetime), md = new Date(`${romeDay(m.datetime)}T12:00:00`);
      setDay(startOfDay(md));
      setMonth(new Date(md.getFullYear(), md.getMonth(), 1));
      const hv = Number(clock.slice(0, 2)) + Number(clock.slice(3)) / 60;
      setHour(hv);
      if (!TIME_SLOTS.includes(hv)) setCustomTime(clock);
    })();
  }, [editId, apiFetch]);

  // A table around an event: its day, a meal before the evening ones, and the venues near it
  useEffect(() => {
    if (!eventId || editId) return;
    (async () => {
      const r = await apiFetch(`/api/events/${eventId}`);
      if (!r.ok) return;
      const ev = await r.json();
      setEvent(ev);
      const today = isoDay(new Date()), first = romeDay(ev.start_datetime);
      const d = new Date(`${first < today && lastDayOf(ev.start_datetime, ev.end_datetime) >= today ? today : first}T12:00:00`);
      setDay(startOfDay(d));
      setMonth(new Date(d.getFullYear(), d.getMonth(), 1));
      const begins = hasTime(ev.start_datetime) ? Number(romeTime(ev.start_datetime).slice(0, 2)) : 0;
      const at = begins >= 20 ? begins - 2 : begins >= 15 ? 20 : 13;
      setHour(at);
      setCustomTime(TIME_SLOTS.includes(at) ? "" : `${at}:00`);
      // 40.558, 8.318 means "position unknown"
      if (typeof ev.latitude === "number" && !(Math.abs(ev.latitude - 40.558) < 1e-6 && Math.abs(ev.longitude - 8.318) < 1e-6)) setLoc({ lat: ev.latitude, lon: ev.longitude });
    })();
  }, [eventId, editId, apiFetch]);

  useEffect(() => {
    if (eventId) return;   // the venues are looked for near the event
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
  }, [eventId]);

  useEffect(() => {
    (async () => {
      if (!loc) return;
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
        const r = await apiFetch(`/api/restaurants/search?q=${encodeURIComponent(q)}${loc ? `&lat=${loc.lat}&lon=${loc.lon}` : ""}`);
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
    const h = Math.floor(hour); const m = Math.round((hour % 1) * 60);
    const d = romeDate(isoDay(day), `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`);
    if (d.getTime() < Date.now()) { setSaving(false); setMsg(t(lang, "mesa_time_past")); return; }
    const body = {
      restaurant_name: selected.name,
      restaurant_lat: selected.latitude,
      restaurant_lon: selected.longitude,
      restaurant_address: selected.address || "",
      restaurant_kind: (selected.cuisine || "").slice(0, 40),
      datetime: d.toISOString(),
      seats_total: seats,
      note,
      local_food: localFood,
      title: title.trim(), theme, languages: langs, budget,
      ...(!isEdit && event ? { event_id: event.id } : {}),
    };
    const r = isEdit
      ? await apiFetch(`/api/mesa/${editId}`, { method: "PATCH", body: JSON.stringify(body) })
      : await apiFetch("/api/mesa", { method: "POST", body: JSON.stringify(body) });
    setSaving(false);
    if (r.ok) {
      if (isEdit) router.replace({ pathname: "/mesa/[id]", params: { id: String(editId) } });
      else router.replace({ pathname: "/mesa/[id]", params: { id: (await r.json()).id } });   // the new table: to share it, or put it in the calendar
    } else { const e = await r.json().catch(() => ({})); setMsg(typeof e.detail === "string" ? e.detail : t(lang, "pwd_error")); }
  };

  const gate = useNeedsLogin(editId ? `/create-mesa?editId=${editId}` : eventId ? `/create-mesa?eventId=${encodeURIComponent(eventId)}` : theme ? `/create-mesa?theme=${theme}` : "/create-mesa");
  if (gate) return gate;

  const fmtHour = (x: number) => `${Math.floor(x)}:${String(Math.round((x % 1) * 60)).padStart(2, "0")}`;
  const locale = lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT";
  const onCustomTime = (v: string) => {
    const clean = v.replace(/[^0-9:.]/g, "").replace(".", ":").slice(0, 5);
    setCustomTime(clean);
    const mm = clean.match(/^(\d{1,2})(?::(\d{0,2}))?$/);
    if (mm) {
      const h = Number(mm[1]); const mi = mm[2] ? Number(mm[2]) : 0;
      if (h <= 23 && mi <= 59) setHour(h + mi / 60);
    }
  };
  // month grid: weeks start on Monday
  const today0 = startOfDay(new Date());
  const lastDay = startOfDay(daysAhead(MAX_DAYS_AHEAD));
  const monthCells = (() => {
    const first = new Date(month.getFullYear(), month.getMonth(), 1);
    const lead = (first.getDay() + 6) % 7;
    const n = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
    const cells: (Date | null)[] = Array(lead).fill(null);
    for (let i = 1; i <= n; i++) cells.push(new Date(month.getFullYear(), month.getMonth(), i));
    while (cells.length % 7) cells.push(null);
    return cells;
  })();
  const canPrev = month > new Date(today0.getFullYear(), today0.getMonth(), 1);
  const canNext = new Date(month.getFullYear(), month.getMonth() + 1, 1) <= lastDay;
  const weekdayNames = [0, 1, 2, 3, 4, 5, 6].map((i) => new Date(2024, 0, 1 + i).toLocaleDateString(locale, { weekday: "narrow" }));

  return (
    <SafeAreaView style={styles.container} testID="create-mesa-screen">
      <View style={styles.headerBar}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.closeBtn} testID="mesa-close"><Ionicons name="close" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.headerTitle}>{isEdit ? t(lang, "mesa_edit_title") : t(lang, "mesa_create")}</Text>
        <View style={{ width: 40 }} />
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <ScrollView keyboardShouldPersistTaps="handled">
          <Image source={theme ? themeArt(theme) : MESA_HERO} style={[styles.picture, width > 800 && styles.pictureWide]} contentFit="cover" contentPosition={theme ? "center" : "bottom"} transition={200} />
          <View style={styles.scroll}>
          {event && (
            <View style={styles.eventBox} testID="mesa-event-box">
              <Ionicons name="ticket-outline" size={20} color={INK} />
              <View style={{ flex: 1 }}>
                <Text style={styles.restMeta}>{t(lang, "mesa_around")}</Text>
                <Text style={styles.restName} numberOfLines={2}>{localizedTitle(lang, event)}</Text>
              </View>
            </View>
          )}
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

          {(loadingR || restaurants.length > 0) && <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_nearby")}</Text>}
          {loadingR ? (
            <View style={{ paddingVertical: spacing.xl }}><ActivityIndicator color={colors.brandPrimary} /></View>
          ) : restaurants.length > 0 && (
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
          <View style={styles.calBox} testID="mesa-calendar">
            <View style={styles.calHead}>
              <Pressable onPress={() => canPrev && setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))} hitSlop={10} style={{ opacity: canPrev ? 1 : 0.25 }} testID="mesa-cal-prev">
                <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
              </Pressable>
              <Text style={styles.calTitle}>{month.toLocaleDateString(locale, { month: "long", year: "numeric" })}</Text>
              <Pressable onPress={() => canNext && setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))} hitSlop={10} style={{ opacity: canNext ? 1 : 0.25 }} testID="mesa-cal-next">
                <Ionicons name="chevron-forward" size={22} color={colors.onSurface} />
              </Pressable>
            </View>
            <View style={styles.calGrid}>
              {weekdayNames.map((w, i) => <Text key={`w${i}`} style={styles.calWeekday}>{w}</Text>)}
              {monthCells.map((c, i) => {
                if (!c) return <View key={`e${i}`} style={styles.calCell} />;
                const disabled = c < today0 || c > lastDay;
                const active = c.getTime() === day.getTime();
                return (
                  <Pressable key={c.toISOString()} disabled={disabled} onPress={() => setDay(c)} style={styles.calCell} testID={`mesa-day-${c.getDate()}`}>
                    <View style={[styles.calDay, active && styles.calDayActive]}>
                      <Text style={[styles.calDayText, disabled && { color: colors.border }, active && { color: "#FFFFFF" }]}>{c.getDate()}</Text>
                    </View>
                  </Pressable>
                );
              })}
            </View>
            <Text style={styles.calChosen}>{upFirst(day.toLocaleDateString(locale, { weekday: "long", day: "numeric", month: "long" }))}</Text>
          </View>
          <View style={styles.pillsWrap}>
            {TIME_SLOTS.map((x) => {
              const active = hour === x && !customTime;
              return (
                <Pressable key={x} onPress={() => { setHour(x); setCustomTime(""); }} style={[styles.pill, active && styles.pillActive]} testID={`mesa-hour-${x}`}>
                  <Text style={[styles.pillText, active && styles.pillTextActive]}>{fmtHour(x)}</Text>
                </Pressable>
              );
            })}
            <View style={[styles.pill, styles.customPill, !!customTime && styles.pillActive]}>
              <Ionicons name="time-outline" size={16} color={customTime ? "#FFFFFF" : colors.onSurface} />
              <TextInput
                value={customTime}
                onChangeText={onCustomTime}
                placeholder={t(lang, "mesa_other_time")}
                placeholderTextColor={colors.muted}
                keyboardType="numbers-and-punctuation"
                maxLength={5}
                style={[styles.customInput, !!customTime && { color: "#FFFFFF" }]}
                testID="mesa-custom-time"
              />
            </View>
          </View>

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_seats_total")}</Text>
          <View style={styles.stepper}>
            <Pressable onPress={() => setSeats((s) => Math.max(2, s - 1))} style={styles.stepBtn} testID="seats-minus"><Ionicons name="remove" size={20} color={colors.onSurface} /></Pressable>
            <Text style={styles.stepVal}>{seats}</Text>
            <Pressable onPress={() => setSeats((s) => Math.min(20, s + 1))} style={styles.stepBtn} testID="seats-plus"><Ionicons name="add" size={20} color={colors.onSurface} /></Pressable>
          </View>

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_theme")}</Text>
          <DropMenu tone={MESA_TONE} label={theme ? themeName(lang, theme) : t(lang, "mesa_theme_none")} testID="mesa-pick-theme" onPick={setTheme}
            items={[{ key: "", label: t(lang, "mesa_theme_none"), on: !theme }, ...THEMES.map((x) => ({ key: x.key, label: themeName(lang, x.key), on: theme === x.key }))]} />

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_name")}</Text>
          <TextInput value={title} onChangeText={setTitle} style={styles.input} maxLength={60} placeholder={t(lang, "mesa_name_ph")} placeholderTextColor={colors.muted} testID="mesa-name" />

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_langs")}</Text>
          <DropMenu tone={MESA_TONE} multi label={langNames(langs) || t(lang, "mesa_langs_pick")} testID="mesa-pick-langs"
            onPick={(k) => setLangs(langs.includes(k) ? langs.filter((x) => x !== k) : [...langs, k])}
            items={TABLE_LANGS.map((l) => ({ ...l, on: langs.includes(l.key) }))} />

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_budget")}</Text>
          <DropMenu tone={MESA_TONE} label={t(lang, `mesa_budget_${budget}`)} testID="mesa-pick-budget" onPick={(k) => setBudget(Number(k))}
            items={[0, 1, 2, 3].map((n) => ({ key: String(n), label: t(lang, `mesa_budget_${n}`), on: budget === n }))} />

          <Text style={[styles.label, { marginTop: spacing.lg }]}>{t(lang, "mesa_note")}</Text>
          <TextInput value={note} onChangeText={setNote} style={[styles.input, { height: 70, textAlignVertical: "top" }]} multiline placeholder={t(lang, "mesa_note_ph")} placeholderTextColor={colors.muted} testID="mesa-note" />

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

          <View style={styles.disclaimer} testID="mesa-disclaimer">
            <Ionicons name="information-circle-outline" size={18} color={BORDEAUX} />
            <Text style={styles.disclaimerText}>{t(lang, "mesa_host_commit")}</Text>
          </View>
          <View style={{ height: 40 }} />
          </View>
        </ScrollView>
        <View style={styles.stickyBar}>
          {msg && <Text style={styles.errorText} accessibilityRole="alert" testID="mesa-problem">{msg}</Text>}
          <Pressable onPress={save} disabled={saving || !selected} style={[styles.saveBtn, (saving || !selected) && { opacity: 0.5 }]} testID="mesa-save-btn">
            {saving ? <ActivityIndicator color="#fff" /> : <Text style={styles.saveText}>{isEdit ? t(lang, "mesa_save_changes") : t(lang, "mesa_create")}</Text>}
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  eventBox: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: LUCE, borderRadius: 16, padding: spacing.md, marginBottom: spacing.lg },
  disclaimer: { flexDirection: "row", gap: 8, alignItems: "flex-start", backgroundColor: ROSE, borderRadius: 16, padding: 12, marginVertical: 12 },
  disclaimerText: { flex: 1, fontFamily: font(500), fontSize: 13, lineHeight: 18, color: INK },
  container: { flex: 1, backgroundColor: colors.surface },
  headerBar: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: BORDEAUX },
  closeBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  headerTitle: { fontFamily: titleFont(), fontSize: 23, lineHeight: 26, color: "#FFFFFF" },
  picture: { width: "100%", height: 170, backgroundColor: ROSE },
  pictureWide: { maxWidth: 728, height: 300, alignSelf: "center", borderRadius: 24, marginTop: spacing.lg },
  scroll: { padding: spacing.lg, paddingBottom: 120, width: "100%", maxWidth: 760, alignSelf: "center" },
  label: { fontFamily: font(600), fontSize: 16, color: BORDEAUX, marginBottom: spacing.sm },
  restList: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, overflow: "hidden" },
  searchWrap: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 10 },
  searchInput: { flex: 1, fontFamily: font(400), fontSize: 15, color: colors.onSurface, paddingVertical: 0 },
  noResults: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: spacing.sm },
  selectedBox: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.success + "14", borderWidth: 1, borderColor: colors.success + "40", borderRadius: radius.md, padding: spacing.md, marginTop: spacing.sm },
  restRow: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.md, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.divider },
  restRowActive: { backgroundColor: ROSE },
  restName: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  restMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  calBox: { borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, backgroundColor: colors.surfaceSecondary, padding: spacing.md, marginBottom: spacing.md },
  calHead: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginBottom: spacing.sm },
  calTitle: { fontFamily: font(600), fontSize: 16, color: colors.onSurface, textTransform: "capitalize" },
  calGrid: { flexDirection: "row", flexWrap: "wrap" },
  calWeekday: { width: `${100 / 7}%`, textAlign: "center", fontFamily: font(500), fontSize: 12, color: colors.muted, marginBottom: 4, textTransform: "uppercase" },
  calCell: { width: `${100 / 7}%`, alignItems: "center", paddingVertical: 3 },
  calDay: { width: 36, height: 36, borderRadius: 18, alignItems: "center", justifyContent: "center" },
  calDayActive: { backgroundColor: colors.brandPrimary },
  calDayText: { fontFamily: font(500), fontSize: 15, color: colors.onSurfaceTertiary },
  calChosen: { marginTop: spacing.sm, textAlign: "center", fontFamily: font(500), fontSize: 13.5, color: colors.onSurface },
  customPill: { flexDirection: "row", alignItems: "center", gap: 6 },
  customInput: { minWidth: 92, fontFamily: font(500), fontSize: 15, color: colors.onSurface, padding: 0, outlineStyle: "none" } as any,
  dayRow: { flexDirection: "row", gap: spacing.sm, marginBottom: spacing.md },
  dayCard: { flex: 1, alignItems: "center", paddingVertical: spacing.md, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  dayCardActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  dayNum: { fontFamily: font(500), fontSize: 16, color: colors.onSurface },
  dayNumActive: { color: colors.onSurfaceInverse },
  dayLabel: { fontFamily: font(400), fontSize: 10, color: colors.onSurfaceTertiary, marginTop: 2, textTransform: "uppercase" },
  dayLabelActive: { color: colors.onSurfaceInverse, opacity: 0.7 },
  pillsWrap: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  pill: { paddingHorizontal: spacing.lg, minHeight: 44, justifyContent: "center", borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  pillActive: { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
  pillText: { fontFamily: font(500), fontSize: 15, color: colors.onSurfaceTertiary },
  pillTextActive: { color: colors.onBrandPrimary },
  stepper: { flexDirection: "row", alignItems: "center", gap: spacing.lg, alignSelf: "flex-start", backgroundColor: colors.surfaceSecondary, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, padding: 6 },
  stepBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  stepVal: { fontFamily: font(500), fontSize: 18, color: colors.onSurface, minWidth: 28, textAlign: "center" },
  input: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  errorText: { color: colors.error, fontFamily: font(500), fontSize: 14, lineHeight: 20, textAlign: "center", marginBottom: spacing.md },
  localBox: { flexDirection: "row", alignItems: "center", gap: spacing.md, marginTop: spacing.lg, padding: spacing.md, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  localBoxActive: { borderColor: colors.success, backgroundColor: colors.success + "10" },
  localIcon: { width: 38, height: 38, borderRadius: radius.md, backgroundColor: colors.success + "18", alignItems: "center", justifyContent: "center" },
  localTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  localHint: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  stickyBar: { position: "absolute", left: 0, right: 0, bottom: 0, padding: spacing.lg, backgroundColor: colors.surface, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  saveBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, minHeight: 56, justifyContent: "center", alignItems: "center" },
  saveText: { color: colors.onBrandPrimary, fontFamily: font(600), fontSize: 18 },
});
