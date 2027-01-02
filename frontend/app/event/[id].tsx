import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, TextInput, Share, Platform } from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter, type Href } from "expo-router";
import { colors, spacing, radius, font, titleFont, moodColor, TITLE, INK, LUCE, ON_DARK, monoFont, accentFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { confirmDeleteEvent } from "@/src/deletedEvents";
import { daysText, hasTime, lastDay, localeOf, romeDay, ROME, priceText } from "@/src/eventTime";
import { addToCalendarWeb } from "@/src/webCalendar";
import NotHere from "@/src/components/NotHere";
import { t, localizedTitle, localizedDesc, localizedMood, isAutoTranslated, Lang } from "@/src/i18n";
import AdultAsk from "@/src/components/AdultAsk";
import ReportSheet, { type Reported } from "@/src/components/ReportSheet";
import { ShareCardModal } from "@/src/components/MesaShareCard";
import { eventLink } from "@/src/shareLinks";
import { seatsText, tableName, type TableWords } from "@/src/tavoli";
import { MESA_HERO } from "@/src/venue";
import * as mesa from "@/src/mesaTheme";

const API = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function EventDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch, isFavorite, toggleFavorite, user } = useAuth();
  const [event, setEvent] = useState<any>(null);
  const [pois, setPois] = useState<any[]>([]);
  const [moods, setMoods] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [messages, setMessages] = useState<{ id: string; user_id: string; user_name: string; text: string; created_at: string }[]>([]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [aiDesc, setAiDesc] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);

  const [around, setAround] = useState<(TableWords & { id: string; datetime: string })[]>([]);   // Sa Mesa tables around this event
  const [askAdult, setAskAdult] = useState(false);
  const [reported, setReported] = useState<Reported | null>(null);

  const generateDesc = useCallback(async (adult: boolean) => {
    if (!event) return;
    if (!user) { router.push("/auth"); return; }
    if (!adult) { setAskAdult(true); return; }
    setAiLoading(true);
    try {
      const r = await apiFetch("/api/ai/describe", {
        method: "POST",
        body: JSON.stringify({ event_id: event.id, lang }),
      });
      if (r.ok) { const d = await r.json(); setAiDesc(d.description || ""); }
    } catch { /* silent */ }
    finally { setAiLoading(false); }
  }, [event, lang, apiFetch, user, router]);

  // On-demand translation: if the event is shown in EN/DE/FR/ES and has no translation yet,
  // ask the server once. The Italian text stays visible meanwhile, then it is swapped in.
  useEffect(() => {
    if (!event || lang === "it" || event[`title_${lang}`]) return;
    let cancelled = false;
    (async () => {
      try {
        const r = await apiFetch(`/api/events/${event.id}/translate`, { method: "POST" });
        if (r.ok && !cancelled) {
          const tr = await r.json();
          if (tr?.[`title_${lang}`]) setEvent(tr);
        }
      } catch { /* silent: Italian text stays */ }
    })();
    return () => { cancelled = true; };
  }, [event?.id, lang, apiFetch]);

  const loadMessages = useCallback(async () => {
    const r = await apiFetch(`/api/events/${id}/messages`);
    if (r.ok) setMessages(await r.json());
  }, [id, apiFetch]);

  const sendMessage = async () => {
    if (!user) { router.push("/auth"); return; }
    if (!draft.trim()) return;
    setSending(true);
    const r = await apiFetch(`/api/events/${id}/messages`, { method: "POST", body: JSON.stringify({ text: draft.trim() }) });
    if (r.ok) { setDraft(""); await loadMessages(); }
    setSending(false);
  };

  useEffect(() => {
    (async () => {
      try {
        const [ev, mo] = await Promise.all([
          apiFetch(`/api/events/${id}?paragraphs=1`),
          apiFetch(`/api/moods`),
        ]);
        if (ev.ok) setEvent(await ev.json());
        if (mo.ok) setMoods(await mo.json());
      } catch { /* silent */ }
      finally { setLoading(false); }
      // non-blocking extras: nearby POIs (slow Overpass lookup) and messages
      (async () => {
        try {
          const po = await apiFetch(`/api/events/${id}/nearby-pois?radius_km=20`);
          if (po.ok) setPois(await po.json());
        } catch { /* silent */ }
      })();
      (async () => {
        try {
          const tb = await apiFetch(`/api/mesa?event_id=${encodeURIComponent(String(id))}`);
          if (tb.ok) setAround(await tb.json());
        } catch { /* silent */ }
      })();
      loadMessages().catch(() => {});
    })();
  }, [id, apiFetch, loadMessages]);

  if (loading) {
    return <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>;
  }
  if (!event) {
    return <NotHere title={t(lang, "nf_event")} text={t(lang, "nf_event_sub")} />;
  }

  const start = new Date(event.start_datetime);
  const dateLabel = daysText(event.start_datetime, event.end_datetime, lang);
  const timeLabel = !hasTime(event.start_datetime) ? "" : start.toLocaleTimeString(localeOf(lang), { hour: "2-digit", minute: "2-digit", ...ROME });
  const when = timeLabel ? `${dateLabel} · ${timeLabel}` : dateLabel;

  const first = romeDay(event.start_datetime), last = lastDay(event.start_datetime, event.end_datetime);
  const addToCalendar = () => {
    const end = event.end_datetime ? new Date(event.end_datetime) : null;
    addToCalendarWeb({
      title: localizedTitle(lang as Lang, event), start, end: end && end > start ? end : new Date(start.getTime() + 2 * 3600000),
      allDay: last > first || !timeLabel ? [first, last] : undefined,
      location: [event.location_name, event.address_complete].filter(Boolean).join(", "), details: `https://lumi.luminerasardegna.it/event/${event.id}`,
    });
  };
  // 40.558, 8.318 means "position unknown": the directions then look for the place by its name
  const known = typeof event.latitude === "number" && typeof event.longitude === "number" && !(Math.abs(event.latitude - 40.558) < 1e-6 && Math.abs(event.longitude - 8.318) < 1e-6);
  const named = [event.location_name, /da verificare/.test(event.address_complete || "") ? "Sardegna" : event.address_complete].filter(Boolean).join(", ");
  const hasPlace = known || !!event.location_name;
  const takeMe = () => openOut(`https://www.google.com/maps/dir/?api=1&destination=${known ? `${event.latitude},${event.longitude}` : encodeURIComponent(named)}`);
  const paragraphs = (x: string) => inParagraphs(x).map((p, i) => <Text key={i} style={[styles.desc, i > 0 && { marginTop: spacing.md }]}>{p}</Text>);
  const over = last < romeDay(new Date());
  const openTable = () => {
    const page = `/create-mesa?eventId=${encodeURIComponent(event.id)}`;
    router.push((user ? page : `/auth?next=${encodeURIComponent(page)}`) as Href);
  };
  const site = event.ticket_link || event.source_url;

  const shareEvent = () => setShareOpen(true);
  const openLink = (url: string) => {
    apiFetch(`/api/events/${event.id}/click?kind=link`, { method: "POST" }).catch(() => { /* counting must never disturb the visitor */ });
    openOut(url);
  };

  return (
    <View style={styles.container} testID="event-detail">
      <ScrollView contentContainerStyle={{ paddingBottom: 120 }} showsVerticalScrollIndicator={false}>
        <View style={styles.hero}>
          <SafeAreaView edges={["top"]} style={styles.heroTop}>
            <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.backBtn} testID="event-back-btn">
              <Ionicons name="chevron-back" size={22} color="#fff" />
            </Pressable>
            <View style={{ flexDirection: "row", gap: spacing.sm }}>
              {user?.role === "admin" && (
                <Pressable
                  onPress={() => confirmDeleteEvent(apiFetch, lang as Lang, event, () => (router.canGoBack() ? router.back() : router.replace("/discover")))}
                  style={[styles.backBtn, { backgroundColor: colors.error }]}
                  accessibilityRole="button"
                  accessibilityLabel={t(lang as Lang, "admin_delete")}
                  testID="event-delete-btn"
                >
                  <Ionicons name="trash-outline" size={20} color="#fff" />
                </Pressable>
              )}
              <Pressable onPress={shareEvent} style={styles.backBtn} accessibilityRole="button" accessibilityLabel={t(lang, "home_share")} testID="event-share-btn">
                <Ionicons name="share-social-outline" size={20} color="#fff" />
              </Pressable>
              <Pressable onPress={() => (user ? toggleFavorite("event", event.id) : router.push({ pathname: "/auth", params: { next: `/event/${event.id}` } }))} style={styles.backBtn}
                accessibilityRole="button" accessibilityLabel={t(lang, "save_event")} testID="event-fav-btn">
                <Ionicons name={user && isFavorite("event", event.id) ? "heart" : "heart-outline"} size={22} color={user && isFavorite("event", event.id) ? LUCE : "#fff"} />
              </Pressable>
            </View>
          </SafeAreaView>
          <View style={styles.heroBottom}>
            <View style={styles.moodBadgeRow}>
              {(event.mood_ids || []).map((mid: string) => {
                const m = moods.find(x => x.id === mid);
                if (!m) return null;
                return (
                  <View key={mid} style={styles.moodBadge}>
                    <Text style={[styles.moodBadgeText, { color: moodColor(mid) }]}>{localizedMood(lang as Lang, m)}</Text>
                  </View>
                );
              })}
            </View>
            <Text style={styles.heroTitle}>{localizedTitle(lang as Lang, event)}</Text>
          </View>
        </View>

        <View style={styles.body}>
          <View style={styles.infoRow}>
            <InfoItem icon="calendar-outline" primary={dateLabel} secondary={timeLabel} />
            <InfoItem icon="location-outline" primary={event.location_name} secondary={event.address_complete} />
          </View>
          <View style={styles.doRow}>
            {hasPlace && (
              <Pressable onPress={takeMe} style={styles.doBtn} accessibilityRole="link" testID="event-take-me">
                <Ionicons name="navigate-outline" size={18} color={INK} /><Text style={styles.doText}>{t(lang, "take_me")}</Text>
              </Pressable>
            )}
            {Platform.OS === "web" && (
              <Pressable onPress={addToCalendar} style={styles.doBtn} accessibilityRole="button" testID="event-calendar">
                <Ionicons name="calendar-outline" size={18} color={INK} /><Text style={styles.doText}>{t(lang, "mesa_add_calendar")}</Text>
              </Pressable>
            )}
          </View>

          {event.distance_km != null && (
            <View style={styles.distancePill}>
              <Ionicons name="navigate-outline" size={14} color={colors.onSurface} />
              <Text style={styles.distanceText}>{event.distance_km.toFixed(1)} km</Text>
            </View>
          )}

          {isAutoTranslated(lang as Lang, event) && (
            <View style={styles.transBadge} testID="event-auto-translated">
              <Ionicons name="language-outline" size={13} color={colors.brandPrimary} />
              <Text style={styles.transBadgeText}>{t(lang as Lang, "auto_translated")}</Text>
            </View>
          )}

          {localizedDesc(lang as Lang, event) ? (
            <>
              <Text style={styles.sectionTitle}>{t(lang as Lang, "field_desc")}</Text>
              {paragraphs(localizedDesc(lang as Lang, event))}
            </>
          ) : (
            <>
              <Text style={styles.sectionTitle}>{t(lang as Lang, "field_desc")}</Text>
              {aiDesc ? (
                <>
                  {paragraphs(aiDesc)}
                  <View style={styles.aiTag}><Ionicons name="sparkles" size={11} color={colors.brandPrimary} /><Text style={styles.aiTagText}>{t(lang as Lang, "ai_badge")}</Text></View>
                </>
              ) : (
                <Pressable onPress={() => generateDesc(!!user?.adult_ok)} disabled={aiLoading} style={styles.aiDescBtn} testID="ai-desc-btn">
                  {aiLoading ? <ActivityIndicator size="small" color={colors.brandPrimary} /> : <Ionicons name="sparkles-outline" size={16} color={colors.brandPrimary} />}
                  <Text style={styles.aiDescText}>{t(lang as Lang, "ai_desc_generate")}</Text>
                </Pressable>
              )}
            </>
          )}

          {!over && (
            <View style={styles.mesaBox} testID="event-mesa">
              <Image source={MESA_HERO} style={styles.mesaArt} contentFit="cover" />
              <Text style={styles.mesaTitle}>{t(lang, "mesa_ev_title")}</Text>
              <Text style={styles.mesaSub}>{t(lang, "mesa_ev_sub")}</Text>
              {around.map((m) => (
                <Pressable key={m.id} onPress={() => router.push({ pathname: "/mesa/[id]", params: { id: m.id } })} style={styles.mesaRow} accessibilityRole="link" testID={`event-mesa-${m.id}`}>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.mesaName} numberOfLines={1}>{tableName(lang as Lang, m)}</Text>
                    <Text style={styles.mesaMeta}>{new Date(m.datetime).toLocaleString(localeOf(lang), { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", ...ROME })} · {seatsText(lang as Lang, m)}</Text>
                  </View>
                  <Ionicons name="chevron-forward" size={18} color={INK} />
                </Pressable>
              ))}
              <Pressable onPress={openTable} style={styles.mesaBtn} accessibilityRole="button" testID="event-open-table">
                <Ionicons name="restaurant" size={18} color={mesa.INK} /><Text style={styles.mesaBtnText}>{t(lang, "mesa_ev_open")}</Text>
              </Pressable>
            </View>
          )}

          {event.source_name ? (
            <Pressable
              onPress={() => { if (event.source_url) openLink(event.source_url); }}
              style={styles.sourceRow}
              testID="event-source-link"
            >
              <Ionicons name="link-outline" size={16} color={colors.brandPrimary} />
              <Text style={styles.sourceText} numberOfLines={1}>
                {t(lang, "source")}: {event.source_name}
              </Text>
              <Ionicons name="open-outline" size={14} color={colors.brandPrimary} />
            </Pressable>
          ) : null}

          {pois.length > 0 && (
            <>
              <Text style={styles.sectionTitle}>{t(lang, "nearby_pois")}</Text>
              <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.md, paddingRight: spacing.lg }}>
                {pois.map((p) => {
                  const pIcon = p.kind === "beach" ? "umbrella-outline" : p.kind === "viewpoint" ? "telescope-outline" : p.kind === "museum" ? "business-outline" : p.kind === "restaurant" ? "restaurant-outline" : "location-outline";
                  return (
                    <Pressable key={p.id} style={styles.poiCard} testID={`poi-${p.id}`} onPress={() => router.push({ pathname: "/poi/[id]", params: { id: String(p.id), name: p.name, kind: p.kind, description: p.description || "", source_name: p.source_name || "", source_url: p.source_url || "", distance_km: p.distance_km != null ? String(p.distance_km) : "", lat: String(p.latitude), lon: String(p.longitude) } })}>
                      <View style={[styles.poiImage, styles.poiImagePlaceholder]}>
                        {p.kind === "museum" ? (
                          <Ionicons name="business-outline" size={30} color={colors.brandPrimary} />
                        ) : (
                          <Ionicons name={pIcon as any} size={30} color={colors.brandPrimary} />
                        )}
                      </View>
                      <View style={styles.poiKindBadge}><Text style={styles.poiKindText}>{p.kind}</Text></View>
                      <Text style={styles.poiName} numberOfLines={2}>{p.name}</Text>
                      <Text style={styles.poiDistance}>{p.distance_km?.toFixed(1)} km</Text>
                    </Pressable>
                  );
                })}
              </ScrollView>
            </>
          )}

          <View style={styles.threadHeader}>
            <Ionicons name="chatbubbles-outline" size={18} color={colors.brandPrimary} />
            <View style={{ flex: 1 }}>
              <Text style={styles.threadTitle}>{t(lang, "thread_title")}</Text>
              <Text style={styles.threadSub}>{t(lang, "thread_sub")}</Text>
            </View>
            {messages.length > 0 && <Text style={styles.threadCount}>{messages.length}</Text>}
          </View>

          <View style={styles.threadBox} testID="event-thread">
            {messages.length === 0 ? (
              <Text style={styles.threadEmpty}>{t(lang, "thread_empty")}</Text>
            ) : (
              messages.map((m) => {
                const mine = user && m.user_id === user.id;
                return (
                  <View key={m.id} style={[styles.msgRow, mine && styles.msgRowMine]}>
                    <View style={[styles.msgBubble, mine && styles.msgBubbleMine]}>
                      {!mine && <Text style={styles.msgAuthor}>{m.user_name}</Text>}
                      <Text style={[styles.msgText, mine && styles.msgTextMine]}>{m.text}</Text>
                    </View>
                    {!mine && (
                      <Pressable onPress={() => setReported({ kind: "event_message", id: m.id })} hitSlop={8} style={styles.flag} accessibilityRole="button" accessibilityLabel={t(lang, "rep_message")} testID={`report-msg-${m.id}`}>
                        <Ionicons name="flag-outline" size={16} color={colors.muted} />
                      </Pressable>
                    )}
                  </View>
                );
              })
            )}
          </View>

          {user ? (
            <View style={styles.threadInputRow}>
              <TextInput
                value={draft}
                onChangeText={setDraft}
                style={styles.threadInput}
                placeholder={t(lang, "thread_placeholder")}
                placeholderTextColor={colors.muted}
                multiline
                testID="thread-input"
              />
              <Pressable onPress={sendMessage} disabled={sending || !draft.trim()} style={[styles.threadSend, (sending || !draft.trim()) && { opacity: 0.5 }]} testID="thread-send">
                {sending ? <ActivityIndicator size="small" color="#fff" /> : <Ionicons name="send" size={16} color="#fff" />}
              </Pressable>
            </View>
          ) : (
            <Pressable onPress={() => router.push("/auth")} style={styles.threadLoginBtn} testID="thread-login">
              <Ionicons name="log-in-outline" size={16} color={colors.brandPrimary} />
              <Text style={styles.threadLoginText}>{t(lang, "thread_login")}</Text>
            </Pressable>
          )}

          <Pressable onPress={() => setReported({ kind: "event", id: event.id })} style={styles.reportRow} accessibilityRole="button" testID="report-event">
            <Ionicons name="flag-outline" size={16} color={colors.onSurfaceTertiary} />
            <Text style={styles.reportText}>{t(lang, "rep_event")}</Text>
          </Pressable>
        </View>
      </ScrollView>

      {site ? (
        <SafeAreaView edges={["bottom"]} style={styles.stickyBar}>
          <View style={styles.stickyContent}>
            {(event.is_free || event.price) ? <Text style={[styles.stickyLabel, { flex: 1 }]}>{event.is_free ? t(lang, "free") : priceText(event.price, lang)}</Text> : null}
            <Pressable onPress={() => openLink(site)} style={[styles.ctaBtn, !(event.is_free || event.price) && { flex: 1 }]} accessibilityRole="link" testID="event-cta-btn">
              <Text style={styles.ctaText}>{t(lang, "event_site")}</Text>
            </Pressable>
          </View>
        </SafeAreaView>
      ) : null}
      <AdultAsk visible={askAdult} onClose={() => setAskAdult(false)} onYes={() => { setAskAdult(false); generateDesc(true); }} />
      <ReportSheet what={reported} onClose={() => setReported(null)} />
      <ShareCardModal
        visible={shareOpen}
        onClose={() => setShareOpen(false)}
        lang={lang}
        cardUrl={`${API}/api/share/event/${event.id}/card.png`}
        link={eventLink(event)}
        message={`✨ ${localizedTitle(lang as Lang, event)}\n📅 ${when}\n📍 ${event.location_name}\n${eventLink(event)}`}
        title={`${localizedTitle(lang as Lang, event)} · LUMI`}
        testPrefix="event-sharecard"
        storyUrl={`${API}/api/share/event/${event.id}/story.jpg`}
        storyLink={eventLink(event)}
      />
    </View>
  );
}

