import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, TextInput, Pressable,
  ActivityIndicator, KeyboardAvoidingView, Platform,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, moodColor } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedMood, Lang } from "@/src/i18n";
import { pickFromGallery, takePhoto, uploadImage, openAppSettings, cameraSupported } from "@/src/image-picker";

type Mood = { id: string; name_it: string; name_en: string; name_de: string; slug: string };
type Suggestion = { display_name: string; lat: number; lon: number };

const TIME_PRESETS = [
  { key: "mattina", hour: 9 },
  { key: "pomeriggio", hour: 15 },
  { key: "aperitivo", hour: 18 },
  { key: "sera", hour: 21 },
  { key: "tutto_il_giorno", hour: 10 },
];

export default function EditEventScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch, token } = useAuth();

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [moods, setMoods] = useState<Mood[]>([]);

  const [title, setTitle] = useState("");
  const [desc, setDesc] = useState("");
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [coords, setCoords] = useState<{ lat: number; lon: number } | null>(null);
  const [addr, setAddr] = useState("");
  const [startDate, setStartDate] = useState<Date>(new Date());
  const [timePreset, setTimePreset] = useState<string>("aperitivo");
  const [selectedMoods, setSelectedMoods] = useState<string[]>([]);
  const [isFree, setIsFree] = useState(true);
  const [price, setPrice] = useState("");
  const [ticketLink, setTicketLink] = useState("");
  const [imageUrl, setImageUrl] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [permBlocked, setPermBlocked] = useState(false);
  const [uploading, setUploading] = useState(false);

  const handlePicked = async (uri: string) => {
    setPermBlocked(false);
    setImageUrl(uri);
    setUploading(true);
    const hosted = await uploadImage(uri, token);
    setUploading(false);
    if (hosted) setImageUrl(hosted);
    else setMsg("Upload immagine non riuscito");
  };
  const onPickGallery = async () => {
    const res = await pickFromGallery();
    if (res.uri) await handlePicked(res.uri);
    else if (res.blocked) setPermBlocked(true);
  };
  const onTakePhoto = async () => {
    const res = await takePhoto();
    if (res.uri) await handlePicked(res.uri);
    else if (res.blocked) setPermBlocked(true);
  };

  useEffect(() => {
    (async () => {
      const [ev, mo] = await Promise.all([apiFetch(`/api/events/${id}`), apiFetch(`/api/moods`)]);
      if (mo.ok) setMoods(await mo.json());
      if (ev.ok) {
        const e = await ev.json();
        setTitle(e.title_it || "");
        setDesc(e.description_it || "");
        setQuery(e.location_name || "");
        setAddr(e.address_complete || "");
        setCoords({ lat: e.latitude, lon: e.longitude });
        setStartDate(e.start_datetime ? new Date(e.start_datetime) : new Date());
        setTimePreset(e.time_preset || "aperitivo");
        setSelectedMoods(e.mood_ids || []);
        setIsFree(!!e.is_free);
        setPrice(e.price != null ? String(e.price) : "");
        setTicketLink(e.ticket_link || "");
        setImageUrl(e.image_url || "");
      }
      setLoading(false);
    })();
  }, [id, apiFetch]);

  useEffect(() => {
    if (!query || query.length < 3) { setSuggestions([]); return; }
    const tm = setTimeout(async () => {
      const r = await apiFetch(`/api/geo/search?q=${encodeURIComponent(query)}`);
      if (r.ok) setSuggestions(await r.json());
    }, 400);
    return () => clearTimeout(tm);
  }, [query, apiFetch]);

  const toggleMood = (mid: string) => {
    setSelectedMoods((prev) => {
      if (prev.includes(mid)) return prev.filter((m) => m !== mid);
      if (prev.length >= 2) return [prev[1], mid];
      return [...prev, mid];
    });
  };

  const buildStart = () => {
    const preset = TIME_PRESETS.find((p) => p.key === timePreset) || TIME_PRESETS[2];
    const d = new Date(startDate);
    d.setHours(preset.hour, 0, 0, 0);
    return d;
  };

  const save = async (thenApprove: boolean) => {
    setSaving(true);
    setMsg(null);
    const body: any = {
      title_it: title,
      description_it: desc,
      start_datetime: buildStart().toISOString(),
      location_name: query.split(",")[0],
      address_complete: addr,
      is_free: isFree,
      price: isFree ? null : parseFloat(price) || null,
      ticket_link: ticketLink || null,
      image_url: imageUrl || null,
      mood_ids: selectedMoods,
      time_preset: timePreset,
    };
    if (coords) { body.latitude = coords.lat; body.longitude = coords.lon; }

    const r = await apiFetch(`/api/admin/events/${id}`, { method: "PATCH", body: JSON.stringify(body) });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      setMsg(err.detail || "Errore salvataggio");
      setSaving(false);
      return;
    }
    if (thenApprove) {
      await apiFetch(`/api/admin/events/${id}/moderate`, { method: "POST", body: JSON.stringify({ action: "approve" }) });
    }
    setSaving(false);
    (router.canGoBack() ? router.back() : router.replace("/discover"));
  };

  const changeDay = (delta: number) => {
    setStartDate((prev) => {
      const d = new Date(prev);
      d.setDate(d.getDate() + delta);
      return d;
    });
  };

  if (loading) {
    return <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>;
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
          {imageUrl ? (
            <View>
              <Image source={{ uri: imageUrl }} style={styles.preview} contentFit="cover" testID="edit-image-preview" />
              {uploading && (
                <View style={styles.uploadOverlay} testID="edit-uploading">
                  <ActivityIndicator color="#fff" />
                  <Text style={styles.uploadText}>Caricamento…</Text>
                </View>
              )}
            </View>
          ) : (
            <View style={[styles.preview, styles.previewEmpty]}>
              <Ionicons name="image-outline" size={28} color={colors.muted} />
              <Text style={styles.previewEmptyText}>Nessuna immagine</Text>
            </View>
          )}

          <Field label={t(lang, "field_title")}>
            <TextInput value={title} onChangeText={setTitle} style={styles.input} testID="edit-title" />
          </Field>

          <Field label={t(lang, "field_desc")}>
            <TextInput value={desc} onChangeText={setDesc} style={[styles.input, { height: 80, textAlignVertical: "top" }]} multiline testID="edit-desc" />
          </Field>

          <Field label={t(lang, "field_location")}>
            <View style={styles.searchWrap}>
              <Ionicons name="search-outline" size={18} color={colors.muted} />
              <TextInput value={query} onChangeText={(v) => { setQuery(v); }} style={styles.searchInput} testID="edit-location" />
            </View>
            {suggestions.length > 0 && (
              <View style={styles.suggestions}>
                {suggestions.slice(0, 5).map((s, i) => (
                  <Pressable key={i} onPress={() => { setQuery(s.display_name); setAddr(s.display_name); setCoords({ lat: s.lat, lon: s.lon }); setSuggestions([]); }} style={styles.suggestionRow} testID={`edit-loc-suggestion-${i}`}>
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
            <View style={styles.dateRow}>
              <Pressable onPress={() => changeDay(-1)} style={styles.dateArrow} testID="edit-day-prev"><Ionicons name="chevron-back" size={18} color={colors.onSurface} /></Pressable>
              <Text style={styles.dateText}>{startDate.toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { weekday: "long", day: "numeric", month: "long" })}</Text>
              <Pressable onPress={() => changeDay(1)} style={styles.dateArrow} testID="edit-day-next"><Ionicons name="chevron-forward" size={18} color={colors.onSurface} /></Pressable>
            </View>
            <View style={styles.timePillsWrap}>
              {TIME_PRESETS.map((p) => {
                const active = timePreset === p.key;
                return (
                  <Pressable key={p.key} onPress={() => setTimePreset(p.key)} style={[styles.timePill, active && styles.timePillActive]} testID={`edit-time-${p.key}`}>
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
                <TextInput value={ticketLink} onChangeText={setTicketLink} style={styles.input} autoCapitalize="none" placeholder={t(lang, "field_ticket")} placeholderTextColor={colors.muted} testID="edit-ticket" />
              </View>
            )}
          </Field>

          <Field label={t(lang, "field_image")}>
            <View style={styles.photoRow}>
              <Pressable onPress={onPickGallery} style={styles.photoBtn} testID="edit-pick-gallery">
                <Ionicons name="images-outline" size={18} color={colors.onSurface} />
                <Text style={styles.photoBtnText}>{t(lang, "photo_gallery")}</Text>
              </Pressable>
              {cameraSupported && (
                <Pressable onPress={onTakePhoto} style={styles.photoBtn} testID="edit-pick-camera">
                  <Ionicons name="camera-outline" size={18} color={colors.onSurface} />
                  <Text style={styles.photoBtnText}>{t(lang, "photo_camera")}</Text>
                </Pressable>
              )}
            </View>
            {permBlocked && (
              <Pressable onPress={openAppSettings} style={styles.settingsBtn} testID="edit-open-settings">
                <Ionicons name="settings-outline" size={16} color={colors.brandPrimary} />
                <Text style={styles.settingsText}>{t(lang, "open_settings")}</Text>
              </Pressable>
            )}
            <TextInput value={imageUrl.startsWith("data:") ? "" : imageUrl} onChangeText={setImageUrl} autoCapitalize="none" style={[styles.input, { marginTop: spacing.sm }]} placeholder="oppure incolla un URL https://..." placeholderTextColor={colors.muted} testID="edit-image" />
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
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  iconBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  title: { fontFamily: font(500), fontSize: 18, color: colors.onSurface },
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
