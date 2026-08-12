import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, Linking } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { Ionicons } from "@expo/vector-icons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, moodColor } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedTitle, localizedDesc, localizedMood, isAutoTranslated, Lang } from "@/src/i18n";

export default function EventDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch, isFavorite, toggleFavorite, user } = useAuth();
  const [event, setEvent] = useState<any>(null);
  const [pois, setPois] = useState<any[]>([]);
  const [moods, setMoods] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      const [ev, po, mo] = await Promise.all([
        apiFetch(`/api/events/${id}`),
        apiFetch(`/api/events/${id}/nearby-pois?radius_km=20`),
        apiFetch(`/api/moods`),
      ]);
      if (ev.ok) setEvent(await ev.json());
      if (po.ok) setPois(await po.json());
      if (mo.ok) setMoods(await mo.json());
      setLoading(false);
    })();
  }, [id, apiFetch]);

  if (loading) {
    return <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>;
  }
  if (!event) {
    return <View style={styles.center}><Text style={styles.errorText}>Event not found</Text></View>;
  }

  const start = new Date(event.start_datetime);
  const dateLabel = start.toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { weekday: "long", day: "numeric", month: "long" });
  const timeLabel = start.toLocaleTimeString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { hour: "2-digit", minute: "2-digit" });

  return (
    <View style={styles.container} testID="event-detail">
      <ScrollView contentContainerStyle={{ paddingBottom: 120 }} showsVerticalScrollIndicator={false}>
        <View style={styles.hero}>
          <Image
            source={{ uri: event.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=1200" }}
            style={styles.heroImage}
            contentFit="cover"
          />
          <LinearGradient colors={["rgba(28,28,26,0.5)", "transparent", "rgba(28,28,26,0.85)"]} locations={[0, 0.4, 1]} style={StyleSheet.absoluteFill} />
          <SafeAreaView edges={["top"]} style={styles.heroTop}>
            <Pressable onPress={() => router.back()} style={styles.backBtn} testID="event-back-btn">
              <Ionicons name="chevron-back" size={22} color="#fff" />
            </Pressable>
            {user && (
              <Pressable onPress={() => toggleFavorite("event", event.id)} style={styles.backBtn} testID="event-fav-btn">
                <Ionicons name={isFavorite("event", event.id) ? "heart" : "heart-outline"} size={22} color={isFavorite("event", event.id) ? colors.brandPrimary : "#fff"} />
              </Pressable>
            )}
          </SafeAreaView>
          <View style={styles.heroBottom}>
            <View style={styles.moodBadgeRow}>
              {(event.mood_ids || []).map((mid: string) => {
                const m = moods.find(x => x.id === mid);
                if (!m) return null;
                return (
                  <View key={mid} style={[styles.moodBadge, { backgroundColor: moodColor(mid) }]}>
                    <Text style={styles.moodBadgeText}>{localizedMood(lang as Lang, m)}</Text>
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
          ) : null}

          {event.source_name ? (
            <Pressable
              onPress={() => event.source_url && Linking.openURL(event.source_url)}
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
                {pois.map((p) => (
                  <View key={p.id} style={styles.poiCard} testID={`poi-${p.id}`}>
                    <Image source={{ uri: p.image_url }} style={styles.poiImage} contentFit="cover" />
                    <View style={styles.poiKindBadge}><Text style={styles.poiKindText}>{p.kind}</Text></View>
                    <Text style={styles.poiName} numberOfLines={2}>{p.name}</Text>
                    <Text style={styles.poiDistance}>{p.distance_km?.toFixed(1)} km</Text>
                  </View>
                ))}
              </ScrollView>
            </>
          )}
        </View>
      </ScrollView>

      <SafeAreaView edges={["bottom"]} style={styles.stickyBar}>
        <View style={styles.stickyContent}>
          <View style={{ flex: 1 }}>
            <Text style={styles.stickyLabel}>{event.is_free ? t(lang, "free") : event.price ? `€ ${event.price}` : ""}</Text>
            <Text style={styles.stickyTime}>{dateLabel} · {timeLabel}</Text>
          </View>
          <Pressable
            onPress={() => event.ticket_link && Linking.openURL(event.ticket_link)}
            style={[styles.ctaBtn, !event.ticket_link && !event.is_free && { opacity: 0.5 }]}
            disabled={!event.ticket_link && !event.is_free}
            testID="event-cta-btn"
          >
            <Text style={styles.ctaText}>{t(lang, "get_tickets")}</Text>
          </Pressable>
        </View>
      </SafeAreaView>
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
  heroImage: { ...StyleSheet.absoluteFillObject, backgroundColor: colors.surfaceTertiary },
  heroTop: { position: "absolute", top: 0, left: 0, right: 0, padding: spacing.lg, flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  backBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: "rgba(0,0,0,0.35)", alignItems: "center", justifyContent: "center" },
  heroBottom: { position: "absolute", left: spacing.lg, right: spacing.lg, bottom: spacing.lg, gap: spacing.md },
  moodBadgeRow: { flexDirection: "row", gap: spacing.sm, flexWrap: "wrap" },
  moodBadge: { paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill },
  moodBadgeText: { color: "#fff", fontFamily: font(500), fontSize: 11 },
  heroTitle: { color: "#fff", fontFamily: titleFont(700), fontSize: 28, lineHeight: 34 },
  body: { padding: spacing.lg, gap: spacing.md },
  infoRow: { gap: spacing.md },
  infoItem: { flexDirection: "row", gap: spacing.md, alignItems: "flex-start", backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, padding: spacing.md, borderWidth: 1, borderColor: colors.border },
  infoPrimary: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  infoSecondary: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  distancePill: { alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary },
  distanceText: { fontFamily: font(500), fontSize: 12, color: colors.onSurface },
  transBadge: { alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 5, marginTop: spacing.md, paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill, backgroundColor: colors.brandTertiary + "22", borderWidth: 1, borderColor: colors.brandTertiary + "55" },
  transBadgeText: { fontFamily: font(500), fontSize: 11, color: colors.brandPrimary, letterSpacing: 0.3 },
  sectionTitle: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1, marginTop: spacing.lg, marginBottom: spacing.sm },
  desc: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurface },
  sourceRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, marginTop: spacing.md, padding: spacing.md, backgroundColor: colors.brandTertiary + "40", borderRadius: radius.md },
  sourceText: { flex: 1, fontFamily: font(500), fontSize: 13, color: colors.brandPrimary },
  poiCard: { width: 160, gap: 4 },
  poiImage: { width: 160, height: 100, borderRadius: radius.md, backgroundColor: colors.surfaceTertiary },
  poiKindBadge: { position: "absolute", top: 8, left: 8, backgroundColor: "rgba(255,255,255,0.9)", paddingHorizontal: 8, paddingVertical: 2, borderRadius: radius.pill },
  poiKindText: { fontFamily: font(500), fontSize: 9, color: colors.onSurface, textTransform: "uppercase", letterSpacing: 0.5 },
  poiName: { fontFamily: font(500), fontSize: 13, color: colors.onSurface, marginTop: spacing.sm },
  poiDistance: { fontFamily: font(400), fontSize: 11, color: colors.onSurfaceTertiary },
  stickyBar: { position: "absolute", left: 0, right: 0, bottom: 0, backgroundColor: colors.surfaceSecondary, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.border },
  stickyContent: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: spacing.md },
  stickyLabel: { fontFamily: font(500), fontSize: 16, color: colors.onSurface },
  stickyTime: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  ctaBtn: { backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.xl, paddingVertical: 14, borderRadius: radius.pill },
  ctaText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 14 },
});
