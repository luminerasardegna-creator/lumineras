import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, Linking } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Ionicons } from "@expo/vector-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Mesa = {
  id: string; restaurant_name: string; restaurant_address: string;
  restaurant_lat: number; restaurant_lon: number;
  datetime: string; seats_total: number; seats_taken: number;
  host_id: string; host_name: string; note: string;
  attendees: { id: string; name: string }[];
};

export default function MesaDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [mesa, setMesa] = useState<Mesa | null>(null);
  const [loading, setLoading] = useState(true);
  const [acting, setActing] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(async () => {
    const r = await apiFetch(`/api/mesa/${id}`);
    if (r.ok) setMesa(await r.json());
    setLoading(false);
  }, [id, apiFetch]);

  useEffect(() => { load(); }, [load]);

  const isAttending = !!(mesa && user && mesa.attendees.some((a) => a.id === user.id));
  const isHost = !!(mesa && user && mesa.host_id === user.id);
  const full = !!(mesa && mesa.seats_taken >= mesa.seats_total);

  const act = async (action: "join" | "leave") => {
    if (!user) { router.push("/auth"); return; }
    setActing(true); setErr(null);
    const r = await apiFetch(`/api/mesa/${id}/${action}`, { method: "POST" });
    if (r.ok) setMesa(await r.json());
    else { const e = await r.json().catch(() => ({})); setErr(e.detail || "Errore"); }
    setActing(false);
  };

  if (loading) return <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>;
  if (!mesa) return <View style={styles.center}><Text style={styles.meta}>Tavolo non trovato</Text></View>;

  const dt = new Date(mesa.datetime);

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="mesa-detail">
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.iconBtn} testID="mesa-detail-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.headerTitle}>{t(lang, "mesa_title")}</Text>
        <View style={{ width: 40 }} />
      </View>

      <ScrollView contentContainerStyle={{ padding: spacing.lg, paddingBottom: 120 }}>
        <View style={styles.hero}>
          <View style={styles.heroIcon}><Ionicons name="restaurant" size={28} color={colors.moodFood} /></View>
          <Text style={styles.restName}>{mesa.restaurant_name}</Text>
          {!!mesa.restaurant_address && <Text style={styles.meta}>{mesa.restaurant_address}</Text>}
        </View>

        <View style={styles.infoCard}>
          <Row icon="calendar-outline" text={dt.toLocaleString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })} />
          <Row icon="person-outline" text={`${t(lang, "mesa_host")}: ${mesa.host_name}`} />
          <Row icon="people-outline" text={`${mesa.seats_taken}/${mesa.seats_total} ${t(lang, "mesa_seats")}`} />
          <Pressable onPress={() => Linking.openURL(`https://www.openstreetmap.org/?mlat=${mesa.restaurant_lat}&mlon=${mesa.restaurant_lon}#map=17/${mesa.restaurant_lat}/${mesa.restaurant_lon}`)} testID="mesa-map-link">
            <Row icon="map-outline" text="Apri nella mappa" accent />
          </Pressable>
        </View>

        {!!mesa.note && (
          <View style={styles.noteBox}>
            <Text style={styles.noteText}>{mesa.note}</Text>
          </View>
        )}

        <Text style={styles.sectionTitle}>{t(lang, "mesa_attendees")} · {mesa.attendees.length}</Text>
        <View style={styles.attendees}>
          {mesa.attendees.map((a) => (
            <View key={a.id} style={styles.attendee} testID={`attendee-${a.id}`}>
              <View style={styles.avatar}><Text style={styles.avatarText}>{a.name.charAt(0).toUpperCase()}</Text></View>
              <Text style={styles.attendeeName} numberOfLines={1}>{a.name}{a.id === mesa.host_id ? " ⭐" : ""}</Text>
            </View>
          ))}
        </View>

        {err && <Text style={styles.errorText}>{err}</Text>}
      </ScrollView>

      <SafeAreaView edges={["bottom"]} style={styles.stickyBar}>
        {isHost ? (
          <View style={styles.hostTag}><Ionicons name="star" size={16} color={colors.warning} /><Text style={styles.hostTagText}>Sei l&apos;organizzatore di questo tavolo</Text></View>
        ) : isAttending ? (
          <Pressable onPress={() => act("leave")} disabled={acting} style={[styles.leaveBtn, acting && { opacity: 0.6 }]} testID="mesa-leave-btn">
            {acting ? <ActivityIndicator color={colors.error} /> : <Text style={styles.leaveText}>{t(lang, "mesa_leave")}</Text>}
          </Pressable>
        ) : (
          <Pressable onPress={() => act("join")} disabled={acting || full} style={[styles.joinBtn, (acting || full) && { opacity: 0.5 }]} testID="mesa-join-btn">
            {acting ? <ActivityIndicator color="#fff" /> : <Text style={styles.joinText}>{full ? t(lang, "mesa_full") : t(lang, "mesa_join")}</Text>}
          </Pressable>
        )}
      </SafeAreaView>
    </SafeAreaView>
  );
}

const Row = ({ icon, text, accent }: { icon: any; text: string; accent?: boolean }) => (
  <View style={styles.row}>
    <Ionicons name={icon} size={18} color={accent ? colors.brandPrimary : colors.onSurfaceTertiary} />
    <Text style={[styles.rowText, accent && { color: colors.brandPrimary }]}>{text}</Text>
  </View>
);

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  center: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  iconBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  headerTitle: { fontFamily: font(500), fontSize: 18, color: colors.onSurface },
  hero: { alignItems: "center", gap: spacing.sm, marginBottom: spacing.lg },
  heroIcon: { width: 64, height: 64, borderRadius: 32, backgroundColor: colors.moodFood + "18", alignItems: "center", justifyContent: "center" },
  restName: { fontFamily: font(500), fontSize: 22, color: colors.onSurface, textAlign: "center" },
  meta: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, textAlign: "center" },
  infoCard: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.md, gap: spacing.md },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  rowText: { fontFamily: font(400), fontSize: 14, color: colors.onSurface, flex: 1, textTransform: "capitalize" },
  noteBox: { backgroundColor: colors.brandTertiary + "50", borderRadius: radius.md, padding: spacing.md, marginTop: spacing.md },
  noteText: { fontFamily: font(400), fontSize: 14, color: colors.onSurface, lineHeight: 20 },
  sectionTitle: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1, marginTop: spacing.xl, marginBottom: spacing.md },
  attendees: { flexDirection: "row", flexWrap: "wrap", gap: spacing.md },
  attendee: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderRadius: radius.pill, paddingVertical: 6, paddingHorizontal: spacing.md, borderWidth: 1, borderColor: colors.border },
  avatar: { width: 28, height: 28, borderRadius: 14, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  avatarText: { fontFamily: font(500), fontSize: 12, color: colors.onBrandTertiary },
  attendeeName: { fontFamily: font(500), fontSize: 13, color: colors.onSurface, maxWidth: 120 },
  errorText: { color: colors.error, fontFamily: font(500), fontSize: 13, marginTop: spacing.md },
  stickyBar: { position: "absolute", left: 0, right: 0, bottom: 0, paddingHorizontal: spacing.lg, paddingTop: spacing.md, backgroundColor: colors.surfaceSecondary, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  joinBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center" },
  joinText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 15 },
  leaveBtn: { borderWidth: 1, borderColor: colors.error, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center" },
  leaveText: { color: colors.error, fontFamily: font(500), fontSize: 15 },
  hostTag: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, paddingVertical: 14 },
  hostTagText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
});
