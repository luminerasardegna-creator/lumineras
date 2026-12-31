import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { placeParams } from "@/src/places";

const SLOT_ICON: Record<string, string> = {
  Mattina: "sunny-outline", Pomeriggio: "partly-sunny-outline", Aperitivo: "wine-outline", Sera: "moon-outline",
};

/** A shared itinerary, opened from a link (story, WhatsApp...): read-only, anyone can see it. */
export default function SharedItinerary() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [itin, setItin] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const r = await apiFetch(`/api/itineraries/${id}/public`);
        if (r.ok) setItin(await r.json());
      } catch { /* shown as not found */ }
      setLoading(false);
    })();
  }, [id, apiFetch]);

  const openStep = (step: any) => {
    if (step.event) router.push({ pathname: "/event/[id]", params: { id: step.event.id } });
    else if (step.place?.id?.startsWith("st-")) openOut(step.place.source_url);
    else if (step.place) router.push({ pathname: "/poi/[id]", params: placeParams(step.place) });
  };

  const steps: any[] = itin?.steps || [];
  const days = itin?.days || 1;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="shared-itinerary">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="shared-itin-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title} numberOfLines={1}>{itin?.city || "Sardegna"}</Text>
      </View>
      {loading ? (
        <ActivityIndicator style={{ marginTop: 60 }} color={BRAND_GREEN} />
      ) : !itin ? (
        <View style={styles.center}>
          <Ionicons name="map-outline" size={44} color={colors.muted} />
          <Text style={styles.summary}>Itinerario non trovato.</Text>
        </View>
      ) : (
        <ScrollView contentContainerStyle={styles.scroll}>
          <Text style={styles.kicker}>{days} {days === 1 ? "giorno" : "giorni"} · {steps.length} tappe</Text>
          {itin.summary ? <Text style={styles.summary}>{itin.summary}</Text> : null}
          {steps.map((step, i) => (
            <React.Fragment key={i}>
              {days > 1 && (i === 0 || step.day !== steps[i - 1]?.day) && (
                <View style={styles.dayHeader}>
                  <Ionicons name="calendar-outline" size={14} color={BRAND_GREEN} />
                  <Text style={styles.dayHeaderText}>{t(lang, "itin_day")} {step.day}</Text>
                </View>
              )}
              <Pressable disabled={!step.event && !step.place} onPress={() => openStep(step)} style={styles.step} testID={`shared-itin-step-${i}`}>
                <View style={styles.timeline}>
                  <View style={[styles.dot, step.place && { backgroundColor: TITLE }]}>
                    <Ionicons name={(step.place ? "compass-outline" : SLOT_ICON[step.time] || "time-outline") as any} size={14} color="#fff" />
                  </View>
                  {i < steps.length - 1 && <View style={styles.line} />}
                </View>
                <View style={styles.stepBody}>
                  <Text style={[styles.stepTime, step.place && { color: TITLE }]}>{step.time}{step.place ? ` · ${t(lang, "itin_place")}` : step.event ? ` · ${t(lang, "itin_event")}` : ""}</Text>
                  <Text style={styles.stepTitle}>{step.title}</Text>
                  {step.description ? <Text style={styles.stepDesc}>{step.description}</Text> : null}
                  {step.event?.image_url || step.place?.image_url ? (
                    <Image source={{ uri: step.event?.image_url || step.place?.image_url }} style={styles.stepImg} contentFit="cover" />
                  ) : null}
                </View>
              </Pressable>
            </React.Fragment>
          ))}
          <Pressable onPress={() => router.push("/itinerary")} style={styles.cta} testID="shared-itin-create">
            <Ionicons name="sparkles" size={16} color="#fff" />
            <Text style={styles.ctaText}>{t(lang, "ai_itinerary")}</Text>
          </Pressable>
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  center: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: 60 },
  scroll: { paddingHorizontal: spacing.lg, paddingBottom: 60 },
  kicker: { fontFamily: font(600), fontSize: 13, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.5, marginBottom: spacing.sm },
  summary: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurfaceSecondary, backgroundColor: "#E9F0E2", borderRadius: radius.md, padding: spacing.md, marginBottom: spacing.lg },
  dayHeader: { flexDirection: "row", alignItems: "center", gap: 6, marginBottom: spacing.md, marginTop: spacing.sm, backgroundColor: BRAND_GREEN + "15", alignSelf: "flex-start", paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill },
  dayHeaderText: { fontFamily: font(600), fontSize: 13, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.5 },
  step: { flexDirection: "row", gap: spacing.md },
  timeline: { alignItems: "center", width: 30 },
  dot: { width: 30, height: 30, borderRadius: 15, backgroundColor: BRAND_GREEN, alignItems: "center", justifyContent: "center" },
  line: { flex: 1, width: 2, backgroundColor: colors.border, marginVertical: 2 },
  stepBody: { flex: 1, paddingBottom: spacing.lg },
  stepTime: { fontFamily: font(600), fontSize: 12, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.5 },
  stepTitle: { fontFamily: titleFont(700), fontSize: 16, color: TITLE, marginTop: 2 },
  stepDesc: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurfaceTertiary, marginTop: 4 },
  stepImg: { width: "100%", height: 120, borderRadius: radius.md, marginTop: spacing.sm, backgroundColor: colors.surfaceTertiary },
  cta: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, borderRadius: radius.pill, paddingVertical: 14, marginTop: spacing.lg, backgroundColor: BRAND_GREEN },
  ctaText: { fontFamily: font(600), fontSize: 15, color: "#fff" },
});
