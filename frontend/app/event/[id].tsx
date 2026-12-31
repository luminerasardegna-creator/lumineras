import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, TextInput, Share, Platform } from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import EventCover from "@/src/components/EventCover";
import { LinearGradient } from "expo-linear-gradient";
import Ionicons from "@react-native-vector-icons/ionicons";
import MaterialCommunityIcons from "@react-native-vector-icons/material-design-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, moodColor, TITLE, INK, LUCE, ON_DARK, monoFont, accentFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { confirmDeleteEvent } from "@/src/deletedEvents";
import { hasTime } from "@/src/eventTime";
import { t, localizedTitle, localizedDesc, localizedMood, isAutoTranslated, Lang } from "@/src/i18n";
import AdultAsk from "@/src/components/AdultAsk";
import ReportSheet, { type Reported } from "@/src/components/ReportSheet";
import { ShareCardModal } from "@/src/components/MesaShareCard";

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
          apiFetch(`/api/events/${id}`),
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
      loadMessages().catch(() => {});
    })();
  }, [id, apiFetch, loadMessages]);

  if (loading) {
    return <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>;
  }
  if (!event) {
    return <View style={styles.center}><Text style={styles.errorText}>Event not found</Text></View>;
  }

  const start = new Date(event.start_datetime);
  const dateLabel = start.toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { weekday: "long", day: "numeric", month: "long" });
  const timeLabel = !hasTime(event.start_datetime) ? "" : start.toLocaleTimeString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { hour: "2-digit", minute: "2-digit" });
  const when = timeLabel ? `${dateLabel} · ${timeLabel}` : dateLabel;

  const shareEvent = () => setShareOpen(true);
  const openLink = (url: string) => {
    apiFetch(`/api/events/${event.id}/click?kind=link`, { method: "POST" }).catch(() => { /* counting must never disturb the visitor */ });
    openOut(url);
  };

  return (
    <View style={styles.container} testID="event-detail">
      <ScrollView contentContainerStyle={{ paddingBottom: 120 }} showsVerticalScrollIndicator={false}>
        <View style={[styles.hero, (globalThis as any).__solo && { height: 270, backgroundColor: "#1F5697" }]}>
          <EventCover uri={event.image_url} seed={event.id} moodId={event.mood_ids?.[0]} style={styles.heroImage} />
          {!(globalThis as any).__solo && <LinearGradient colors={["rgba(20,58,104,0.25)", "rgba(20,58,104,0)", "rgba(20,58,104,0)", "rgba(20,58,104,1)", "rgba(20,58,104,1)"]} locations={[0, 0.2, 0.42, 0.7, 1]} style={StyleSheet.absoluteFill} />}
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
              <Pressable onPress={shareEvent} style={styles.backBtn} testID="event-share-btn">
                <Ionicons name="share-social-outline" size={20} color="#fff" />
              </Pressable>
              {user && (
                <Pressable onPress={() => toggleFavorite("event", event.id)} style={styles.backBtn} testID="event-fav-btn">
                  <Ionicons name={isFavorite("event", event.id) ? "heart" : "heart-outline"} size={22} color={isFavorite("event", event.id) ? colors.brandPrimary : "#fff"} />
                </Pressable>
              )}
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
              <Text style={styles.desc}>{localizedDesc(lang as Lang, event)}</Text>
            </>
          ) : (
            <>
              <Text style={styles.sectionTitle}>{t(lang as Lang, "field_desc")}</Text>
              {aiDesc ? (
                <>
                  <Text style={styles.desc}>{aiDesc}</Text>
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

          {event.source_name ? (
            <Pressable
              onPress={() => { if (event.source_url) openLink(event.source_url); }}
              style={styles.sourceRow}
              testID="event-source-link"
            >
              <Ionicons name="link-outline" size={16} color={colors.brandPrimary} />
              <Text style={styles.sourceText} numberOfLines={1}>
                {lang === "de" ? "Quelle" : lang === "en" ? "Source" : "Fonte"}: {event.source_name}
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
                    <Pressable key={p.id} style={styles.poiCard} testID={`poi-${p.id}`} onPress={() => router.push({ pathname: "/poi/[id]", params: { id: String(p.id), name: p.name, kind: p.kind, description: p.description || "", source_name: p.source_name || "", source_url: p.source_url || "", distance_km: p.distance_km != null ? String(p.distance_km) : "", image_url: p.image_url || "", lat: String(p.latitude), lon: String(p.longitude) } })}>
                      {p.image_url ? (
                        <Image source={{ uri: p.image_url }} style={styles.poiImage} contentFit="cover" />
                      ) : (
                        <View style={[styles.poiImage, styles.poiImagePlaceholder]}>
                          {p.kind === "museum" ? (
                            <MaterialCommunityIcons name="bank" size={30} color={colors.brandPrimary} />
                          ) : (
                            <Ionicons name={pIcon as any} size={30} color={colors.brandPrimary} />
                          )}
                        </View>
                      )}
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

      <SafeAreaView edges={["bottom"]} style={styles.stickyBar}>
        <View style={styles.stickyContent}>
          <View style={{ flex: 1 }}>
            <Text style={styles.stickyLabel}>{event.is_free ? t(lang, "free") : event.price ? `€ ${event.price}` : ""}</Text>
            <Text style={styles.stickyTime}>{when}</Text>
          </View>
          <Pressable
            onPress={() => { const u = event.ticket_link || event.source_url; if (u) openLink(u); }}
            style={[styles.ctaBtn, !(event.ticket_link || event.source_url) && { opacity: 0.5 }]}
            disabled={!(event.ticket_link || event.source_url)}
            testID="event-cta-btn"
          >
            <Text style={styles.ctaText}>{t(lang, "get_tickets")}</Text>
          </Pressable>
        </View>
      </SafeAreaView>
      <AdultAsk visible={askAdult} onClose={() => setAskAdult(false)} onYes={() => { setAskAdult(false); generateDesc(true); }} />
      <ReportSheet what={reported} onClose={() => setReported(null)} />
      <ShareCardModal
        visible={shareOpen}
        onClose={() => setShareOpen(false)}
        lang={lang}
        cardUrl={`${API}/api/share/event/${event.id}/card.png`}
        link={`${API}/api/share/event/${event.id}`}
        message={`✨ ${localizedTitle(lang as Lang, event)}\n📅 ${when}\n📍 ${event.location_name}\n${API}/api/share/event/${event.id}`}
        title={`${localizedTitle(lang as Lang, event)} · LUMI`}
        testPrefix="event-sharecard"
        storyUrl={`${API}/api/share/event/${event.id}/story.jpg`}
        storyLink={Platform.OS === "web" && typeof window !== "undefined" ? `${window.location.origin}/event/${event.id}` : undefined}
      />
    </View>
  );
}

const InfoItem = ({ icon, primary, secondary }: { icon: any; primary: string; secondary?: string }) => (
  <View style={styles.infoItem}>
    <Ionicons name={icon} size={18} color={colors.brandPrimary} />
    <View style={{ flex: 1 }}>
      <Text style={styles.infoPrimary} numberOfLines={1}>{primary}</Text>
      {!!secondary && <Text style={styles.infoSecondary} numberOfLines={2}>{secondary}</Text>}
    </View>
  </View>
);

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  center: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: colors.surface },
  errorText: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
  hero: { height: 380, position: "relative" },
  heroImage: { position: "absolute", top: 0, left: 0, right: 0, height: 270, backgroundColor: colors.surfaceTertiary },
  heroTop: { position: "absolute", top: 0, left: 0, right: 0, padding: spacing.lg, flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  backBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: INK, alignItems: "center", justifyContent: "center" },
  heroBottom: { position: "absolute", left: spacing.lg, right: spacing.lg, bottom: spacing.lg, gap: spacing.md },
  moodBadgeRow: { flexDirection: "row", gap: spacing.sm, flexWrap: "wrap" },
  moodBadge: { backgroundColor: "#FFFFFF", paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill },
  moodBadgeText: { color: "#fff", fontFamily: font(500), fontSize: 11 },
  heroTitle: { color: "#FFFFFF", fontFamily: titleFont(700), fontSize: 32, lineHeight: 38 },
  body: { padding: spacing.lg, gap: spacing.md },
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
  stickyContent: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: spacing.md },
  stickyLabel: { fontFamily: titleFont(), fontSize: 19, lineHeight: 24, color: INK },
  stickyTime: { fontFamily: monoFont(), fontSize: 13, color: INK, marginTop: 2 },
  ctaBtn: { backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.xl, paddingVertical: 14, borderRadius: radius.pill },
  ctaText: { color: "#FFFFFF", fontFamily: font(600), fontSize: 15 },
});
