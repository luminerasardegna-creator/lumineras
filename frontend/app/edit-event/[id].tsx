import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, TextInput, Pressable,
  ActivityIndicator, KeyboardAvoidingView, Platform,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, moodColor, INK, titleFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedMood, Lang } from "@/src/i18n";
import EventWhen from "@/src/components/EventWhen";
import EventSender, { Sender } from "@/src/components/EventSender";
import { isoDay } from "@/src/components/MonthCalendar";
import { When, startOf, endOf, presetOf } from "@/src/eventTime";
import { placeName, tidyAddress } from "@/src/places";

type Mood = { id: string; name_it: string; name_en: string; name_de: string; slug: string };
type Suggestion = { display_name: string; lat: number; lon: number };

export default function EditEventScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch } = useAuth();

  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [saving, setSaving] = useState(false);
  const [moods, setMoods] = useState<Mood[]>([]);

  const [title, setTitle] = useState("");
  const [desc, setDesc] = useState("");
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [coords, setCoords] = useState<{ lat: number; lon: number } | null>(null);
  const [addr, setAddr] = useState("");
  const [place, setPlace] = useState("");
  const [when, setWhen] = useState<When>(() => ({ date: isoDay(new Date()), time: "", allDay: false, endDate: null }));
  const [loadedWhen, setLoadedWhen] = useState<{ start: string; end: string | null; endDate: string | null; preset: string | null; key: string } | null>(null);
  const [selectedMoods, setSelectedMoods] = useState<string[]>([]);
  const [isFree, setIsFree] = useState(true);
  const [price, setPrice] = useState("");
  const [ticketLink, setTicketLink] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");   // imported events already have the link of their source
  const [msg, setMsg] = useState<string | null>(null);
  const [sender, setSender] = useState<Sender | null>(null);

  useEffect(() => {
    let gone = false;
    apiFetch(`/api/admin/events/${id}/sender`).then((r) => (r.ok ? r.json() : null)).then((d) => { if (!gone) setSender(d); }).catch(() => {});
    return () => { gone = true; };
  }, [id, apiFetch]);

  useEffect(() => {
    let gone = false;
    setLoading(true);
    setFailed(false);
    (async () => {
      const [ev, mo] = await Promise.all([apiFetch(`/api/events/${id}`), apiFetch(`/api/moods`)]);
      if (!ev.ok) throw new Error(`event ${ev.status}`);
      const e = await ev.json();
      const list = mo.ok ? await mo.json() : [];
      if (!gone) {
        setMoods(list);
        setTitle(e.title_it || "");
        setDesc(e.description_it || "");
        setPlace(e.location_name || "");
        setQuery(e.address_complete || "");
        setAddr(e.address_complete || "");
        setCoords({ lat: e.latitude, lon: e.longitude });
        const s = e.start_datetime ? new Date(e.start_datetime) : new Date();
        const endDay = e.end_datetime ? isoDay(new Date(e.end_datetime)) : null;
        const w: When = {
          date: isoDay(s),
          time: `${String(s.getHours()).padStart(2, "0")}:${String(s.getMinutes()).padStart(2, "0")}`,
          allDay: e.time_preset === "tutto_il_giorno",
          endDate: endDay && endDay > isoDay(s) ? endDay : null,
        };
        setWhen(w);
        setLoadedWhen({ start: s.toISOString(), end: e.end_datetime || null, endDate: w.endDate, preset: e.time_preset || null, key: `${w.date}|${w.time}|${w.allDay}` });
        setSelectedMoods(e.mood_ids || []);
        setIsFree(!!e.is_free);
        setPrice(e.price != null ? String(e.price) : "");
        setTicketLink(e.ticket_link || "");
        setSourceUrl(e.source_url || "");
      }
    })().catch(() => { if (!gone) setFailed(true); }).finally(() => { if (!gone) setLoading(false); });
    return () => { gone = true; };
  }, [id, apiFetch, attempt]);

  useEffect(() => {
    if (!query || query.length < 3 || query === addr) { setSuggestions([]); return; }
    const tm = setTimeout(async () => {
      const r = await apiFetch(`/api/geo/search?q=${encodeURIComponent(query)}`);
      if (r.ok) setSuggestions((await r.json()).map((s: Suggestion) => ({ ...s, display_name: tidyAddress(s.display_name) })));
    }, 400);
    return () => clearTimeout(tm);
  }, [query, addr, apiFetch]);

  const toggleMood = (mid: string) => {
    setSelectedMoods((prev) => {
      if (prev.includes(mid)) return prev.filter((m) => m !== mid);
      if (prev.length >= 2) return [prev[1], mid];
      return [...prev, mid];
    });
  };

  const save = async (thenApprove: boolean) => {
    // day and time not touched: keep exactly what the event had
    const sameStart = !!loadedWhen && loadedWhen.key === `${when.date}|${when.time}|${when.allDay}`;
    const start = sameStart && loadedWhen ? new Date(loadedWhen.start) : startOf(when);
    if (!start) { setMsg(t(lang, "ev_miss_time")); return; }
    let end = loadedWhen && when.endDate === loadedWhen.endDate ? loadedWhen.end : endOf(when)?.toISOString() ?? null;
    if (end && new Date(end) < start) end = null;
    if (thenApprove && !ticketLink.trim() && !sourceUrl) { setMsg(t(lang, "ev_miss_link")); return; }
    setSaving(true);
    setMsg(null);
    const body: any = {
      title_it: title,
      description_it: desc,
      start_datetime: start.toISOString(),
      end_datetime: end,
      location_name: place.trim() || placeName(query),
      address_complete: query.trim(),
      is_free: isFree,
      price: isFree ? null : parseFloat(price) || null,
      ticket_link: ticketLink.trim() || null,
      mood_ids: selectedMoods,
      time_preset: sameStart && loadedWhen ? loadedWhen.preset : presetOf(when),
    };
    if (coords) { body.latitude = coords.lat; body.longitude = coords.lon; }

    try {
      const r = await apiFetch(`/api/admin/events/${id}`, { method: "PATCH", body: JSON.stringify(body) });
      if (!r.ok) {
        const err = await r.json().catch(() => ({}));
        setMsg(typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail || "").includes("ticket_link") ? t(lang, "ev_bad_link") : "Errore salvataggio");
        return;
      }
      if (thenApprove) {
        const a = await apiFetch(`/api/admin/events/${id}/moderate`, { method: "POST", body: JSON.stringify({ action: "approve" }) });
        if (!a.ok) { setMsg("Modifiche salvate, ma l'evento non è stato approvato. Riprova."); return; }
      }
    } catch {
      setMsg("Il server non risponde. Controlla la connessione e riprova.");
      return;
    } finally {
      setSaving(false);
    }
    (router.canGoBack() ? router.back() : router.replace("/discover"));
  };

  if (loading) {
    return <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>;
  }

  if (failed) {
    return (
      <View style={[styles.center, { padding: spacing.xl, gap: spacing.md }]} testID="edit-failed">
        <Text style={[styles.suggestionText, { flex: 0, fontSize: 15, textAlign: "center" }]}>Non riesco ad aprire questo evento. Controlla la connessione e riprova.</Text>
        <Pressable onPress={() => setAttempt((n) => n + 1)} style={[styles.approveBtn, { flexGrow: 0, flexShrink: 0, flexBasis: "auto", paddingHorizontal: 28 }]} testID="edit-retry"><Text style={styles.approveText}>Riprova</Text></Pressable>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/admin"))} style={[styles.saveBtn, { flexGrow: 0, flexShrink: 0, flexBasis: "auto", paddingHorizontal: 28 }]}><Text style={styles.saveText}>Torna indietro</Text></Pressable>
      </View>
    );
  }

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="edit-event-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="edit-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title}>Modifica bozza</Text>
        <View style={{ width: 40 }} />
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">

          {sender && <View style={{ marginBottom: spacing.lg }}><EventSender sender={sender} title={title} /></View>}

          <Field label={t(lang, "field_title")}>
            <TextInput value={title} onChangeText={setTitle} style={styles.input} testID="edit-title" />
          </Field>

          <Field label={t(lang, "field_desc")}>
            <TextInput value={desc} onChangeText={setDesc} style={[styles.input, { height: 80, textAlignVertical: "top" }]} multiline testID="edit-desc" />
          </Field>

          <Field label={t(lang, "field_place_name")}>
            <TextInput value={place} onChangeText={setPlace} style={styles.input} testID="edit-place-name" />
          </Field>

          <Field label={t(lang, "field_location")}>
            <View style={styles.searchWrap}>
              <Ionicons name="search-outline" size={18} color={colors.muted} />
              <TextInput value={query} onChangeText={(v) => { setQuery(v); }} style={styles.searchInput} testID="edit-location" />
            </View>
            {suggestions.length > 0 && (
              <View style={styles.suggestions}>
                {suggestions.slice(0, 5).map((s, i) => (
                  <Pressable key={i} onPress={() => { if (!place.trim() || place === placeName(addr)) setPlace(placeName(s.display_name)); setQuery(s.display_name); setAddr(s.display_name); setCoords({ lat: s.lat, lon: s.lon }); setSuggestions([]); }} style={styles.suggestionRow} testID={`edit-loc-suggestion-${i}`}>
                    <Ionicons name="location-outline" size={16} color={colors.muted} />
                    <Text style={styles.suggestionText} numberOfLines={2}>{s.display_name}</Text>
                  </Pressable>
                ))}
              </View>
            )}
            {coords && (
              <Text style={styles.coordHint}>📍 {coords.lat.toFixed(4)}, {coords.lon.toFixed(4)}</Text>
            )}
          </Field>

          <Field label={t(lang, "field_when")}>
            <EventWhen value={when} onChange={setWhen} lang={lang} />
          </Field>

          <Field label={t(lang, "field_moods")}>
            <View style={styles.moodGrid}>
              {moods.map((m) => {
                const active = selectedMoods.includes(m.id);
                const c = moodColor(m.id);
                return (
                  <Pressable key={m.id} onPress={() => toggleMood(m.id)} style={[styles.moodItem, active && { borderColor: c, backgroundColor: c + "14" }]} testID={`edit-mood-${m.id}`}>
                    <View style={[styles.moodDot, { backgroundColor: c }]} />
                    <Text style={[styles.moodItemText, active && { color: c }]}>{localizedMood(lang as Lang, m)}</Text>
                  </Pressable>
                );
              })}
            </View>
          </Field>

          <Field label={t(lang, "field_price_type")}>
            <View style={styles.segRow}>
              <Pressable onPress={() => setIsFree(true)} style={[styles.segBtn, isFree && styles.segBtnActive]} testID="edit-price-free">
                <Text style={[styles.segText, isFree && styles.segTextActive]}>{t(lang, "is_free")}</Text>
              </Pressable>
              <Pressable onPress={() => setIsFree(false)} style={[styles.segBtn, !isFree && styles.segBtnActive]} testID="edit-price-paid">
                <Text style={[styles.segText, !isFree && styles.segTextActive]}>{t(lang, "is_paid")}</Text>
              </Pressable>
            </View>
            {!isFree && (
              <View style={{ gap: spacing.md, marginTop: spacing.md }}>
                <TextInput value={price} onChangeText={setPrice} style={styles.input} keyboardType="decimal-pad" placeholder={t(lang, "field_price")} placeholderTextColor={colors.muted} testID="edit-price" />
              </View>
            )}
          </Field>

          <Field label={t(lang, "ev_link")}>
            <TextInput value={ticketLink} onChangeText={setTicketLink} style={styles.input} autoCapitalize="none" autoCorrect={false} keyboardType="url" placeholder="www..." placeholderTextColor={colors.muted} testID="edit-ticket" />
            {!ticketLink.trim() && <Text style={styles.coordHint}>{sourceUrl ? `C'è già il link della fonte: ${sourceUrl}` : "Senza link puoi salvare le modifiche, ma non approvare l'evento."}</Text>}
          </Field>

          {msg && <Text style={styles.errorText}>{msg}</Text>}
          <View style={{ height: 40 }} />
        </ScrollView>

        <View style={styles.stickyBar}>
          <Pressable onPress={() => save(false)} disabled={saving} style={[styles.saveBtn, saving && { opacity: 0.6 }]} testID="edit-save-btn">
            <Text style={styles.saveText}>Salva</Text>
          </Pressable>
          <Pressable onPress={() => save(true)} disabled={saving} style={[styles.approveBtn, saving && { opacity: 0.6 }]} testID="edit-save-approve-btn">
            {saving ? <ActivityIndicator color="#fff" /> : <Text style={styles.approveText}>Salva e approva</Text>}
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const Field = ({ label, children }: { label: string; children: React.ReactNode }) => (
  <View style={{ marginBottom: spacing.lg }}>
    <Text style={styles.label}>{label}</Text>
    {children}
  </View>
);

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  center: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  scroll: { padding: spacing.lg, paddingBottom: 120 },
  preview: { width: "100%", height: 160, borderRadius: radius.lg, backgroundColor: colors.surfaceTertiary, marginBottom: spacing.lg },
  uploadOverlay: { position: "absolute", left: 0, right: 0, top: 0, height: 160, borderRadius: radius.lg, backgroundColor: "rgba(0,0,0,0.45)", alignItems: "center", justifyContent: "center", gap: 6 },
  uploadText: { fontFamily: font(500), fontSize: 13, color: "#fff" },
  previewEmpty: { alignItems: "center", justifyContent: "center", gap: spacing.sm },
  previewEmptyText: { fontFamily: font(400), fontSize: 12, color: colors.muted },
  label: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary, marginBottom: spacing.sm },
  input: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  searchWrap: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, paddingHorizontal: spacing.md },
  searchInput: { flex: 1, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  suggestions: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, marginTop: spacing.sm, borderWidth: 1, borderColor: colors.border },
  suggestionRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, padding: spacing.md, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.divider },
  suggestionText: { fontFamily: font(400), fontSize: 13, color: colors.onSurface, flex: 1 },
  coordHint: { fontFamily: font(400), fontSize: 11, color: colors.onSurfaceTertiary, marginTop: spacing.sm },
  dateRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.sm, marginBottom: spacing.md },
  dateArrow: { width: 36, height: 36, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  dateText: { flex: 1, textAlign: "center", fontFamily: font(500), fontSize: 14, color: colors.onSurface, textTransform: "capitalize" },
  timePillsWrap: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  timePill: { paddingHorizontal: spacing.lg, paddingVertical: 8, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  timePillActive: { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
  timePillText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  timePillTextActive: { color: colors.onBrandPrimary },
  moodGrid: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  moodItem: { flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  moodDot: { width: 10, height: 10, borderRadius: 5 },
  moodItemText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  segRow: { flexDirection: "row", backgroundColor: colors.surfaceTertiary, borderRadius: radius.pill, padding: 4 },
  segBtn: { flex: 1, paddingVertical: 10, borderRadius: radius.pill, alignItems: "center" },
  segBtnActive: { backgroundColor: colors.surfaceSecondary },
  segText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  segTextActive: { color: colors.onSurface },
  errorText: { color: colors.error, fontFamily: font(500), fontSize: 13, marginTop: spacing.sm },
  photoRow: { flexDirection: "row", gap: spacing.sm },
  photoBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, paddingVertical: 12, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  photoBtnText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  settingsBtn: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: spacing.sm },
  settingsText: { fontFamily: font(500), fontSize: 12, color: colors.brandPrimary },
  stickyBar: { position: "absolute", left: 0, right: 0, bottom: 0, flexDirection: "row", gap: spacing.md, padding: spacing.lg, backgroundColor: colors.surface, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  saveBtn: { flex: 1, borderWidth: 1, borderColor: colors.borderStrong, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center" },
  saveText: { color: colors.onSurface, fontFamily: font(500), fontSize: 15 },
  approveBtn: { flex: 2, backgroundColor: colors.success, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center" },
  approveText: { color: "#fff", fontFamily: font(500), fontSize: 15 },
});