/** The server breaks the long texts of the events into lines (backend/paragraphs.py): here each line becomes a paragraph. */
const inParagraphs = (x: string): string[] => x.split(/\n+/).map((p) => p.trim()).filter(Boolean);

const InfoItem = ({ icon, primary, secondary }: { icon: any; primary: string; secondary?: string }) => (
  <View style={styles.infoItem}>
    <Ionicons name={icon} size={18} color={colors.brandPrimary} />
    <View style={{ flex: 1 }}>
      <Text style={styles.infoPrimary}>{primary}</Text>
      {!!secondary && <Text style={styles.infoSecondary} numberOfLines={2}>{secondary}</Text>}
    </View>
  </View>
);

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  mesaArt: { height: 170, marginHorizontal: -spacing.lg, marginTop: -spacing.lg, marginBottom: spacing.xs },
  mesaBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, minHeight: 52, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, borderRadius: radius.pill, backgroundColor: mesa.LEMON },
  mesaBtnText: { flexShrink: 1, fontFamily: mesa.font(600), fontSize: 16, lineHeight: 21, color: mesa.INK, textAlign: "center" },
  mesaBox: { overflow: "hidden", backgroundColor: mesa.BORDEAUX, borderRadius: 20, padding: spacing.lg, gap: spacing.sm, marginTop: spacing.lg },
  mesaTitle: { fontFamily: mesa.accentFont(), fontSize: 31, lineHeight: 36, color: "#FFFFFF" },
  mesaSub: { fontFamily: mesa.font(400), fontSize: 16, lineHeight: 23, color: mesa.ON_GREEN },
  mesaRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, minHeight: 56, paddingHorizontal: spacing.md, paddingVertical: spacing.sm, borderRadius: radius.md, backgroundColor: "#FFFFFF" },
  mesaName: { fontFamily: mesa.font(600), fontSize: 15, color: mesa.BORDEAUX },
  mesaMeta: { fontFamily: mesa.font(400), fontSize: 13, lineHeight: 18, color: colors.onSurfaceTertiary },
  doRow: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  doBtn: { flexGrow: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8, minHeight: 48, paddingHorizontal: 16, borderRadius: 24, borderWidth: 1, borderColor: INK, backgroundColor: "#FFFFFF" },
  doText: { fontFamily: font(600), fontSize: 15, color: INK },
  center: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: colors.surface },
  hero: { backgroundColor: "#1F5697", minHeight: 190 },
  heroTop: { padding: spacing.lg, flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  backBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: INK, alignItems: "center", justifyContent: "center" },
  heroBottom: { flex: 1, justifyContent: "flex-end", paddingHorizontal: spacing.lg, paddingBottom: spacing.lg, gap: spacing.md, width: "100%", maxWidth: 800, alignSelf: "center" },
  moodBadgeRow: { flexDirection: "row", gap: spacing.sm, flexWrap: "wrap" },
  moodBadge: { backgroundColor: "#FFFFFF", paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill },
  moodBadgeText: { color: "#fff", fontFamily: font(500), fontSize: 11 },
  heroTitle: { color: "#FFFFFF", fontFamily: titleFont(700), fontSize: 32, lineHeight: 38 },
  body: { padding: spacing.lg, gap: spacing.md, width: "100%", maxWidth: 800, alignSelf: "center" },
  infoRow: { gap: spacing.md },
  infoItem: { flexDirection: "row", gap: spacing.md, alignItems: "flex-start", backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, padding: spacing.md, borderWidth: 1, borderColor: colors.border },
  infoPrimary: { fontFamily: font(600), fontSize: 15, color: colors.onSurface },
  infoSecondary: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, marginTop: 2 },
  distancePill: { alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary },
  distanceText: { fontFamily: font(500), fontSize: 12, color: colors.onSurface },
  transBadge: { alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 5, marginTop: spacing.md, paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill, backgroundColor: "#E9F0E2", borderWidth: 1, borderColor: colors.brandTertiary + "55" },
  transBadgeText: { fontFamily: font(500), fontSize: 11, color: colors.brandPrimary, letterSpacing: 0.3 },
  sectionTitle: { fontFamily: accentFont(), fontSize: 20, lineHeight: 24, color: TITLE, marginTop: spacing.lg, marginBottom: spacing.sm },
  aiDescBtn: { flexDirection: "row", alignItems: "center", gap: 6, alignSelf: "flex-start", borderWidth: 1, borderColor: colors.brandPrimary, borderRadius: radius.pill, paddingHorizontal: spacing.md, paddingVertical: 8 },
  aiDescText: { fontFamily: font(500), fontSize: 13, color: colors.brandPrimary },
  aiTag: { flexDirection: "row", alignItems: "center", gap: 3, alignSelf: "flex-start", marginTop: 6, backgroundColor: colors.brandTertiary + "44", paddingHorizontal: 7, paddingVertical: 2, borderRadius: radius.pill },
  aiTagText: { fontFamily: font(500), fontSize: 10, color: colors.brandPrimary, letterSpacing: 0.5 },
  desc: { fontFamily: font(400), fontSize: 16, lineHeight: 25, color: colors.onSurface },
  sourceRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, marginTop: spacing.md, padding: spacing.md, backgroundColor: "#E9F0E2", borderRadius: radius.md },
  sourceText: { flex: 1, fontFamily: font(500), fontSize: 13, color: colors.brandPrimary },
  poiCard: { width: 160, gap: 4 },
  poiImage: { width: 160, height: 100, borderRadius: radius.md, backgroundColor: colors.surfaceTertiary },
  poiImagePlaceholder: { alignItems: "center", justifyContent: "center", backgroundColor: "#FBE1E8" },
  poiKindBadge: { position: "absolute", top: 8, left: 8, backgroundColor: "rgba(255,255,255,0.9)", paddingHorizontal: 8, paddingVertical: 2, borderRadius: radius.pill },
  poiKindText: { fontFamily: font(500), fontSize: 11, color: colors.onSurface },
  poiName: { fontFamily: font(500), fontSize: 13, color: colors.onSurface, marginTop: spacing.sm },
  poiDistance: { fontFamily: font(400), fontSize: 11, color: colors.onSurfaceTertiary },
  threadHeader: { flexDirection: "row", alignItems: "center", gap: spacing.sm, marginTop: spacing.xl },
  threadTitle: { fontFamily: font(600), fontSize: 15, color: colors.onSurface },
  threadSub: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  threadCount: { fontFamily: font(600), fontSize: 12, color: "#fff", backgroundColor: colors.brandPrimary, minWidth: 22, textAlign: "center", paddingHorizontal: 6, paddingVertical: 2, borderRadius: radius.pill, overflow: "hidden" },
  threadBox: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md, marginTop: spacing.sm, gap: spacing.sm },
  threadEmpty: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, textAlign: "center", paddingVertical: spacing.md },
  msgRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  msgRowMine: { justifyContent: "flex-end" },
  flag: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  reportRow: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, minHeight: 44, marginTop: spacing.md },
  reportText: { fontFamily: font(500), fontSize: 14, color: colors.onSurfaceTertiary, textDecorationLine: "underline" },
  msgBubble: { maxWidth: "85%", backgroundColor: colors.surfaceTertiary, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: spacing.sm },
  msgBubbleMine: { backgroundColor: colors.brandPrimary },
  msgAuthor: { fontFamily: font(600), fontSize: 11, color: colors.brandPrimary, marginBottom: 2 },
  msgText: { fontFamily: font(400), fontSize: 14, color: colors.onSurface },
  msgTextMine: { color: colors.onBrandPrimary },
  threadInputRow: { flexDirection: "row", alignItems: "flex-end", gap: spacing.sm, marginTop: spacing.sm },
  threadInput: { flex: 1, minHeight: 44, maxHeight: 120, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 10, fontFamily: font(400), fontSize: 14, color: colors.onSurface },
  threadSend: { width: 44, height: 44, borderRadius: 22, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  threadLoginBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, marginTop: spacing.sm, paddingVertical: 12, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.brandPrimary, backgroundColor: "#E9F0E2" },
  threadLoginText: { fontFamily: font(500), fontSize: 13, color: colors.brandPrimary },
  stickyBar: { position: "absolute", left: 0, right: 0, bottom: 0, backgroundColor: "#FFFFFF", borderTopWidth: 1, borderTopColor: colors.border },
  stickyContent: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: spacing.md, width: "100%", maxWidth: 800, alignSelf: "center" },
  stickyLabel: { fontFamily: titleFont(), fontSize: 19, lineHeight: 24, color: INK },
  ctaBtn: { backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.xl, paddingVertical: 14, borderRadius: radius.pill, alignItems: "center" },
  ctaText: { color: "#FFFFFF", fontFamily: font(600), fontSize: 15 },
});
