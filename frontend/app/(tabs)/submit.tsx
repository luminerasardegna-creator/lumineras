import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, TextInput, Pressable,
  ActivityIndicator, KeyboardAvoidingView, Platform,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, moodColor } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedMood, Lang } from "@/src/i18n";

type Mood = { id: string; name_it: string; name_en: string; name_de: string; slug: string };
type Suggestion = { display_name: string; lat: number; lon: number };

const TIME_PRESETS = [
  { key: "mattina", hour: 9 },
  { key: "pomeriggio", hour: 15 },
  { key: "aperitivo", hour: 18 },
  { key: "sera", hour: 21 },
  { key: "tutto_il_giorno", hour: 10 },
];

const daysAhead = (n: number) => {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return d;
};

export default function SubmitScreen() {
  const router = useRouter();
  const { user, lang, apiFetch } = useAuth();
  const [moods, setMoods] = useState<Mood[]>([]);
  const [title, setTitle] = useState("");
  const [desc, setDesc] = useState("");
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [selectedLoc, setSelectedLoc] = useState<Suggestion | null>(null);
  const [dayOffset, setDayOffset] = useState(0);
  const [timePreset, setTimePreset] = useState<string>("aperitivo");
  const [selectedMoods, setSelectedMoods] = useState<string[]>([]);
  const [isFree, setIsFree] = useState(true);
  const [price, setPrice] = useState("");
  const [ticketLink, setTicketLink] = useState("");
  const [imageUrl, setImageUrl] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    (async () => {
      const r = await apiFetch("/api/moods");
      if (r.ok) setMoods(await r.json());
    })();
  }, [apiFetch]);

  useEffect(() => {
    if (!query || query.length < 3 || (selectedLoc && selectedLoc.display_name === query)) {
      setSuggestions([]);
      return;
    }
    const t = setTimeout(async () => {
      const r = await apiFetch(`/api/geo/search?q=${encodeURIComponent(query)}`);
      if (r.ok) setSuggestions(await r.json());
    }, 400);
    return () => clearTimeout(t);
  }, [query, selectedLoc, apiFetch]);

  const toggleMood = (id: string) => {
    setSelectedMoods((prev) => {
      if (prev.includes(id)) return prev.filter((m) => m !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  };

  const submit = async () => {
    if (!user) { router.push("/auth"); return; }
    if (!title || !selectedLoc || selectedMoods.length === 0) {
      setMsg({ ok: false, text: lang === "de" ? "Bitte alle Felder ausfüllen" : lang === "en" ? "Please fill all fields" : "Compila tutti i campi" });
      return;
    }
    setSubmitting(true);
    setMsg(null);
    const preset = TIME_PRESETS.find((p) => p.key === timePreset) || TIME_PRESETS[2];
    const d = daysAhead(dayOffset);
    d.setHours(preset.hour, 0, 0, 0);
    const body = {
      title_it: title,
      description_it: desc,
      start_datetime: d.toISOString(),
      end_datetime: null,
      latitude: selectedLoc.lat,
      longitude: selectedLoc.lon,
      location_name: selectedLoc.display_name.split(",")[0],
      address_complete: selectedLoc.display_name,
      is_free: isFree,
      price: isFree ? null : parseFloat(price) || null,
      ticket_link: ticketLink || null,
      image_url: imageUrl || null,
      mood_ids: selectedMoods,
      time_preset: timePreset,
    };
    const r = await apiFetch("/api/events", { method: "POST", body: JSON.stringify(body) });
    setSubmitting(false);
    if (r.ok) {
      setMsg({ ok: true, text: t(lang, "submit_ok") });
      setTitle(""); setDesc(""); setQuery(""); setSelectedLoc(null); setSelectedMoods([]);
      setIsFree(true); setPrice(""); setTicketLink(""); setImageUrl("");
    } else {
      const err = await r.json().catch(() => ({}));
      setMsg({ ok: false, text: err.detail || "Errore" });
    }
  };

  if (!user) {
    return (
      <SafeAreaView edges={["top"]} style={styles.container} testID="submit-guest">
        <View style={styles.guestBox}>
          <Ionicons name="lock-closed-outline" size={48} color={colors.muted} />
          <Text style={styles.guestTitle}>{t(lang, "login_required")}</Text>
          <Text style={styles.guestHint}>{t(lang, "guest_hint")}</Text>
          <Pressable onPress={() => router.push("/auth")} style={styles.guestBtn} testID="submit-guest-login">
            <Text style={styles.guestBtnText}>{t(lang, "login")}</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="submit-screen">
      <View style={styles.header}>
        <View>
          <Text style={styles.headerTitle}>{t(lang, "submit_title")}</Text>
          <Text style={styles.headerSubtitle}>{t(lang, "submit_hint")}</Text>
        </View>
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <Field label={t(lang, "field_title")}>
            <TextInput value={title} onChangeText={setTitle} style={styles.input} placeholder="Aperitivo al tramonto..." placeholderTextColor={colors.muted} testID="input-title" />
          </Field>

          <Field label={t(lang, "field_desc")}>
            <TextInput value={desc} onChangeText={setDesc} style={[styles.input, { height: 80, textAlignVertical: "top" }]} multiline placeholder="Descrizione breve..." placeholderTextColor={colors.muted} testID="input-desc" />
          </Field>

          <Field label={t(lang, "field_location")}>
            <View>
              <View style={styles.searchWrap}>
                <Ionicons name="search-outline" size={18} color={colors.muted} />
                <TextInput
                  value={query}
                  onChangeText={(v) => { setQuery(v); setSelectedLoc(null); }}
                  style={styles.searchInput}
                  placeholder="Cerca indirizzo, spiaggia, POI..."
                  placeholderTextColor={colors.muted}
                  testID="input-location"
                />
              </View>
              {suggestions.length > 0 && !selectedLoc && (
                <View style={styles.suggestions}>
                  {suggestions.slice(0, 5).map((s, i) => (
                    <Pressable key={i} onPress={() => { setSelectedLoc(s); setQuery(s.display_name); setSuggestions([]); }} style={styles.suggestionRow} testID={`loc-suggestion-${i}`}>
                      <Ionicons name="location-outline" size={16} color={colors.muted} />
                      <Text style={styles.suggestionText} numberOfLines={2}>{s.display_name}</Text>
                    </Pressable>
                  ))}
                </View>
              )}
              {selectedLoc && (
                <View style={styles.locConfirmed}>
                  <Ionicons name="checkmark-circle" size={16} color={colors.success} />
                  <Text style={styles.locConfirmedText} numberOfLines={2}>{selectedLoc.display_name}</Text>
                </View>
              )}
            </View>
          </Field>

          <Field label={t(lang, "field_when")}>
            <View style={styles.dayRow}>
              {[0, 1, 2, 3, 4, 5, 6].map((n) => {
                const d = daysAhead(n);
                const active = dayOffset === n;
                return (
                  <Pressable key={n} onPress={() => setDayOffset(n)} style={[styles.dayCard, active && styles.dayCardActive]} testID={`day-${n}`}>
                    <Text style={[styles.dayNum, active && styles.dayNumActive]}>{d.getDate()}</Text>
                    <Text style={[styles.dayLabel, active && styles.dayLabelActive]}>{d.toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { weekday: "short" })}</Text>
                  </Pressable>
                );
              })}
            </View>
            <View style={styles.timePillsWrap}>
              {TIME_PRESETS.map((p) => {
                const active = timePreset === p.key;
                return (
                  <Pressable key={p.key} onPress={() => setTimePreset(p.key)} style={[styles.timePill, active && styles.timePillActive]} testID={`time-${p.key}`}>
                    <Text style={[styles.timePillText, active && styles.timePillTextActive]}>{t(lang, p.key)}</Text>
                  </Pressable>
                );
              })}
            </View>
          </Field>

          <Field label={t(lang, "field_moods")}>
            <View style={styles.moodGrid}>
              {moods.map((m) => {
                const active = selectedMoods.includes(m.id);
                const c = moodColor(m.id);
                return (
                  <Pressable key={m.id} onPress={() => toggleMood(m.id)} style={[styles.moodItem, active && { borderColor: c, backgroundColor: c + "14" }]} testID={`mood-select-${m.id}`}>
                    <View style={[styles.moodDot, { backgroundColor: c }]} />
                    <Text style={[styles.moodItemText, active && { color: c }]}>{localizedMood(lang as Lang, m)}</Text>
                  </Pressable>
                );
              })}
            </View>
          </Field>

          <Field label={t(lang, "field_price_type")}>
            <View style={styles.segRow}>
              <Pressable onPress={() => setIsFree(true)} style={[styles.segBtn, isFree && styles.segBtnActive]} testID="price-free">
                <Text style={[styles.segText, isFree && styles.segTextActive]}>{t(lang, "is_free")}</Text>
              </Pressable>
              <Pressable onPress={() => setIsFree(false)} style={[styles.segBtn, !isFree && styles.segBtnActive]} testID="price-paid">
                <Text style={[styles.segText, !isFree && styles.segTextActive]}>{t(lang, "is_paid")}</Text>
              </Pressable>
            </View>
            {!isFree && (
              <View style={{ gap: spacing.md, marginTop: spacing.md }}>
                <TextInput value={price} onChangeText={setPrice} style={styles.input} keyboardType="decimal-pad" placeholder={t(lang, "field_price")} placeholderTextColor={colors.muted} testID="input-price" />
                <TextInput value={ticketLink} onChangeText={setTicketLink} style={styles.input} autoCapitalize="none" placeholder={t(lang, "field_ticket")} placeholderTextColor={colors.muted} testID="input-ticket" />
              </View>
            )}
          </Field>

          <Field label={t(lang, "field_image")}>
            <TextInput value={imageUrl} onChangeText={setImageUrl} autoCapitalize="none" style={styles.input} placeholder="https://..." placeholderTextColor={colors.muted} testID="input-image" />
          </Field>

          {msg && (
            <View style={[styles.toast, { backgroundColor: msg.ok ? colors.success : colors.error }]}>
              <Text style={styles.toastText}>{msg.text}</Text>
            </View>
          )}

          <View style={{ height: 40 }} />
        </ScrollView>
        <View style={styles.stickyBar}>
          <Pressable onPress={submit} disabled={submitting} style={[styles.publishBtn, submitting && { opacity: 0.6 }]} testID="publish-btn">
            {submitting ? <ActivityIndicator color="#fff" /> : <Text style={styles.publishText}>{t(lang, "publish")}</Text>}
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
  header: { paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  headerTitle: { fontFamily: font(500), fontSize: 22, color: colors.onSurface },
  headerSubtitle: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: 2 },
  scroll: { padding: spacing.lg, paddingBottom: 120 },
  label: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary, marginBottom: spacing.sm },
  input: {
    backgroundColor: colors.surfaceSecondary,
    borderWidth: 1, borderColor: colors.border,
    borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12,
    fontFamily: font(400), fontSize: 15, color: colors.onSurface,
  },
  searchWrap: {
    flexDirection: "row", alignItems: "center", gap: spacing.sm,
    backgroundColor: colors.surfaceSecondary, borderRadius: radius.md,
    borderWidth: 1, borderColor: colors.border, paddingHorizontal: spacing.md,
  },
  searchInput: { flex: 1, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  suggestions: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, marginTop: spacing.sm, borderWidth: 1, borderColor: colors.border },
  suggestionRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, padding: spacing.md, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.divider },
  suggestionText: { fontFamily: font(400), fontSize: 13, color: colors.onSurface, flex: 1 },
  locConfirmed: { flexDirection: "row", alignItems: "center", gap: spacing.sm, marginTop: spacing.sm, padding: spacing.md, backgroundColor: colors.success + "18", borderRadius: radius.md },
  locConfirmedText: { fontFamily: font(500), fontSize: 12, color: colors.success, flex: 1 },
  dayRow: { flexDirection: "row", gap: spacing.sm, marginBottom: spacing.md },
  dayCard: {
    flex: 1, alignItems: "center", paddingVertical: spacing.md,
    borderRadius: radius.md, borderWidth: 1, borderColor: colors.border,
    backgroundColor: colors.surfaceSecondary,
  },
  dayCardActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  dayNum: { fontFamily: font(500), fontSize: 16, color: colors.onSurface },
  dayNumActive: { color: colors.onSurfaceInverse },
  dayLabel: { fontFamily: font(400), fontSize: 10, color: colors.onSurfaceTertiary, marginTop: 2, textTransform: "uppercase" },
  dayLabelActive: { color: colors.onSurfaceInverse, opacity: 0.7 },
  timePillsWrap: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  timePill: { paddingHorizontal: spacing.lg, paddingVertical: 8, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  timePillActive: { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
  timePillText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  timePillTextActive: { color: colors.onBrandPrimary },
  moodGrid: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  moodItem: {
    flexDirection: "row", alignItems: "center", gap: spacing.sm,
    paddingHorizontal: spacing.md, paddingVertical: spacing.sm,
    borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary,
  },
  moodDot: { width: 10, height: 10, borderRadius: 5 },
  moodItemText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  segRow: { flexDirection: "row", backgroundColor: colors.surfaceTertiary, borderRadius: radius.pill, padding: 4 },
  segBtn: { flex: 1, paddingVertical: 10, borderRadius: radius.pill, alignItems: "center" },
  segBtnActive: { backgroundColor: colors.surfaceSecondary },
  segText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  segTextActive: { color: colors.onSurface },
  stickyBar: {
    position: "absolute", left: 0, right: 0, bottom: 82,
    padding: spacing.lg, backgroundColor: colors.surface,
    borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border,
  },
  publishBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center" },
  publishText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 15 },
  guestBox: { flex: 1, alignItems: "center", justifyContent: "center", padding: spacing.xl, gap: spacing.md },
  guestTitle: { fontFamily: font(500), fontSize: 18, color: colors.onSurface },
  guestHint: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, textAlign: "center" },
  guestBtn: { backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.xl, paddingVertical: spacing.md, borderRadius: radius.pill, marginTop: spacing.md },
  guestBtnText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 14 },
  toast: { padding: spacing.md, borderRadius: radius.md, marginTop: spacing.md },
  toastText: { color: "#fff", fontFamily: font(500), fontSize: 13, textAlign: "center" },
});
