import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, TextInput, Pressable,
  ActivityIndicator, KeyboardAvoidingView, Platform,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { Redirect, useRouter } from "expo-router";
import { colors, spacing, radius, font, moodColor, titleFont, INK, LIME, HEAD_SOFT, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedMood, Lang } from "@/src/i18n";
import EventWhen from "@/src/components/EventWhen";
import { isoDay } from "@/src/components/MonthCalendar";
import { When, startOf, endOf, presetOf } from "@/src/eventTime";
import { placeName, tidyAddress } from "@/src/places";
import { openOut } from "@/src/open-out";
import { privacyUrl } from "@/src/site-pages";

type Mood = { id: string; name_it: string; name_en: string; name_de: string; slug: string };
type Suggestion = { display_name: string; lat: number; lon: number };

export default function CreateEventScreen() {
  const router = useRouter();
  const { user, lang, apiFetch, loading: checking } = useAuth();
  const [moods, setMoods] = useState<Mood[]>([]);
  const [title, setTitle] = useState("");
  const [desc, setDesc] = useState("");
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [selectedLoc, setSelectedLoc] = useState<Suggestion | null>(null);
  const [place, setPlace] = useState("");
  const [when, setWhen] = useState<When>(() => ({ date: isoDay(new Date()), time: "", allDay: false, endDate: null }));
  const [selectedMoods, setSelectedMoods] = useState<string[]>([]);
  const [isFree, setIsFree] = useState(true);
  const [price, setPrice] = useState("");
  const [ticketLink, setTicketLink] = useState("");
  const [mail, setMail] = useState<string | null>(null);   // null: not touched, the email of the account
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    (async () => { const r = await apiFetch("/api/moods"); if (r.ok) setMoods(await r.json()); })();
  }, [apiFetch]);

  useEffect(() => {
    if (!query || query.length < 3 || (selectedLoc && selectedLoc.display_name === query)) { setSuggestions([]); return; }
    const tm = setTimeout(async () => {
      const r = await apiFetch(`/api/geo/search?q=${encodeURIComponent(query)}`);
      if (r.ok) setSuggestions((await r.json()).map((s: Suggestion) => ({ ...s, display_name: tidyAddress(s.display_name) })));
    }, 400);
    return () => clearTimeout(tm);
  }, [query, selectedLoc, apiFetch]);

  const toggleMood = (id: string) => {
    setSelectedMoods((prev) => {
      if (prev.includes(id)) return prev.filter((m) => m !== id);
      if (prev.length >= 2) return [prev[1], id];
      return [...prev, id];
    });
  };

  const asksContact = user?.role !== "admin";
  const contactMail = (mail ?? user?.email ?? "").trim();

  const leave = () => (router.canGoBack() ? router.back() : router.replace("/discover"));

  const submit = async () => {
    const start = startOf(when);
    const missing = title.trim().length < 2 ? "ev_miss_title" : !selectedLoc ? "ev_miss_place" : !start ? "ev_miss_time"
      : selectedMoods.length === 0 ? "ev_miss_mood"
      : !ticketLink.trim() ? "ev_miss_link"
      : asksContact && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(contactMail) ? "ev_bad_mail" : null;
    if (missing || !selectedLoc || !start) {
      setMsg({ ok: false, text: t(lang, missing || "ev_miss_place") });
      return;
    }
    setSubmitting(true);
    setMsg(null);
    const body = {
      title_it: title.trim(), description_it: desc.trim(),
      start_datetime: start.toISOString(), end_datetime: endOf(when)?.toISOString() ?? null,
      latitude: selectedLoc.lat, longitude: selectedLoc.lon,
      location_name: place.trim() || placeName(selectedLoc.display_name),
      address_complete: selectedLoc.display_name,
      is_free: isFree, price: isFree ? null : parseFloat(price.replace(",", ".")) || null,
      ticket_link: ticketLink.trim() || null,
      mood_ids: selectedMoods, time_preset: presetOf(when),
      ...(asksContact ? { contact_email: contactMail } : {}),
    };
    const r = await apiFetch("/api/events", { method: "POST", body: JSON.stringify(body) }).catch(() => null);
    setSubmitting(false);
    if (!r) { setMsg({ ok: false, text: t(lang, "pwd_error") }); return; }
    if (r.ok) {
      setMsg({ ok: true, text: t(lang, "submit_ok") });
      setWhen({ date: isoDay(new Date()), time: "", allDay: false, endDate: null });
      setTitle(""); setDesc(""); setQuery(""); setSelectedLoc(null); setPlace(""); setSelectedMoods([]);
      setIsFree(true); setPrice(""); setTicketLink("");
    } else {
      const err = await r.json().catch(() => ({}));
      setMsg({ ok: false, text: typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail || "").includes("ticket_link") ? t(lang, "ev_bad_link")
        : JSON.stringify(err.detail || "").includes("contact_email") ? t(lang, "ev_bad_mail") : t(lang, "pwd_error") });
    }
  };

  if (!user && checking) return <SafeAreaView style={styles.container} />;   // opened from the website: the login is being checked
  if (!user) return <Redirect href="/auth?next=/create-event" />;

  if (msg?.ok) {
    return (
      <SafeAreaView style={styles.container} testID="event-sent">
        <View style={styles.sent}>
          <Ionicons name="checkmark-circle" size={56} color={colors.success} />
          <Text style={styles.sentTitle} accessibilityRole="header">{t(lang, "sent_title")}</Text>
          <Text style={styles.sentText}>{t(lang, user.role === "admin" ? "sent_online" : "sent_text")}</Text>
          <Pressable onPress={leave} style={[styles.publishBtn, styles.sentBtn]} accessibilityRole="button" testID="sent-done"><Text style={styles.publishText}>{t(lang, "nf_go")}</Text></Pressable>
          <Pressable onPress={() => setMsg(null)} style={styles.sentMore} accessibilityRole="button" testID="sent-more"><Text style={styles.noteLink}>{t(lang, "sent_more")}</Text></Pressable>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container} testID="create-event-screen">
      <View style={styles.headerBar}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.closeBtn} testID="create-close"><Ionicons name="close" size={22} color={colors.onSurface} /></Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.headerTitle}>{t(lang, "submit_title")}</Text>
          <Text style={styles.headerSubtitle}>{t(lang, "ev_review")}</Text>
        </View>
        <View style={{ width: 40 }} />
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <Field label={t(lang, "field_title")}>
            <TextInput value={title} onChangeText={setTitle} style={styles.input} placeholder={t(lang, "ph_title")} placeholderTextColor={colors.muted} testID="input-title" />
          </Field>

          <Field label={t(lang, "field_desc")}>
            <TextInput value={desc} onChangeText={setDesc} style={[styles.input, { height: 80, textAlignVertical: "top" }]} multiline placeholder={t(lang, "ph_desc")} placeholderTextColor={colors.muted} testID="input-desc" />
          </Field>

          <Field label={t(lang, "field_location")}>
            <View>
              <View style={styles.searchWrap}>
                <Ionicons name="search-outline" size={18} color={colors.muted} />
                <TextInput value={query} onChangeText={(v) => { setQuery(v); setSelectedLoc(null); }} style={styles.searchInput} placeholder={t(lang, "ph_where")} placeholderTextColor={colors.muted} testID="input-location" />
              </View>
              {suggestions.length > 0 && !selectedLoc && (
                <View style={styles.suggestions}>
                  {suggestions.slice(0, 5).map((s, i) => (
                    <Pressable key={i} onPress={() => { setSelectedLoc(s); setPlace(placeName(s.display_name)); setQuery(s.display_name); setSuggestions([]); }} style={styles.suggestionRow} testID={`loc-suggestion-${i}`}>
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

          {selectedLoc && (
            <Field label={t(lang, "field_place_name")}>
              <TextInput value={place} onChangeText={setPlace} style={styles.input} placeholder={placeName(selectedLoc.display_name)} placeholderTextColor={colors.muted} testID="input-place-name" />
            </Field>
          )}

          <Field label={t(lang, "field_when")}>
            <EventWhen value={when} onChange={setWhen} lang={lang} />
          </Field>

          <Field label={t(lang, "field_moods")}>
            <View style={styles.moodGrid}>
              {moods.map((m) => {
                const active = selectedMoods.includes(m.id); const c = moodColor(m.id);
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
              <Pressable onPress={() => setIsFree(true)} style={[styles.segBtn, isFree && styles.segBtnActive]} testID="price-free"><Text style={[styles.segText, isFree && styles.segTextActive]}>{t(lang, "is_free")}</Text></Pressable>
              <Pressable onPress={() => setIsFree(false)} style={[styles.segBtn, !isFree && styles.segBtnActive]} testID="price-paid"><Text style={[styles.segText, !isFree && styles.segTextActive]}>{t(lang, "is_paid")}</Text></Pressable>
            </View>
            {!isFree && (
              <View style={{ gap: spacing.md, marginTop: spacing.md }}>
                <TextInput value={price} onChangeText={setPrice} style={styles.input} keyboardType="decimal-pad" placeholder={t(lang, "field_price")} placeholderTextColor={colors.muted} testID="input-price" />
              </View>
            )}
          </Field>

          <Field label={t(lang, "ev_link")}>
            <TextInput value={ticketLink} onChangeText={setTicketLink} style={styles.input} autoCapitalize="none" autoCorrect={false} keyboardType="url" placeholder="www..." placeholderTextColor={colors.muted} testID="input-ticket" />
            <Text style={[styles.note, { marginTop: spacing.sm }]}>{t(lang, "ev_link_note")}</Text>
          </Field>

          {asksContact && (
            <Field label={t(lang, "ev_contact_mail")}>
              <View style={{ gap: spacing.sm }}>
                <View style={styles.searchWrap}>
                  <Ionicons name="mail-outline" size={18} color={colors.muted} />
                  <TextInput value={mail ?? user.email} onChangeText={setMail} style={styles.searchInput} autoCapitalize="none" autoCorrect={false} keyboardType="email-address" autoComplete="email" accessibilityLabel={t(lang, "ev_contact_mail")} placeholder="nome@esempio.it" placeholderTextColor={colors.muted} testID="input-contact-mail" />
                </View>
                <Text style={styles.note}>{t(lang, "ev_contact_note")} <Text onPress={() => openOut(privacyUrl(lang))} style={styles.noteLink} accessibilityRole="link">{t(lang, "privacy_link")}</Text></Text>
              </View>
            </Field>
          )}

          <View style={{ height: 40 }} />
        </ScrollView>
        <View style={styles.stickyBar}>
          {msg && <Text style={styles.problem} accessibilityRole="alert" testID="create-problem">{msg.text}</Text>}
          <Pressable onPress={submit} disabled={submitting} style={[styles.publishBtn, submitting && { opacity: 0.6 }]} testID="publish-btn">
            {submitting ? <ActivityIndicator color="#fff" /> : <Text style={styles.publishText}>{t(lang, "ev_send")}</Text>}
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
  headerBar: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  closeBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  headerTitle: { fontFamily: titleFont(), fontSize: 23, lineHeight: 26, color: INK },
  headerSubtitle: { fontFamily: mottoFont(), fontSize: 14, color: HEAD_SOFT, marginTop: 2 },
  scroll: { padding: spacing.lg, paddingBottom: 120, width: "100%", maxWidth: 760, alignSelf: "center" },
  label: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary, marginBottom: spacing.sm },
  input: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  searchWrap: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, paddingHorizontal: spacing.md },
  searchInput: { flex: 1, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  note: { fontFamily: font(400), fontSize: 13, lineHeight: 19, color: colors.onSurfaceTertiary },
  noteLink: { fontFamily: font(500), color: colors.brandPrimary, textDecorationLine: "underline" },
  suggestions: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, marginTop: spacing.sm, borderWidth: 1, borderColor: colors.border },
  suggestionRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, padding: spacing.md, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.divider },
  suggestionText: { fontFamily: font(400), fontSize: 13, color: colors.onSurface, flex: 1 },
  locConfirmed: { flexDirection: "row", alignItems: "center", gap: spacing.sm, marginTop: spacing.sm, padding: spacing.md, backgroundColor: colors.success + "18", borderRadius: radius.md },
  locConfirmedText: { fontFamily: font(500), fontSize: 12, color: colors.success, flex: 1 },
  moodGrid: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  moodItem: { flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  moodDot: { width: 10, height: 10, borderRadius: 5 },
  moodItemText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  segRow: { flexDirection: "row", backgroundColor: colors.surfaceTertiary, borderRadius: radius.pill, padding: 4 },
  segBtn: { flex: 1, paddingVertical: 10, borderRadius: radius.pill, alignItems: "center" },
  segBtnActive: { backgroundColor: colors.surfaceSecondary },
  segText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  segTextActive: { color: colors.onSurface },
  imgPreview: { width: "100%", height: 140, borderRadius: radius.md, backgroundColor: colors.surfaceTertiary, marginBottom: spacing.sm },
  uploadOverlay: { position: "absolute", left: 0, right: 0, top: 0, height: 140, borderRadius: radius.md, backgroundColor: "rgba(0,0,0,0.45)", alignItems: "center", justifyContent: "center" },
  photoRow: { flexDirection: "row", gap: spacing.sm },
  photoBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, paddingVertical: 12, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  photoBtnText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  settingsBtn: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: spacing.sm },
  settingsText: { fontFamily: font(500), fontSize: 12, color: colors.brandPrimary },
  stickyBar: { position: "absolute", left: 0, right: 0, bottom: 0, padding: spacing.lg, backgroundColor: colors.surface, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  publishBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center" },
  publishText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 15 },
  problem: { color: colors.error, fontFamily: font(600), fontSize: 14, lineHeight: 20, textAlign: "center", marginBottom: spacing.md },
  sent: { flex: 1, alignItems: "center", justifyContent: "center", padding: spacing.xl, width: "100%", maxWidth: 480, alignSelf: "center" },
  sentTitle: { fontFamily: titleFont(700), fontSize: 30, lineHeight: 37, color: INK, marginTop: spacing.lg, textAlign: "center" },
  sentText: { fontFamily: font(400), fontSize: 16, lineHeight: 24, color: colors.onSurface, marginTop: spacing.md, textAlign: "center" },
  sentBtn: { alignSelf: "stretch", marginTop: spacing.xl },
  sentMore: { minHeight: 44, justifyContent: "center", marginTop: spacing.sm },
});
