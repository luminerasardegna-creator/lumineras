import React, { useEffect, useState, useCallback, useRef } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, Linking, TextInput, KeyboardAvoidingView, Platform, Alert, useWindowDimensions } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter, useFocusEffect } from "expo-router";
import * as Calendar from "expo-calendar";
import { spacing, radius, font, oswald, titleFont, accentFont } from "@/src/theme";
import { colors, BORDEAUX, BRAND_GREEN, INK, LUCE, ROSE, TITLE, WINE } from "@/src/mesaTheme";
import Seats from "@/src/components/Seats";
import ReportSheet, { type Reported } from "@/src/components/ReportSheet";
import NotHere from "@/src/components/NotHere";
import { localeOf, ROME, upFirst } from "@/src/eventTime";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import MesaShareCard from "@/src/components/MesaShareCard";
import { Avatar } from "@/src/avatars";
import { addToCalendarWeb, usesIcsFile } from "@/src/webCalendar";
import OsmMapPreview from "@/src/components/OsmMapPreview";
import { tableArt } from "@/src/venue";
import { ICEBREAKERS, langNames, seatsText, tableName, themeName } from "@/src/tavoli";

type Mesa = {
  id: string; restaurant_name: string; restaurant_address: string;
  restaurant_lat: number; restaurant_lon: number; restaurant_image?: string | null; restaurant_kind?: string;
  datetime: string; seats_total: number; seats_taken: number;
  host_id: string; host_name: string; note: string;
  attendees: { id: string; name: string; avatar?: string | null }[];
  local_food?: boolean; sustainability_avg?: number; sustainability_count?: number; my_rating?: number | null;
  title?: string; theme?: string; languages?: string[]; budget?: number; event_id?: string | null; event_title?: string;
  booked?: boolean; waiting_count?: number; is_waiting?: boolean;
};

const LEAVE_HOURS = 8; // same limit as the server: after this only the organiser can be told

const REMINDER_OPTS: { key: string; days: number }[] = [
  { key: "reminder_1d", days: 1 },
  { key: "reminder_3d", days: 3 },
  { key: "reminder_1w", days: 7 },
];

