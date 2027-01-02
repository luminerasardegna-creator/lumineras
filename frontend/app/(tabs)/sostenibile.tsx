import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, titleFont, TITLE, LUCE, LIME, WINE, HEAD_SOFT, accentFont, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Tip = { icon: string; title: string; text: string };
type Story = { title: string; summary: string; minutes: number; url: string };
type Article = { title: string; source: string; summary: string; url: string; category: string };

export default function SostenibileScreen() {
  const { lang, apiFetch, user } = useAuth();
  const router = useRouter();
  const [tips, setTips] = useState<Tip[]>([]);
  const [articles, setArticles] = useState<Article[]>([]);
  const [stories, setStories] = useState<Story[]>([]);
  const [loading, setLoading] = useState(true);
  const [badge, setBadge] = useState<any>(null);
  const [pledges, setPledges] = useState<number[]>([]);

  useEffect(() => {
    (async () => {
      try {
        const r = await apiFetch(`/api/sustainability?lang=${lang}`);
        if (r.ok) { const d = await r.json(); setTips(d.tips || []); setArticles(d.articles || []); setStories(d.stories || []); }
      } catch { /* no network: the page stays, without lists */ }
      setLoading(false);
    })();
  }, [apiFetch, lang]);

  const loadBadge = useCallback(async () => {
    if (!user) { setBadge(null); return; }
    const r = await apiFetch("/api/me/sustainability");
    if (r.ok) { const d = await r.json(); setBadge(d); setPledges(d.pledges || []); }
  }, [apiFetch, user]);

  useFocusEffect(useCallback(() => { loadBadge(); }, [loadBadge]));

  const togglePledge = async (index: number) => {
    if (!user) { router.push("/auth"); return; }
    const r = await apiFetch("/api/me/sustainability/pledge", { method: "POST", body: JSON.stringify({ tip_index: index }) });
    if (r.ok) { const d = await r.json(); setBadge(d); setPledges(d.pledges || []); }
  };

  const levelName = (lv: any) => lv ? (lv[`name_${lang}`] || lv.name_it) : "";
  const progress = badge && badge.next_level
    ? Math.min(1, (badge.points - badge.level.threshold) / (badge.next_level.threshold - badge.level.threshold))
    : 1;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="sostenibile-screen">
      <ScrollView contentContainerStyle={{ paddingBottom: 120 }} showsVerticalScrollIndicator={false}>
        <View style={styles.header}>
          <Text style={styles.title}>{t(lang, "sustain_title")}</Text>
          <Text style={styles.subtitle}>{t(lang, "sustain_subtitle")}</Text>
        </View>

        {loading ? (
          <View style={styles.centerPad}><ActivityIndicator color={colors.brandPrimary} /></View>
        ) : (
          <>
            {/* The stories open on the site; here only title and summary. Italian only for now: the server sends none in the other languages. */}
            {stories.length > 0 && (
              <View style={styles.night} testID="stories">
                <Text style={styles.nightIntro}>{t(lang, "sustain_intro")}</Text>
                {stories.map((s, i) => (
                  <Pressable key={s.url} onPress={() => openOut(s.url)} accessibilityRole="link" style={styles.story} testID={`story-${i}`}>
                    <View style={styles.lamp} />
                    <View style={styles.storyBody}>
                      <Text style={styles.storyTitle}>{s.title}</Text>
                      <Text style={styles.storyText}>{s.summary}</Text>
                      <View style={styles.storyFoot}>
                        <Text style={styles.storyRead}>{t(lang, "sustain_read")}</Text>
                        <Ionicons name="arrow-forward" size={16} color={colors.brandPrimary} />
                        <Text style={styles.storyTime}>{s.minutes} min</Text>
                      </View>
                    </View>
                  </Pressable>
                ))}
                <Pressable onPress={() => openOut("https://luminerasardegna.it/luoghi-accesi")} accessibilityRole="link" style={styles.allBtn} testID="stories-all">
                  <Text style={styles.allText}>{t(lang, "sustain_all")}</Text>
                  <Ionicons name="open-outline" size={16} color={LUCE} />
                </Pressable>
              </View>
            )}

            <View style={styles.section}>
              <Text style={styles.sectionTitle}>{t(lang, "sustain_behaviors")}</Text>
              <Text style={styles.sectionSub}>{t(lang, "sustain_care")}{user ? ` ${t(lang, "badge_pledge_hint")}.` : ""}</Text>
              <View style={styles.list}>
                {tips.map((tip, i) => {
                  const pledged = pledges.includes(i);
                  return (
                    <Pressable key={i} onPress={() => togglePledge(i)} style={[styles.row, i > 0 && styles.rowLine]} testID={`tip-${i}`}>
                      <Ionicons name={tip.icon as any} size={22} color={colors.moodWild} style={styles.rowIcon} />
                      <View style={{ flex: 1 }}>
                        <Text style={styles.rowTitle}>{tip.title}</Text>
                        <Text style={styles.rowText}>{tip.text}</Text>
                      </View>
                      {user && <Ionicons name={pledged ? "checkmark-circle" : "ellipse-outline"} size={24} color={pledged ? colors.moodWild : colors.borderStrong} />}
                    </Pressable>
                  );
                })}
              </View>
            </View>

            <View style={styles.section}>
              <Text style={styles.sectionTitle}>{t(lang, "sustain_points")}</Text>
              <View style={[styles.list, { marginTop: spacing.md }]}>
                {user && badge ? (
                  <View style={styles.row} testID="badge-card">
                    <Ionicons name={badge.level.icon as any} size={22} color={colors.moodWild} style={styles.rowIcon} />
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle}>{levelName(badge.level)}, {badge.points} {t(lang, "badge_points")}</Text>
                      <View style={styles.progressTrack}>
                        <View style={[styles.progressFill, { width: `${progress * 100}%` }]} />
                      </View>
                      {badge.next_level && (
                        <Text style={styles.rowText}>{badge.next_level.threshold - badge.points} pt {t(lang, "badge_next")}: {levelName(badge.next_level)}</Text>
                      )}
                    </View>
                  </View>
                ) : (
                  <Pressable onPress={() => router.push("/auth")} style={styles.row} testID="badge-login">
                    <Ionicons name="ribbon-outline" size={22} color={colors.moodWild} style={styles.rowIcon} />
                    <Text style={[styles.rowTitle, { flex: 1 }]}>{t(lang, "badge_login")}</Text>
                    <Ionicons name="chevron-forward" size={18} color={colors.muted} />
                  </Pressable>
                )}
                <Pressable onPress={() => router.push("/classifica")} style={[styles.row, styles.rowLine]} testID="sostenibile-leaderboard-btn">
                  <Ionicons name="trophy-outline" size={22} color={colors.moodWild} style={styles.rowIcon} />
                  <Text style={[styles.rowTitle, { flex: 1 }]}>{t(lang, "leaderboard")}</Text>
                  <Ionicons name="chevron-forward" size={18} color={colors.muted} />
                </Pressable>
              </View>
            </View>

            <View style={styles.section}>
              <Text style={styles.sectionTitle}>{t(lang, "sustain_articles")}</Text>
              <View style={[styles.list, { marginTop: spacing.md }]}>
                {articles.map((a, i) => (
                  <Pressable key={a.url} onPress={() => openOut(a.url)} accessibilityRole="link" style={[styles.row, i > 0 && styles.rowLine]} testID={`article-${i}`}>
                    <View style={{ flex: 1 }}>
                      <Text style={styles.rowTitle}>{a.title}</Text>
                      <Text style={styles.rowText}>{a.source}</Text>
                    </View>
                    <Ionicons name="open-outline" size={18} color={colors.muted} />
                  </Pressable>
                ))}
              </View>
            </View>
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { paddingHorizontal: spacing.lg, paddingTop: spacing.lg, paddingBottom: spacing.lg, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  title: { width: "100%", maxWidth: 760, alignSelf: "center", fontFamily: titleFont(700), fontSize: 30, lineHeight: 36, color: TITLE },
  subtitle: { width: "100%", maxWidth: 760, alignSelf: "center", fontFamily: mottoFont(), fontSize: 16, lineHeight: 22, color: HEAD_SOFT, marginTop: 2 },
  centerPad: { paddingVertical: 64, alignItems: "center" },
  night: { backgroundColor: WINE, paddingHorizontal: spacing.lg, paddingTop: spacing.xl, paddingBottom: spacing.lg, gap: spacing.md },
  nightIntro: { width: "100%", maxWidth: 760, alignSelf: "center", fontFamily: font(400), fontSize: 16, lineHeight: 23, color: "#fff", marginBottom: spacing.xs },
  story: { width: "100%", maxWidth: 760, alignSelf: "center", flexDirection: "row", gap: spacing.lg, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, paddingVertical: spacing.lg, paddingHorizontal: spacing.lg },
  lamp: { width: 14, height: 14, borderRadius: 7, marginTop: 7, marginLeft: 4, backgroundColor: "#FFD84D", boxShadow: "0px 0px 0px 6px rgba(255,216,77,0.30), 0px 0px 18px 8px rgba(255,216,77,0.35)" },
  storyBody: { flex: 1, gap: 6 },
  storyTitle: { fontFamily: titleFont(), fontSize: 21, lineHeight: 26, color: TITLE },
  storyText: { fontFamily: font(400), fontSize: 15, lineHeight: 21, color: colors.onSurfaceTertiary },
  storyFoot: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: 6 },
  storyRead: { fontFamily: font(600), fontSize: 15, color: colors.brandPrimary },
  storyTime: { fontFamily: font(400), fontSize: 13, color: colors.muted, marginLeft: "auto" },
  allBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, minHeight: 48 },
  allText: { fontFamily: font(600), fontSize: 15, color: LUCE },
  section: { width: "100%", maxWidth: 792, alignSelf: "center", paddingHorizontal: spacing.lg, paddingTop: spacing.xxl },
  sectionTitle: { fontFamily: accentFont(), fontSize: 23, lineHeight: 28, color: TITLE },
  sectionSub: { fontFamily: font(400), fontSize: 15, lineHeight: 21, color: colors.onSurfaceTertiary, marginTop: 4, marginBottom: spacing.md },
  list: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, paddingHorizontal: spacing.lg },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingVertical: 14, minHeight: 52 },
  rowLine: { borderTopWidth: 1, borderTopColor: colors.border },
  rowIcon: { width: 26, textAlign: "center" },
  rowTitle: { fontFamily: font(600), fontSize: 15, lineHeight: 20, color: colors.onSurface },
  rowText: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurfaceTertiary, marginTop: 2 },
  progressTrack: { height: 6, borderRadius: 3, backgroundColor: colors.surfaceTertiary, marginVertical: 6, overflow: "hidden" },
  progressFill: { height: 6, borderRadius: 3, backgroundColor: colors.moodWild },
});
