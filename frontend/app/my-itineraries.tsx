import React, { useCallback, useState } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { placeParams } from "@/src/places";
import { ShareCardModal } from "@/src/components/MesaShareCard";

const API = process.env.EXPO_PUBLIC_BACKEND_URL;

const SLOT_ICON: Record<string, string> = {
  Mattina: "sunny-outline", Pomeriggio: "partly-sunny-outline", Aperitivo: "wine-outline", Sera: "moon-outline",
};

export default function MyItinerariesScreen() {
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [shareItin, setShareItin] = useState<any | null>(null);

  const load = useCallback(async () => {
    const r = await apiFetch("/api/itineraries/my");
    if (r.ok) setItems(await r.json());
    setLoading(false);
    setRefreshing(false);
  }, [apiFetch]);

  useFocusEffect(useCallback(() => { if (user) load(); else setLoading(false); }, [user, load]));

  const remove = async (id: string) => {
    const r = await apiFetch(`/api/itineraries/${id}`, { method: "DELETE" });
    if (r.ok) setItems((prev) => prev.filter((x) => x.id !== id));
  };

  const dateStr = (iso: string) =>
    new Date(iso).toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "it-IT", { day: "2-digit", month: "short", year: "numeric" });

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="my-itineraries-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="myitin-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title}>{t(lang, "my_itineraries")}</Text>
        <Pressable onPress={() => router.push("/itinerary")} style={styles.iconBtn} testID="myitin-new">
          <Ionicons name="add" size={22} color={BRAND_GREEN} />
        </Pressable>
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <FlatList
          data={items}
          keyExtractor={(x) => x.id}
          contentContainerStyle={{ padding: spacing.lg, paddingBottom: 60, gap: spacing.md }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          ListEmptyComponent={
            <View style={styles.center}>
              <Ionicons name="trail-sign-outline" size={56} color={colors.muted} />
              <Text style={styles.emptyText}>{t(lang, "itin_none")}</Text>
            </View>
          }
          renderItem={({ item }) => {
            const open = expanded === item.id;
            return (
              <View style={styles.card} testID={`saved-itin-${item.id}`}>
                <Pressable onPress={() => setExpanded(open ? null : item.id)} style={styles.cardHead} testID={`saved-itin-head-${item.id}`}>
                  <View style={styles.daysBadge}>
                    <Text style={styles.daysBadgeText}>{item.days}{item.days > 1 ? "g" : "g"}</Text>
                  </View>
                  <View style={{ flex: 1 }}>
                    <Text style={styles.cardTitle} numberOfLines={1}>{item.city || "Sardegna"} · {t(lang, `itin_days_${item.days}`)}</Text>
                    <Text style={styles.cardMeta}>{item.start_date ? `${t(lang, "itin_from")} ${dateStr(`${item.start_date}T12:00:00`)}` : dateStr(item.created_at)} · {item.steps?.length || 0} {lang === "it" ? "tappe" : "stops"}</Text>
                  </View>
                  <Pressable onPress={() => setShareItin(item)} hitSlop={8} testID={`saved-itin-share-${item.id}`}>
                    <Ionicons name="share-social-outline" size={18} color={BRAND_GREEN} />
                  </Pressable>
                  <Pressable onPress={() => remove(item.id)} hitSlop={8} testID={`saved-itin-delete-${item.id}`}>
                    <Ionicons name="trash-outline" size={18} color={colors.error} />
                  </Pressable>
                  <Ionicons name={open ? "chevron-up" : "chevron-down"} size={18} color={colors.muted} />
                </Pressable>

                {open && (
                  <View style={styles.body}>
                    {item.summary ? <Text style={styles.summary}>{item.summary}</Text> : null}
                    {(item.steps || []).map((step: any, i: number) => (
                      <React.Fragment key={i}>
                        {item.days > 1 && (i === 0 || step.day !== item.steps[i - 1]?.day) && (
                          <View style={styles.dayHeader}>
                            <Ionicons name="calendar-outline" size={13} color={BRAND_GREEN} />
                            <Text style={styles.dayHeaderText}>{t(lang, "itin_day")} {step.day}</Text>
                          </View>
                        )}
                        <Pressable
                          disabled={!step.event && !step.place}
                          onPress={() => {
                            if (step.event) router.push({ pathname: "/event/[id]", params: { id: step.event.id } });
                            else if (step.place?.id?.startsWith("st-")) openOut(step.place.source_url);
                            else if (step.place) router.push({ pathname: "/poi/[id]", params: placeParams(step.place) });
                          }}
                          style={styles.step}
                        >
                          <View style={[styles.dot, step.place && { backgroundColor: TITLE }]}><Ionicons name={(step.place ? "compass-outline" : SLOT_ICON[step.time] || "time-outline") as any} size={12} color="#fff" /></View>
                          <View style={{ flex: 1 }}>
                            <Text style={[styles.stepTime, step.place && { color: TITLE }]}>{step.time}{step.place ? ` · ${t(lang, "itin_place")}` : ""}</Text>
                            <Text style={styles.stepTitle}>{step.title}</Text>
                            {step.description ? <Text style={styles.stepDesc}>{step.description}</Text> : null}
                          </View>
                        </Pressable>
                      </React.Fragment>
                    ))}
                    {(item.st_itineraries || []).length > 0 && (
                      <View style={{ gap: spacing.sm, marginTop: spacing.sm }} testID={`saved-itin-st-${item.id}`}>
                        <Text style={styles.stTitle}>{t(lang, "itin_st_near")}</Text>
                        {item.st_itineraries.map((it: any) => (
                          <Pressable key={it.url} onPress={() => openOut(it.url)} style={styles.stRow}>
                            <Ionicons name="open-outline" size={14} color={TITLE} />
                            <Text style={[styles.stepTitle, { flex: 1 }]}>{it.title}</Text>
                          </Pressable>
                        ))}
                      </View>
                    )}
                  </View>
                )}
              </View>
            );
          }}
        />
      )}

      {shareItin && (
        <ShareCardModal
          visible={!!shareItin}
          onClose={() => setShareItin(null)}
          lang={lang}
          cardUrl={`${API}/api/share/itinerary/${shareItin.id}/card.png`}
          link={`${API}/api/share/itinerary/${shareItin.id}`}
          message={`🗺️ ${t(lang, "my_itineraries")} · ${shareItin.city || "Sardegna"} (${shareItin.days}g) · LUMI\n${API}/api/share/itinerary/${shareItin.id}`}
          title="Itinerario · LUMI"
          testPrefix="itin-sharecard"
          storyUrl={`${API}/api/share/itinerary/${shareItin.id}/story.jpg`}
          storyLink={typeof window !== "undefined" && window.location ? `${window.location.origin}/itinerario/${shareItin.id}` : undefined}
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
  center: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: spacing.xxxl },
  emptyText: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
  card: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, overflow: "hidden" },
  cardHead: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.md },
  daysBadge: { width: 40, height: 40, borderRadius: 20, backgroundColor: BRAND_GREEN, alignItems: "center", justifyContent: "center" },
  daysBadgeText: { fontFamily: font(600), fontSize: 14, color: "#fff" },
  cardTitle: { fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  cardMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  body: { paddingHorizontal: spacing.md, paddingBottom: spacing.md, gap: spacing.sm },
  summary: { fontFamily: font(400), fontSize: 13, lineHeight: 19, color: colors.onSurfaceSecondary, backgroundColor: "#E9F0E2", borderRadius: radius.md, padding: spacing.sm },
  dayHeader: { flexDirection: "row", alignItems: "center", gap: 5, marginTop: 4, backgroundColor: BRAND_GREEN + "15", alignSelf: "flex-start", paddingHorizontal: spacing.sm, paddingVertical: 4, borderRadius: radius.pill },
  dayHeaderText: { fontFamily: font(600), fontSize: 11, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.5 },
  step: { flexDirection: "row", gap: spacing.sm, alignItems: "flex-start" },
  dot: { width: 24, height: 24, borderRadius: 12, backgroundColor: BRAND_GREEN, alignItems: "center", justifyContent: "center", marginTop: 2 },
  stTitle: { fontFamily: font(600), fontSize: 12, color: colors.onSurfaceTertiary },
  stRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingVertical: 4 },
  stepTime: { fontFamily: font(600), fontSize: 10, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.5 },
  stepTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  stepDesc: { fontFamily: font(400), fontSize: 12, lineHeight: 17, color: colors.onSurfaceTertiary, marginTop: 2 },
});
