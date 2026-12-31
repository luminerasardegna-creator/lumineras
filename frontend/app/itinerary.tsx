import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, TextInput,
} from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import * as Location from "expo-location";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, LIME, accentFont } from "@/src/theme";
import AdultAsk from "@/src/components/AdultAsk";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import MonthCalendar, { isoDay } from "@/src/components/MonthCalendar";
import { TOWNS } from "@/src/sardinia";
import { placeParams } from "@/src/places";
import { ShareCardModal } from "@/src/components/MesaShareCard";

const API = process.env.EXPO_PUBLIC_BACKEND_URL;

const ST_ITINERARIES = "https://www.sardegnaturismo.it/it/itinerari";

const SLOT_ICON: Record<string, string> = {
  Mattina: "sunny-outline", Pomeriggio: "partly-sunny-outline", Aperitivo: "wine-outline", Sera: "moon-outline",
};

export default function ItineraryScreen() {
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [city, setCity] = useState<string | null>(null);
  const [where, setWhere] = useState("");
  const [whereFocus, setWhereFocus] = useState(false);
  const { gusti } = useLocalSearchParams<{ gusti?: string }>(); // set by the theme pages
  const [likes, setLikes] = useState(typeof gusti === "string" ? gusti.slice(0, 200) : "");
  const [calOpen, setCalOpen] = useState(false);
  const [days, setDays] = useState(1);
  const LOCALE = lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT";
  const [startDate, setStartDate] = useState(() => isoDay(new Date()));
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [savedId, setSavedId] = useState<string | null>(null);
  const [shareOpen, setShareOpen] = useState(false);
  const [askAdult, setAskAdult] = useState(false);
  const [result, setResult] = useState<{ summary: string; itinerary: any[]; days?: number; st_itineraries?: { title: string; url: string }[] } | null>(null);
  const [loc, setLoc] = useState<{ lat: number; lon: number } | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const { status } = await Location.getForegroundPermissionsAsync();
        if (status === "granted") {
          const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
          setLoc({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        }
      } catch { /* silent */ }
    })();
  }, []);

  // towns that match what is being typed
  const typed = where.trim().toLowerCase();
  const hints = whereFocus && typed && !TOWNS.some((x) => x.name.toLowerCase() === typed)
    ? TOWNS.filter((x) => x.name.toLowerCase().includes(typed)).slice(0, 3) : [];

  const openStep = (step: any) => {
    if (step.event) router.push({ pathname: "/event/[id]", params: { id: step.event.id } });
    else if (step.place?.id?.startsWith("st-")) openOut(step.place.source_url);
    else if (step.place) router.push({ pathname: "/poi/[id]", params: placeParams(step.place) });
  };

  const generate = async (adult = !!user?.adult_ok) => {
    if (!user) { router.push("/auth"); return; }
    if (!adult) { setAskAdult(true); return; }
    const chosen = where.trim() || null;
    setCity(chosen);
    setCalOpen(false);
    setWhereFocus(false);
    setLoading(true);
    setResult(null);
    setSaved(false);
    setSavedId(null);
    try {
      const r = await apiFetch("/api/ai/itinerary", {
        method: "POST",
        body: JSON.stringify({ lang, city: chosen, days, date: startDate, interests: likes.trim(), lat: loc?.lat, lon: loc?.lon }),
      });
      if (r.ok) setResult(await r.json());
      else setResult({ summary: "", itinerary: [] });
    } catch {
      setResult({ summary: "", itinerary: [] });
    } finally {
      setLoading(false);
    }
  };

  const saveItinerary = async () => {
    if (!user) { router.push("/auth"); return; }
    if (!result || result.itinerary.length === 0) return;
    setSaving(true);
    try {
      const steps = result.itinerary.map((s) => ({
        day: s.day ?? 1, time: s.time, title: s.title, description: s.description,
        event: s.event ? { id: s.event.id, image_url: s.event.image_url, location_name: s.event.location_name } : null,
        place: s.place || null,
      }));
      const r = await apiFetch("/api/itineraries", {
        method: "POST",
        body: JSON.stringify({ summary: result.summary, days: result.days ?? days, city, steps, start_date: startDate, st_itineraries: result.st_itineraries || [] }),
      });
      if (r.ok) { const d = await r.json(); setSavedId(d.id || null); setSaved(true); return d.id || null; }
    } catch { /* silent */ }
    finally { setSaving(false); }
    return null;
  };

  // sharing needs a saved copy (the link points to it): save first when needed
  const shareItinerary = async () => {
    const sid = savedId || (await saveItinerary());
    if (sid) setShareOpen(true);
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="itinerary-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="itinerary-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title}>{t(lang, "ai_itinerary_title")}</Text>
        <View style={styles.aiBadge}><Ionicons name="sparkles" size={13} color="#fff" /></View>
      </View>

      <AdultAsk visible={askAdult} onClose={() => setAskAdult(false)} onYes={() => { setAskAdult(false); generate(true); }} />
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.label}>{t(lang, "itin_where")}</Text>
        <View style={styles.field}>
          <Ionicons name="location-outline" size={18} color={BRAND_GREEN} />
          <TextInput
            value={where}
            onChangeText={(v) => { setWhere(v); setWhereFocus(true); }}
            placeholder={t(lang, "itin_where_ph")}
            placeholderTextColor={colors.muted}
            maxLength={80}
            autoCorrect={false}
            style={styles.fieldInput}
            testID="itin-where"
          />
          {where ? (
            <Pressable onPress={() => setWhere("")} hitSlop={10} testID="itin-where-clear">
              <Ionicons name="close-circle" size={18} color={colors.muted} />
            </Pressable>
          ) : null}
        </View>
        {hints.length > 0 && (
          <View style={styles.hints}>
            {hints.map((x) => (
              <Pressable key={x.name} onPress={() => { setWhere(x.name); setWhereFocus(false); }} style={styles.hint} testID={`itin-hint-${x.name}`}>
                <Text style={styles.hintText}>{x.name}</Text>
              </Pressable>
            ))}
          </View>
        )}

        <Text style={[styles.label, styles.gap]}>{t(lang, "itin_like")}</Text>
        <View style={styles.field}>
          <Ionicons name="heart-outline" size={18} color={BRAND_GREEN} />
          <TextInput
            value={likes}
            onChangeText={setLikes}
            placeholder={t(lang, "itin_like_ph")}
            placeholderTextColor={colors.muted}
            maxLength={200}
            style={styles.fieldInput}
            testID="itin-likes"
          />
        </View>

        <Text style={[styles.label, styles.gap]}>{t(lang, "itin_start")}</Text>
        <Pressable onPress={() => setCalOpen((v) => !v)} style={styles.field} testID="itin-date">
          <Ionicons name="calendar-outline" size={18} color={BRAND_GREEN} />
          <Text style={[styles.fieldInput, { textTransform: "capitalize" }]}>
            {new Date(`${startDate}T12:00:00`).toLocaleDateString(LOCALE, { weekday: "long", day: "numeric", month: "long" })}
          </Text>
          <Ionicons name={calOpen ? "chevron-up" : "chevron-down"} size={16} color={colors.muted} />
        </Pressable>
        {calOpen && <MonthCalendar value={startDate} locale={LOCALE} onChange={(d) => { setStartDate(d); setCalOpen(false); }} />}

        <View style={styles.gap} />
        <Text style={styles.label}>{t(lang, "itin_days")}</Text>
        <View style={styles.cityWrap}>
          {[1, 2, 3].map((d) => (
            <Pressable key={d} onPress={() => setDays(d)} style={[styles.cityChip, days === d && styles.cityChipActive]} testID={`itin-days-${d}`}>
              <Text style={[styles.cityText, days === d && styles.cityTextActive]}>{t(lang, `itin_days_${d}`)}</Text>
            </Pressable>
          ))}
        </View>

        <Pressable onPress={() => generate()} disabled={loading} style={[styles.genBtn, loading && { opacity: 0.6 }]} testID="itinerary-generate">
          {loading ? <ActivityIndicator color="#fff" /> : (
            <>
              <Ionicons name="sparkles-outline" size={18} color="#fff" />
              <Text style={styles.genText}>{t(lang, "ai_generate")}</Text>
            </>
          )}
        </Pressable>

        {loading && (
          <Text style={styles.thinking}>{t(lang, "ai_thinking")}</Text>
        )}

        {result && (
          result.itinerary.length === 0 ? (
            <View style={styles.empty}><Ionicons name="cloud-offline-outline" size={44} color={colors.muted} /><Text style={styles.emptyText}>{t(lang, "ai_no_result")}</Text></View>
          ) : (
            <View style={styles.resultWrap} testID="itinerary-result">
              {result.summary ? <Text style={styles.summary}>{result.summary}</Text> : null}
              <View style={{ flexDirection: "row", gap: spacing.sm }}>
                <Pressable onPress={saveItinerary} disabled={saving || saved} style={[styles.saveBtn, { flex: 1 }, (saving || saved) && { opacity: 0.7 }]} testID="itinerary-save">
                  {saving ? <ActivityIndicator color={BRAND_GREEN} /> : (
                    <>
                      <Ionicons name={saved ? "checkmark-circle" : "bookmark-outline"} size={16} color={BRAND_GREEN} />
                      <Text style={styles.saveText}>{saved ? t(lang, "itin_saved") : t(lang, "itin_save")}</Text>
                    </>
                  )}
                </Pressable>
                {(
                  <Pressable onPress={shareItinerary} disabled={saving} style={styles.shareItinBtn} testID="itinerary-share">
                    <Ionicons name="share-social" size={16} color="#fff" />
                    <Text style={styles.shareItinText}>{t(lang, "share")}</Text>
                  </Pressable>
                )}
              </View>
              {result.itinerary.map((step, i) => (
                <React.Fragment key={i}>
                  {(result.days ?? 1) > 1 && (i === 0 || step.day !== result.itinerary[i - 1]?.day) && (
                    <View style={styles.dayHeader} testID={`itin-day-${step.day}`}>
                      <Ionicons name="calendar-outline" size={14} color={BRAND_GREEN} />
                      <Text style={styles.dayHeaderText}>{t(lang, "itin_day")} {step.day}</Text>
                    </View>
                  )}
                  <Pressable
                    disabled={!step.event && !step.place}
                    onPress={() => openStep(step)}
                    style={styles.step}
                    testID={`itin-step-${i}`}
                  >
                    <View style={styles.timeline}>
                      <View style={[styles.dot, step.place && { backgroundColor: TITLE }]}><Ionicons name={(step.place ? "compass-outline" : SLOT_ICON[step.time] || "time-outline") as any} size={14} color="#fff" /></View>
                      {i < result.itinerary.length - 1 && <View style={styles.line} />}
                    </View>
                    <View style={styles.stepBody}>
                      <Text style={[styles.stepTime, step.place && { color: TITLE }]}>{step.time}{step.place ? ` · ${t(lang, "itin_place")}` : step.event ? ` · ${t(lang, "itin_event")}` : ""}</Text>
                      <Text style={styles.stepTitle}>{step.title}</Text>
                      {step.description ? <Text style={styles.stepDesc}>{step.description}</Text> : null}
                      {step.event?.image_url || step.place?.image_url ? (
                        <Image source={{ uri: step.event?.image_url || step.place?.image_url }} style={styles.stepImg} contentFit="cover" />
                      ) : null}
                      {step.event ? (
                        <View style={styles.eventTag}>
                          <Ionicons name="ticket-outline" size={12} color={BRAND_GREEN} />
                          <Text style={styles.eventTagText} numberOfLines={1}>{step.event.location_name}</Text>
                        </View>
                      ) : null}
                      {step.place?.id?.startsWith("st-") ? (
                        <View style={styles.stLink}>
                          <Text style={styles.stLinkText}>{step.place.city ? `${step.place.city} · ` : ""}{t(lang, "itin_st_read")}</Text>
                          <Ionicons name="open-outline" size={13} color={TITLE} />
                        </View>
                      ) : null}
                    </View>
                  </Pressable>
                </React.Fragment>
              ))}
            </View>
          )
        )}
        <View style={styles.moreBox} testID="itin-sardegnaturismo">
          <Text style={styles.moreLabel}>{t(lang, "itin_more")}</Text>
          <View style={styles.moreRow}>
            <View style={styles.moreIcon}><Ionicons name="map-outline" size={22} color="#fff" /></View>
            <View style={{ flex: 1 }}>
              <Text style={styles.moreTitle}>{t(lang, "itin_st_title")}</Text>
              <Text style={styles.moreText}>{t(lang, "itin_st_text")}</Text>
            </View>
          </View>
          {result?.st_itineraries && result.st_itineraries.length > 0 && (
            <View style={{ gap: spacing.sm }} testID="itin-st-near">
              <Text style={styles.stNearTitle}>{t(lang, "itin_st_near")}{city ? ` · ${city}` : ""}</Text>
              {result.st_itineraries.map((it) => (
                <Pressable key={it.url} onPress={() => openOut(it.url)} style={styles.stItem} testID="itin-st-item">
                  <Ionicons name="trail-sign-outline" size={18} color={TITLE} />
                  <Text style={styles.stItemText} numberOfLines={2}>{it.title}</Text>
                  <Ionicons name="open-outline" size={16} color={colors.muted} />
                </Pressable>
              ))}
            </View>
          )}
          <Pressable onPress={() => openOut(ST_ITINERARIES)} style={styles.moreBtn} testID="itin-sardegnaturismo-open">
            <Ionicons name="open-outline" size={16} color="#fff" />
            <Text style={styles.moreBtnText}>{t(lang, "itin_st_open")}</Text>
          </Pressable>
        </View>
      </ScrollView>
      {savedId && (
        <ShareCardModal
          visible={shareOpen}
          onClose={() => setShareOpen(false)}
          lang={lang}
          cardUrl={`${API}/api/share/itinerary/${savedId}/card.png`}
          link={`${API}/api/share/itinerary/${savedId}`}
          message={`🗺️ ${t(lang, "my_itineraries")} · ${city || "Sardegna"} · LUMI\n${API}/api/share/itinerary/${savedId}`}
          title="Itinerario · LUMI"
          testPrefix="itin-sharecard"
          storyUrl={`${API}/api/share/itinerary/${savedId}/story.jpg`}
          storyLink={typeof window !== "undefined" && window.location ? `${window.location.origin}/itinerario/${savedId}` : undefined}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  aiBadge: { width: 30, height: 30, borderRadius: 15, backgroundColor: BRAND_GREEN, alignItems: "center", justifyContent: "center" },
  scroll: { padding: spacing.lg, paddingBottom: 60 },
  label: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary, marginBottom: spacing.sm },
  gap: { marginTop: spacing.lg },
  field: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, minHeight: 50 },
  fieldInput: { flex: 1, minWidth: 0, fontFamily: font(400), fontSize: 16, color: colors.onSurfaceTertiary },
  hints: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm, marginTop: spacing.sm },
  hint: { paddingHorizontal: spacing.md, paddingVertical: 7, borderRadius: radius.pill, backgroundColor: BRAND_GREEN + "20" },
  hintText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  stLink: { flexDirection: "row", alignItems: "center", gap: 5, marginTop: spacing.sm },
  stLinkText: { fontFamily: font(600), fontSize: 12.5, color: TITLE, textDecorationLine: "underline" },
  cityWrap: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm, marginBottom: spacing.lg },
  cityChip: { paddingHorizontal: spacing.md, paddingVertical: 8, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  cityChipActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  cityText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  cityTextActive: { color: colors.onSurfaceInverse },
  genBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, backgroundColor: BRAND_GREEN, borderRadius: radius.pill, paddingVertical: 14 },
  genText: { fontFamily: font(600), fontSize: 15, color: "#fff" },
  thinking: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: spacing.lg },
  empty: { alignItems: "center", gap: spacing.sm, paddingVertical: spacing.xxxl },
  emptyText: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
  resultWrap: { marginTop: spacing.xl },
  saveBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, borderWidth: 1, borderColor: BRAND_GREEN, borderRadius: radius.pill, paddingVertical: 12, marginBottom: spacing.lg, backgroundColor: BRAND_GREEN + "10" },
  saveText: { fontFamily: font(600), fontSize: 14, color: BRAND_GREEN },
  shareItinBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, borderRadius: radius.pill, paddingVertical: 12, paddingHorizontal: spacing.lg, marginBottom: spacing.lg, backgroundColor: BRAND_GREEN },
  shareItinText: { fontFamily: font(600), fontSize: 14, color: "#fff" },
  dayHeader: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: spacing.md, marginTop: spacing.sm, backgroundColor: BRAND_GREEN + "15", alignSelf: "flex-start", paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill },
  dayHeaderText: { fontFamily: font(600), fontSize: 13, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.5 },
  summary: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurfaceSecondary, backgroundColor: "#E9F0E2", borderRadius: radius.md, padding: spacing.md, marginBottom: spacing.lg },
  step: { flexDirection: "row", gap: spacing.md },
  timeline: { alignItems: "center", width: 30 },
  dot: { width: 30, height: 30, borderRadius: 15, backgroundColor: BRAND_GREEN, alignItems: "center", justifyContent: "center" },
  line: { flex: 1, width: 2, backgroundColor: colors.border, marginVertical: 2 },
  stepBody: { flex: 1, paddingBottom: spacing.lg },
  stepTime: { fontFamily: font(600), fontSize: 12, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.5 },
  stepTitle: { fontFamily: titleFont(700), fontSize: 16, color: TITLE, marginTop: 2 },
  stepDesc: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurfaceTertiary, marginTop: 4 },
  stepImg: { width: "100%", height: 120, borderRadius: radius.md, marginTop: spacing.sm, backgroundColor: colors.surfaceTertiary },
  eventTag: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: spacing.sm, alignSelf: "flex-start", backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.pill, paddingHorizontal: spacing.sm, paddingVertical: 4 },
  stNearTitle: { fontFamily: font(600), fontSize: 13, color: colors.onSurfaceTertiary },
  stItem: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12 },
  stItemText: { flex: 1, fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  moreBox: { marginTop: spacing.xl, borderTopWidth: 1, borderTopColor: TITLE, paddingTop: spacing.lg, gap: spacing.md },
  moreLabel: { fontFamily: accentFont(), fontSize: 19, color: TITLE, },
  moreRow: { flexDirection: "row", gap: spacing.md, alignItems: "flex-start" },
  moreIcon: { width: 42, height: 42, borderRadius: 21, backgroundColor: TITLE, alignItems: "center", justifyContent: "center" },
  moreTitle: { fontFamily: titleFont(700), fontSize: 16, color: colors.onSurface },
  moreText: { fontFamily: font(400), fontSize: 13.5, lineHeight: 19, color: colors.onSurfaceTertiary, marginTop: 2 },
  moreBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, borderRadius: radius.pill, paddingVertical: 12, backgroundColor: TITLE },
  moreBtnText: { fontFamily: font(600), fontSize: 14, color: "#fff" },
  eventTagText: { fontFamily: font(500), fontSize: 11, color: colors.onSurface, maxWidth: 200 },
});