export default function MesaDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch, user, isFavorite, toggleFavorite } = useAuth();
  const [mesa, setMesa] = useState<Mesa | null>(null);
  const [loading, setLoading] = useState(true);
  const [acting, setActing] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [messages, setMessages] = useState<{ id: string; user_id: string; user_name: string; text: string; created_at: string; to_id?: string | null; to_name?: string | null }[]>([]);
  const [channel, setChannel] = useState<"group" | "private">("group");
  const channelRef = useRef(channel); // a slow reply for the other tab must not overwrite this one
  const [replyTo, setReplyTo] = useState<{ id: string; name: string } | null>(null);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [reminderDays, setReminderDays] = useState(7);
  const pageRef = useRef<ScrollView>(null);
  const { width } = useWindowDimensions();

  const load = useCallback(async () => {
    const r = await apiFetch(`/api/mesa/${id}`);
    if (r.ok) {
      setMesa(await r.json());
    }
    setLoading(false);
  }, [id, apiFetch]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const isAttending = !!(mesa && user && mesa.attendees.some((a) => a.id === user.id));

  const loadMessages = useCallback(async () => {
    if (!isAttending) return;
    const r = await apiFetch(`/api/mesa/${id}/messages?channel=${channel}`);
    if (!r.ok) return;
    const list = await r.json();
    if (channelRef.current === channel) setMessages(list);
  }, [id, apiFetch, isAttending, channel]);

  const openChannel = (c: "group" | "private") => {
    if (c === channel) return;
    channelRef.current = c;
    setMessages([]);
    setReplyTo(null);
    setDraft("");
    setErr(null);
    setChannel(c);
  };

  useEffect(() => {
    if (!isAttending) return;
    loadMessages();
    const iv = setInterval(loadMessages, 30000);
    return () => clearInterval(iv);
  }, [isAttending, loadMessages]);

  const sendMessage = async () => {
    if (!draft.trim()) return;
    setSending(true);
    setErr(null);
    try {
      const r = await apiFetch(`/api/mesa/${id}/messages`, { method: "POST", body: JSON.stringify({ text: draft.trim(), channel, to_id: replyTo?.id || null }) });
      if (r.ok) {
        setDraft("");
        setReplyTo(null);
        await loadMessages();
        setTimeout(() => pageRef.current?.scrollToEnd({ animated: true }), 100);
      } else {
        const e = await r.json().catch(() => ({}));
        setErr(e.detail || "Invio non riuscito");
      }
    } catch {
      setErr("Errore di rete");
    } finally {
      setSending(false);
    }
  };
  const isHost = !!(mesa && user && mesa.host_id === user.id);
  const full = !!(mesa && mesa.seats_taken >= mesa.seats_total);

  const act = async (action: "join" | "leave") => {
    if (!user) { router.push("/auth"); return; }
    if (action === "leave") {
      const ok = Platform.OS === "web"
        ? (typeof window !== "undefined" ? window.confirm(t(lang, "mesa_leave_confirm")) : true)
        : await new Promise<boolean>((res) => Alert.alert(t(lang, "mesa_leave_confirm"), "", [
            { text: "No", style: "cancel", onPress: () => res(false) },
            { text: t(lang, "mesa_leave"), style: "destructive", onPress: () => res(true) },
          ]));
      if (!ok) return;
    }
    setActing(true); setErr(null);
    const r = await apiFetch(`/api/mesa/${id}/${action}`, { method: "POST" });
    if (r.ok) { setMesa(await r.json()); if (action === "leave") { setMessages([]); setDraft(""); } }
    else { const e = await r.json().catch(() => ({})); setErr(e.detail || "Errore"); }
    setActing(false);
  };

  // a question for the table, another one at every press
  const [ice, setIce] = useState(() => Math.floor(Math.random() * ICEBREAKERS.length));

  /** The waiting list of a full table, and the booking confirmed by the organiser. */
  const tell = async (path: "wait" | "booked", body?: object) => {
    if (!user) { router.push({ pathname: "/auth", params: { next: `/mesa/${id}` } }); return; }
    setActing(true); setErr(null);
    try {
      const r = await apiFetch(`/api/mesa/${id}/${path}`, { method: "POST", ...(body ? { body: JSON.stringify(body) } : {}) });
      if (r.ok) setMesa({ ...(await r.json()), my_rating: mesa?.my_rating });
      else { const e = await r.json().catch(() => ({})); setErr(e.detail || t(lang, "pwd_error")); load(); }
    } catch { setErr(t(lang, "pwd_error")); }
    finally { setActing(false); }
  };

  const removeGuest = async (g: { id: string; name: string }) => {
    const question = t(lang, "mesa_remove_confirm").replace("{name}", g.name);
    const ok = Platform.OS === "web"
      ? (typeof window !== "undefined" ? window.confirm(question) : false)
      : await new Promise<boolean>((res) => Alert.alert(t(lang, "mesa_remove"), question, [
          { text: "No", style: "cancel", onPress: () => res(false) },
          { text: t(lang, "mesa_remove"), style: "destructive", onPress: () => res(true) },
        ]));
    if (!ok) return;
    setActing(true); setErr(null);
    try {
      const r = await apiFetch(`/api/mesa/${id}/remove/${g.id}`, { method: "POST" });
      if (r.ok) { setMesa(await r.json()); if (replyTo?.id === g.id) setReplyTo(null); }
      else { const e = await r.json().catch(() => ({})); setErr(e.detail || "Errore"); }
    } catch { setErr("Errore di rete"); }
    finally { setActing(false); }
  };

  const rate = async (stars: number) => {
    if (!user) { router.push("/auth"); return; }
    const r = await apiFetch(`/api/mesa/${id}/rate`, { method: "POST", body: JSON.stringify({ stars }) });
    if (r.ok) setMesa(await r.json());
  };

  const [reported, setReported] = useState<Reported | null>(null);
  const [savingCal, setSavingCal] = useState(false);

  const addToCalendar = async () => {
    if (!mesa) return;
    if (Platform.OS === "web") {
      // on the web the native calendar is not reachable: .ics (iPhone) or Google Calendar (Android/PC)
      const start = new Date(mesa.datetime);
      addToCalendarWeb({
        title: `Sa Mesa · ${mesa.restaurant_name}`,
        start, end: new Date(start.getTime() + 2 * 60 * 60 * 1000),
        location: mesa.restaurant_address || mesa.restaurant_name,
        details: mesa.note || "",
        reminderMinutes: [reminderDays * 24 * 60, 120],
      });
      return;
    }
    try {
      setSavingCal(true);
      let perm = await Calendar.getCalendarPermissionsAsync();
      if (perm.status !== "granted" && perm.canAskAgain) {
        perm = await Calendar.requestCalendarPermissionsAsync();
      }
      if (perm.status !== "granted") {
        Alert.alert(
          t(lang, "mesa_cal_title"),
          t(lang, "mesa_cal_denied"),
          [
            { text: t(lang, "close"), style: "cancel" },
            { text: t(lang, "open_settings"), onPress: () => Linking.openSettings() },
          ],
        );
        return;
      }

      // pick a writable calendar
      let calendarId: string | null = null;
      if (Platform.OS === "ios") {
        try { const def = await Calendar.getDefaultCalendarAsync(); calendarId = def?.id ?? null; } catch { /* fallthrough */ }
      }
      if (!calendarId) {
        const cals = await Calendar.getCalendarsAsync(Calendar.EntityTypes.EVENT);
        const writable = cals.find((c) => c.allowsModifications);
        calendarId = writable?.id ?? cals[0]?.id ?? null;
      }
      if (!calendarId) {
        Alert.alert(t(lang, "mesa_cal_title"), t(lang, "mesa_cal_error"));
        return;
      }

      const start = new Date(mesa.datetime);
      const end = new Date(start.getTime() + 2 * 60 * 60 * 1000);
      await Calendar.createEventAsync(calendarId, {
        title: `Sa Mesa · ${mesa.restaurant_name}`,
        startDate: start,
        endDate: end,
        location: mesa.restaurant_address || mesa.restaurant_name,
        notes: mesa.note || "",
        timeZone: "Europe/Rome",
        alarms: [{ relativeOffset: -reminderDays * 24 * 60 }, { relativeOffset: -120 }],
      });
      Alert.alert(t(lang, "mesa_cal_title"), t(lang, "mesa_cal_ok"));
    } catch (e) {
      Alert.alert(t(lang, "mesa_cal_title"), t(lang, "mesa_cal_error"));
    } finally {
      setSavingCal(false);
    }
  };

  const [shareOpen, setShareOpen] = useState(false);

  const canManage = !!user && !!mesa && (user.id === mesa.host_id || user.role === "admin");

  const confirmDelete = () => {
    if (Platform.OS === "web") {
      if (typeof window !== "undefined" && window.confirm(t(lang, "mesa_delete_confirm_msg"))) doDelete();
      return;
    }
    Alert.alert(
      t(lang, "mesa_delete_confirm_title"),
      t(lang, "mesa_delete_confirm_msg"),
      [
        { text: t(lang, "close"), style: "cancel" },
        { text: t(lang, "mesa_delete"), style: "destructive", onPress: doDelete },
      ],
    );
  };

  const doDelete = async () => {
    const r = await apiFetch(`/api/mesa/${id}`, { method: "DELETE" });
    if (r.ok) (router.canGoBack() ? router.back() : router.replace("/discover"));
    else if (Platform.OS === "web") { if (typeof window !== "undefined") window.alert(t(lang, "mesa_cal_error")); }
    else Alert.alert(t(lang, "mesa_delete_confirm_title"), t(lang, "mesa_cal_error"));
  };

  if (loading) return <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>;
  if (!mesa) return <NotHere title={t(lang, "mesa_gone")} text={t(lang, "mesa_gone_text")} />;

  const dt = new Date(mesa.datetime);
  const LOCALE = localeOf(lang);
  const leaveUntil = new Date(dt.getTime() - LEAVE_HOURS * 60 * 60 * 1000);
  const name = tableName(lang, mesa), langs = langNames(mesa.languages);
  const past = dt.getTime() < Date.now();
  const canLeave = Date.now() < leaveUntil.getTime();
  // in the private tab the organiser always answers one person: picks the message first
  const needsPick = isHost && channel === "private" && !replyTo;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="mesa-detail">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="mesa-detail-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.headerTitle}>{t(lang, "mesa_title")}</Text>
        {user ? (
          <Pressable onPress={() => toggleFavorite("mesa", mesa.id)} style={styles.iconBtn} testID="mesa-fav-btn">
            <Ionicons name={isFavorite("mesa", mesa.id) ? "heart" : "heart-outline"} size={20} color={isFavorite("mesa", mesa.id) ? colors.brandPrimary : colors.onSurface} />
          </Pressable>
        ) : <View style={{ width: 40 }} />}
      </View>

      <ScrollView ref={pageRef} style={{ flex: 1 }} contentContainerStyle={{ paddingBottom: spacing.xl }}>
        <Image source={tableArt(mesa)} style={[styles.photoBanner, width > 800 && styles.photoWide, { height: Math.min(300, Math.max(210, width * 0.54)), ...(width > 800 ? { height: 400 } : {}) }]} contentFit="cover" transition={200} testID="mesa-photo" />
        <View style={styles.body}>
        <View style={styles.hero}>
          <Text style={styles.restName}>{name}</Text>
          {!!mesa.title && !!mesa.theme && <Text style={styles.themeText}>{themeName(lang, mesa.theme)}</Text>}
          {name !== mesa.restaurant_name && <Text style={styles.venueText}>{mesa.restaurant_name}</Text>}
          {!!mesa.restaurant_address && <Text style={styles.meta}>{mesa.restaurant_address}</Text>}
          <View style={styles.chairs}>
            <Seats people={mesa.attendees} total={mesa.seats_total} size={40} max={7} />
            <Text style={styles.chairsText}>{seatsText(lang, mesa)}</Text>
          </View>
        </View>

        <View style={styles.infoCard}>
          <Row icon="calendar-outline" text={upFirst(dt.toLocaleString(localeOf(lang), { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", ...ROME }))} />
          <Row icon="person-outline" text={`${t(lang, "mesa_host")}: ${mesa.host_name}`} />
          <Row icon="people-outline" text={`${mesa.seats_taken}/${mesa.seats_total} ${t(lang, "mesa_seats")}`} />
          {!!langs && <Row icon="chatbubbles-outline" text={langs} />}
          {!!mesa.budget && <Row icon="wallet-outline" text={`${t(lang, "mesa_budget")}: ${t(lang, `mesa_budget_${mesa.budget}`)}`} />}
          {(mesa.waiting_count || 0) > 0 && <Row icon="hourglass-outline" text={`${t(lang, "mesa_wait_n")}: ${mesa.waiting_count}`} />}
          {!!mesa.event_id && (
            <Pressable onPress={() => router.push({ pathname: "/event/[id]", params: { id: String(mesa.event_id) } })} accessibilityRole="link" testID="mesa-event-link">
              <Row icon="ticket-outline" text={`${t(lang, "mesa_around")}: ${mesa.event_title}`} accent />
            </Pressable>
          )}
          <Pressable onPress={() => Linking.openURL(`https://www.openstreetmap.org/?mlat=${mesa.restaurant_lat}&mlon=${mesa.restaurant_lon}#map=17/${mesa.restaurant_lat}/${mesa.restaurant_lon}`)} testID="mesa-map-link">
            <Row icon="map-outline" text={t(lang, "mesa_open_map")} accent />
          </Pressable>
          <OsmMapPreview lat={mesa.restaurant_lat} lon={mesa.restaurant_lon} zoom={16} height={120} borderRadius={radius.lg} />
        </View>

        {(mesa.booked || !past) && (
        <View style={[styles.bookBox, mesa.booked && styles.bookBoxYes]} testID="mesa-booked">
          <Ionicons name={mesa.booked ? "checkmark-circle" : "call-outline"} size={20} color={mesa.booked ? colors.success : INK} />
          <View style={{ flex: 1, gap: 6 }}>
            <Text style={styles.bookText}>{t(lang, mesa.booked ? "mesa_booked_yes" : "mesa_booked_no")}</Text>
            {isHost && !past && (
              <Pressable onPress={() => tell("booked", { booked: !mesa.booked })} disabled={acting} accessibilityRole="button" style={mesa.booked ? styles.undoBtn : styles.bookBtn} testID="mesa-booked-btn">
                <Text style={mesa.booked ? styles.undoText : styles.bookBtnText}>{t(lang, mesa.booked ? "mesa_booked_undo" : "mesa_booked_set")}</Text>
              </Pressable>
            )}
          </View>
        </View>
        )}

        {!!mesa.note && (
          <View style={styles.noteBox}>
            <Text style={styles.noteText}>{mesa.note}</Text>
          </View>
        )}

        <Text style={styles.sectionTitle}>{t(lang, "mesa_attendees")} · {mesa.attendees.length}</Text>
        {!user && mesa.attendees.length > 0 && (
          <Pressable onPress={() => router.push("/auth")}><Text style={styles.chatHint}>{t(lang, "names_login")}</Text></Pressable>
        )}
        <View style={styles.attendees}>
          {mesa.attendees.map((a) => (
            <View key={a.id} style={styles.attendee}>
              <Pressable disabled={!user || a.id.startsWith("anon-")} onPress={() => router.push({ pathname: "/utente/[id]", params: { id: a.id } })} style={styles.attendeeInfo} testID={`attendee-${a.id}`}>
                <Avatar avatar={a.avatar} name={a.name} size={36} />
                {!!a.name && <Text style={styles.attendeeName} numberOfLines={1}>{a.name}{a.id === mesa.host_id ? " ⭐" : ""}</Text>}
              </Pressable>
              {canManage && a.id !== mesa.host_id && (
                <Pressable onPress={() => removeGuest(a)} disabled={acting} hitSlop={6} style={styles.removeBtn} accessibilityRole="button" accessibilityLabel={`${t(lang, "mesa_remove")}: ${a.name}`} testID={`remove-${a.id}`}>
                  <Ionicons name="person-remove-outline" size={16} color={colors.error} />
                  <Text style={styles.removeText}>{t(lang, "mesa_remove")}</Text>
                </Pressable>
              )}
            </View>
          ))}
        </View>

        <View style={styles.ecoCard} testID="mesa-eco-card">
          <View style={styles.ecoHead}>
            <Ionicons name="leaf" size={16} color={colors.success} />
            <Text style={styles.ecoTitle}>{t(lang, "mesa_sustainability")}</Text>
            {mesa.local_food ? (
              <View style={styles.localTag}><Ionicons name="leaf" size={11} color="#fff" /><Text style={styles.localTagText}>{t(lang, "mesa_local_short")}</Text></View>
            ) : null}
          </View>
          {(mesa.sustainability_count || 0) > 0 ? (
            <Text style={styles.ecoAvg}>★ {mesa.sustainability_avg} / 5 · {mesa.sustainability_count} {t(lang, "mesa_votes")}</Text>
          ) : (
            <Text style={styles.ecoAvg}>{t(lang, "mesa_no_votes")}</Text>
          )}
          <Text style={styles.ecoVoteLabel}>{t(lang, "mesa_rate_prompt")}</Text>
          <View style={styles.starsRow}>
            {[1, 2, 3, 4, 5].map((s) => (
              <Pressable key={s} onPress={() => rate(s)} testID={`mesa-star-${s}`} hitSlop={6}>
                <Ionicons name={(mesa.my_rating || 0) >= s ? "star" : "star-outline"} size={30} color="#E0A93B" />
              </Pressable>
            ))}
          </View>
        </View>

        {canManage && (
          <View style={styles.manageRow} testID="mesa-manage-row">
            <Pressable onPress={() => router.push({ pathname: "/create-mesa", params: { editId: mesa.id } })} style={styles.manageBtn} testID="mesa-edit-btn">
              <Ionicons name="create-outline" size={18} color={colors.onSurface} />
              <Text style={styles.manageText}>{t(lang, "mesa_edit")}</Text>
            </Pressable>
            <Pressable onPress={confirmDelete} style={[styles.manageBtn, styles.deleteBtn]} testID="mesa-delete-btn">
              <Ionicons name="trash-outline" size={18} color={colors.error} />
              <Text style={[styles.manageText, { color: colors.error }]}>{t(lang, "mesa_delete")}</Text>
            </Pressable>
          </View>
        )}

        <Text style={styles.reminderLabel}>{t(lang, "mesa_reminder")}</Text>
        {Platform.OS === "web" && !usesIcsFile() ? (
          <Text style={styles.reminderNote}>{t(lang, "mesa_reminder_google")}</Text>
        ) : (
        <View style={styles.reminderRow}>
          {REMINDER_OPTS.map((o) => {
            const active = reminderDays === o.days;
            return (
              <Pressable key={o.days} onPress={() => setReminderDays(o.days)} style={[styles.remPill, active && styles.remPillActive]} testID={`reminder-${o.days}`}>
                <Text style={[styles.remText, active && styles.remTextActive]}>{t(lang, o.key)}</Text>
              </Pressable>
            );
          })}
        </View>
        )}

        <View style={styles.ctaRow}>
          <Pressable onPress={addToCalendar} disabled={savingCal} style={[styles.calBtn, savingCal && { opacity: 0.6 }]} testID="mesa-add-calendar">
            {savingCal ? <ActivityIndicator color={colors.brandPrimary} /> : (
              <>
                <Ionicons name="calendar" size={18} color={colors.brandPrimary} />
                <Text style={styles.calText}>{t(lang, "mesa_add_calendar")}</Text>
              </>
            )}
          </Pressable>
          <Pressable onPress={() => setShareOpen(true)} style={styles.shareBtn} testID="mesa-share-btn">
            <Ionicons name="share-social" size={18} color={colors.onSurface} />
            <Text style={styles.shareText}>{t(lang, "mesa_share")}</Text>
          </Pressable>
        </View>

        <View style={styles.disclaimer} testID="mesa-disclaimer">
          <Ionicons name="information-circle-outline" size={18} color={BORDEAUX} />
          <Text style={styles.disclaimerText}>{t(lang, "mesa_disclaimer")}</Text>
        </View>

        {err && <Text style={styles.errorText}>{err}</Text>}

        {isAttending && (
          <View style={styles.chatSection} testID="mesa-chat">
            <Text style={styles.sectionTitle}>{t(lang, "chat_section")}</Text>
            <View style={styles.chatTabs}>
              {(["group", "private"] as const).map((c) => (
                <Pressable key={c} onPress={() => openChannel(c)} style={[styles.chatTab, channel === c && styles.chatTabActive]} accessibilityRole="tab" accessibilityState={{ selected: channel === c }} testID={`chat-tab-${c}`}>
                  <Ionicons name={c === "group" ? "people-outline" : "lock-closed-outline"} size={15} color={channel === c ? "#fff" : colors.onSurfaceTertiary} />
                  <Text style={[styles.chatTabText, channel === c && { color: "#fff" }]}>{t(lang, c === "group" ? "chat_tab_group" : isHost ? "chat_tab_private_host" : "chat_tab_private")}</Text>
                </Pressable>
              ))}
            </View>
            <Text style={styles.chatHint}>{t(lang, channel === "group" ? "chat_group_hint" : isHost ? "chat_host_hint" : "chat_guest_hint")}</Text>
            <View style={styles.chatBox}>
              {messages.length === 0 ? (
                <Text style={styles.chatEmpty}>{t(lang, channel === "group" ? "chat_group_empty" : "chat_private_empty")}</Text>
              ) : (
                messages.map((m) => {
                  const mine = m.user_id === user?.id;
                  const canReply = isHost && !mine && channel === "private";
                  return (
                    <Pressable key={m.id} disabled={!canReply} onPress={() => setReplyTo({ id: m.user_id, name: m.user_name })} style={[styles.bubbleRow, mine && { justifyContent: "flex-end" }]} testID={`chat-msg-${m.id}`}>
                      <View style={[styles.bubble, mine ? styles.bubbleMine : styles.bubbleOther]}>
                        {!mine && <Text style={styles.bubbleName}>{m.user_name}{m.user_id === mesa.host_id ? " ⭐" : ""}</Text>}
                        {mine && isHost && channel === "private" && <Text style={[styles.bubbleName, { color: colors.onBrandPrimary }]}>→ {m.to_name || t(lang, "chat_to_all")}</Text>}
                        <Text style={[styles.bubbleText, mine && { color: colors.onBrandPrimary }]}>{m.text}</Text>
                      </View>
                      {!mine && (
                        <Pressable onPress={() => setReported({ kind: "mesa_message", id: m.id })} hitSlop={8} style={styles.flag} accessibilityRole="button" accessibilityLabel={t(lang, "rep_message")} testID={`report-msg-${m.id}`}>
                          <Ionicons name="flag-outline" size={16} color={colors.muted} />
                        </Pressable>
                      )}
                    </Pressable>
                  );
                })
              )}
            </View>
            {replyTo && (
              <Pressable onPress={() => setReplyTo(null)} style={styles.replyTag} testID="chat-reply-tag">
                <Text style={styles.replyTagText}>{t(lang, "chat_reply_to")} {replyTo.name}</Text>
                <Ionicons name="close" size={14} color={colors.onSurfaceTertiary} />
              </Pressable>
            )}
            {channel === "group" && (
              <View style={styles.iceBox} testID="mesa-ice">
                <Text style={styles.iceTitle}>{t(lang, "mesa_ice")}</Text>
                <Text style={styles.iceText}>{t(lang, ICEBREAKERS[ice])}</Text>
                <View style={styles.iceRow}>
                  <Pressable onPress={() => setDraft(t(lang, ICEBREAKERS[ice]))} style={styles.bookBtn} accessibilityRole="button" testID="mesa-ice-send"><Text style={styles.bookBtnText}>{t(lang, "mesa_ice_send")}</Text></Pressable>
                  <Pressable onPress={() => setIce((n) => (n + 1) % ICEBREAKERS.length)} style={styles.undoBtn} accessibilityRole="button" testID="mesa-ice-next"><Text style={styles.undoText}>{t(lang, "mesa_ice_next")}</Text></Pressable>
                </View>
              </View>
            )}
            <View style={styles.chatInputInline}>
              <TextInput
                value={draft}
                onChangeText={setDraft}
                style={styles.chatInput}
                editable={!needsPick}
                placeholder={t(lang, channel === "group" ? "chat_group_placeholder" : needsPick ? "chat_pick_reply" : isHost ? "chat_reply_to" : "chat_placeholder")}
                placeholderTextColor={colors.muted}
                testID="chat-input"
                onSubmitEditing={sendMessage}
                returnKeyType="send"
                maxLength={500}
              />
              <Pressable onPress={sendMessage} disabled={sending || needsPick || !draft.trim()} style={[styles.sendBtn, (sending || !draft.trim()) && { opacity: 0.5 }]} testID="chat-send">
                <Ionicons name="send" size={18} color={colors.onBrandPrimary} />
              </Pressable>
            </View>
          </View>
        )}
        </View>
      </ScrollView>

      <ReportSheet what={reported} onClose={() => setReported(null)} />
      <SafeAreaView edges={["bottom"]} style={styles.footer}>
        {err && <Text style={styles.chatError} testID="chat-error">{err}</Text>}

        {isHost ? (
          <View style={styles.hostTag}><Ionicons name="star" size={16} color={colors.warning} /><Text style={styles.hostTagText}>{t(lang, "mesa_you_host")}</Text></View>
        ) : isAttending ? (
          canLeave ? (
            <View style={{ gap: 6 }}>
              <Text style={styles.leaveHint}>{t(lang, "mesa_leave_until")} {leaveUntil.toLocaleString(LOCALE, { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", ...ROME })}</Text>
              <Pressable onPress={() => act("leave")} disabled={acting} style={[styles.leaveBtn, acting && { opacity: 0.6 }]} testID="mesa-leave-btn">
                {acting ? <ActivityIndicator color={colors.error} /> : <Text style={styles.leaveText}>{t(lang, "mesa_leave")}</Text>}
              </Pressable>
            </View>
          ) : (
            <View style={{ gap: 6 }} testID="mesa-leave-locked">
              <Text style={styles.leaveHint}>{t(lang, "mesa_leave_locked")}</Text>
              <Pressable onPress={() => { openChannel("private"); setTimeout(() => pageRef.current?.scrollToEnd({ animated: true }), 100); }} style={styles.writeHostBtn} testID="mesa-write-host">
                <Text style={styles.writeHostText}>{t(lang, "mesa_write_host")}</Text>
              </Pressable>
            </View>
          )
        ) : full && !past ? (
          <View style={{ gap: 6 }} testID="mesa-wait">
            <Text style={styles.leaveHint}>{mesa.is_waiting ? t(lang, "mesa_wait_on") : t(lang, "mesa_full")}</Text>
            <Pressable onPress={() => tell("wait")} disabled={acting} accessibilityRole="button" style={[mesa.is_waiting ? styles.writeHostBtn : styles.joinBtn, acting && { opacity: 0.6 }]} testID="mesa-wait-btn">
              <Text style={mesa.is_waiting ? styles.writeHostText : styles.joinText}>{t(lang, mesa.is_waiting ? "mesa_wait_off" : "mesa_wait")}</Text>
            </Pressable>
          </View>
        ) : (
          <Pressable onPress={() => act("join")} disabled={acting || full} style={[styles.joinBtn, (acting || full) && { opacity: 0.5 }]} testID="mesa-join-btn">
            {acting ? <ActivityIndicator color="#fff" /> : <Text style={styles.joinText}>{full ? t(lang, "mesa_full") : t(lang, "mesa_join")}</Text>}
          </Pressable>
        )}
      </SafeAreaView>
      <MesaShareCard mesa={mesa} visible={shareOpen} onClose={() => setShareOpen(false)} lang={lang} />
    </SafeAreaView>
  );
}

const Row = ({ icon, text, accent }: { icon: any; text: string; accent?: boolean }) => (
  <View style={styles.row}>
    <View style={styles.rowIcon}><Ionicons name={icon} size={18} color={BORDEAUX} /></View>
    <Text style={[styles.rowText, accent && { color: colors.brandPrimary }]}>{text}</Text>
  </View>
);

const styles = StyleSheet.create({
  themeText: { fontFamily: font(500), fontSize: 14, color: BORDEAUX },
  venueText: { fontFamily: font(600), fontSize: 16, color: INK, textAlign: "center" },
  bookBox: { flexDirection: "row", gap: spacing.md, alignItems: "flex-start", backgroundColor: LUCE, borderRadius: 20, padding: spacing.lg, marginTop: spacing.md },
  bookBoxYes: { backgroundColor: colors.success + "18" },
  bookText: { fontFamily: font(500), fontSize: 15, lineHeight: 21, color: INK },
  bookBtn: { alignSelf: "flex-start", minHeight: 44, justifyContent: "center", paddingHorizontal: spacing.lg, borderRadius: radius.pill, backgroundColor: WINE },
  bookBtnText: { fontFamily: font(600), fontSize: 14, color: "#FFFFFF" },
  undoBtn: { alignSelf: "flex-start", minHeight: 44, justifyContent: "center", paddingHorizontal: spacing.sm },
  undoText: { fontFamily: font(500), fontSize: 14, color: INK, textDecorationLine: "underline" },
  iceBox: { backgroundColor: ROSE, borderRadius: 20, padding: spacing.lg, gap: 6, marginTop: spacing.md },
  iceTitle: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  iceText: { fontFamily: accentFont(), fontSize: 18, lineHeight: 24, color: INK },
  iceRow: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  disclaimer: { flexDirection: "row", gap: 8, alignItems: "flex-start", backgroundColor: ROSE, borderRadius: 16, padding: 12, marginVertical: 12 },
  disclaimerText: { flex: 1, fontFamily: font(500), fontSize: 13, lineHeight: 18, color: colors.onSurface },
  container: { flex: 1, backgroundColor: colors.surface },
  center: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: BORDEAUX },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  headerTitle: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: "#FFFFFF" },
  hero: { alignItems: "center", gap: spacing.sm, marginBottom: spacing.lg },
  body: { padding: spacing.lg, width: "100%", maxWidth: 760, alignSelf: "center" },
  chairs: { alignItems: "center", gap: 6, marginTop: spacing.sm },
  chairsText: { fontFamily: font(600), fontSize: 15, color: WINE },
  rowIcon: { width: 36, height: 36, borderRadius: 18, backgroundColor: ROSE, alignItems: "center", justifyContent: "center" },
  photoWide: { maxWidth: 728, alignSelf: "center", borderRadius: 24, marginTop: spacing.lg },
  photoBanner: { width: "100%", backgroundColor: colors.surfaceTertiary },
  reminderLabel: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1, marginTop: spacing.lg, marginBottom: spacing.sm },
  manageRow: { flexDirection: "row", gap: spacing.md, marginTop: spacing.md },
  manageBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, paddingVertical: 12, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  deleteBtn: { borderColor: colors.error + "55", backgroundColor: "#FFFFFF" },
  manageText: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  reminderNote: { fontFamily: font(400), fontSize: 13, lineHeight: 19, color: colors.onSurfaceTertiary, marginBottom: spacing.md },
  reminderRow: { flexDirection: "row", gap: spacing.sm },
  remPill: { flex: 1, paddingVertical: 9, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary, alignItems: "center" },
  remPillActive: { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
  remText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  remTextActive: { color: colors.onBrandPrimary },
  ctaRow: { flexDirection: "row", gap: spacing.md, marginTop: spacing.md },
  calBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, paddingVertical: 13, paddingHorizontal: spacing.md, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.brandPrimary, backgroundColor: "#E9F0E2" },
  calText: { flexShrink: 1, fontFamily: font(500), fontSize: 13, lineHeight: 17, color: colors.brandPrimary },
  shareBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, paddingVertical: 13, paddingHorizontal: spacing.lg, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  shareText: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  restName: { fontFamily: oswald(600), fontSize: 30, lineHeight: 36, color: BORDEAUX, textAlign: "center", letterSpacing: 0.3 },
  meta: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  infoCard: { backgroundColor: colors.surfaceSecondary, borderRadius: 20, padding: spacing.lg, gap: spacing.md, boxShadow: "0px 4px 18px rgba(123,30,58,0.10)" },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  rowText: { fontFamily: font(400), fontSize: 16, lineHeight: 22, color: colors.onSurface, flex: 1 },
  noteBox: { backgroundColor: LUCE, borderRadius: 16, padding: spacing.lg, marginTop: spacing.md },
  noteText: { fontFamily: font(400), fontSize: 16, color: colors.onSurface, lineHeight: 23 },
  sectionTitle: { fontFamily: accentFont(), fontSize: 24, lineHeight: 30, color: TITLE, marginTop: spacing.xl, marginBottom: spacing.md },
  attendees: { flexDirection: "row", flexWrap: "wrap", gap: spacing.md },
  attendee: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderRadius: radius.pill, paddingVertical: 6, paddingHorizontal: spacing.md, borderWidth: 1, borderColor: colors.border },
  avatar: { width: 28, height: 28, borderRadius: 14, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  avatarText: { fontFamily: font(500), fontSize: 12, color: colors.onBrandTertiary },
  attendeeInfo: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  removeBtn: { flexDirection: "row", alignItems: "center", gap: 5, minHeight: 36, paddingLeft: spacing.sm, borderLeftWidth: 1, borderLeftColor: colors.border },
  removeText: { fontFamily: font(500), fontSize: 12.5, color: colors.error },
  attendeeName: { fontFamily: font(500), fontSize: 13, color: colors.onSurface, maxWidth: 120 },
  errorText: { color: colors.error, fontFamily: font(500), fontSize: 13, marginTop: spacing.md },
  chatSection: { marginTop: spacing.xl },
  chatTabs: { flexDirection: "row", gap: spacing.sm, marginBottom: spacing.sm },
  chatTab: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, minHeight: 44, paddingHorizontal: spacing.sm, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  chatTabActive: { backgroundColor: BRAND_GREEN, borderColor: BRAND_GREEN },
  chatTabText: { fontFamily: font(600), fontSize: 13, color: colors.onSurfaceTertiary },
  leaveHint: { fontFamily: font(400), fontSize: 12.5, lineHeight: 18, color: colors.onSurfaceTertiary, textAlign: "center" },
  writeHostBtn: { borderWidth: 1, borderColor: BRAND_GREEN, borderRadius: radius.pill, paddingVertical: 12, alignItems: "center" },
  writeHostText: { color: BRAND_GREEN, fontFamily: font(600), fontSize: 15 },
  chatHint: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginBottom: spacing.sm },
  chatInputInline: { flexDirection: "row", alignItems: "center", gap: spacing.sm, marginTop: spacing.md },
  replyTag: { flexDirection: "row", alignItems: "center", alignSelf: "flex-start", gap: 6, marginTop: spacing.sm, paddingHorizontal: 10, paddingVertical: 4, borderRadius: radius.pill, backgroundColor: colors.surfaceSecondary },
  replyTagText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  chatBox: { gap: spacing.sm },
  chatEmpty: { fontFamily: font(400), fontSize: 13, color: colors.muted, textAlign: "center", paddingVertical: spacing.md },
  flag: { width: 32, height: 32, alignItems: "center", justifyContent: "center", alignSelf: "center" },
  bubbleRow: { flexDirection: "row" },
  bubble: { maxWidth: "80%", borderRadius: radius.lg, paddingHorizontal: spacing.md, paddingVertical: spacing.sm },
  bubbleMine: { backgroundColor: BRAND_GREEN, borderBottomRightRadius: 4 },
  bubbleOther: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderBottomLeftRadius: 4 },
  bubbleName: { fontFamily: font(600), fontSize: 11, color: BRAND_GREEN, marginBottom: 2 },
  bubbleText: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, lineHeight: 19 },
  chatInputBar: { flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm },
  chatInput: { flex: 1, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.pill, paddingHorizontal: spacing.md, paddingVertical: 10, fontFamily: font(400), fontSize: 14, color: colors.onSurface },
  sendBtn: { width: 42, height: 42, borderRadius: 21, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  footer: { paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.sm, backgroundColor: colors.surfaceSecondary, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  chatError: { fontFamily: font(500), fontSize: 12, color: colors.error, marginBottom: spacing.sm, textAlign: "center" },
  joinBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, minHeight: 56, justifyContent: "center", alignItems: "center" },
  joinText: { color: colors.onBrandPrimary, fontFamily: font(600), fontSize: 18 },
  leaveBtn: { borderWidth: 1, borderColor: colors.error, borderRadius: radius.pill, paddingVertical: 12, alignItems: "center" },
  leaveText: { color: colors.error, fontFamily: font(500), fontSize: 15 },
  hostTag: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, paddingVertical: 10 },
  hostTagText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  ecoCard: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.success + "40", padding: spacing.md, marginTop: spacing.md },
  ecoHead: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  ecoTitle: { fontFamily: font(600), fontSize: 14, color: colors.onSurface, flex: 1 },
  localTag: { flexDirection: "row", alignItems: "center", gap: 3, backgroundColor: colors.success, paddingHorizontal: spacing.sm, paddingVertical: 3, borderRadius: radius.pill },
  localTagText: { fontFamily: font(500), fontSize: 10, color: "#fff" },
  ecoAvg: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: spacing.sm },
  ecoVoteLabel: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: spacing.md },
  starsRow: { flexDirection: "row", gap: spacing.sm, marginTop: spacing.xs },
});
