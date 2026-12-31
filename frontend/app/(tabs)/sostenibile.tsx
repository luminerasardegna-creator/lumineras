import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { openOut } from "@/src/open-out";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, titleFont, TITLE, LUCE, accentFont, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Tip = { icon: string; title: string; text: string };
type Article = { title: string; source: string; summary: string; url: string; image: string; category: string };

export default function SostenibileScreen() {
  const { lang, apiFetch, user } = useAuth();
  const router = useRouter();
  const [tips, setTips] = useState<Tip[]>([]);
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(true);
  const [badge, setBadge] = useState<any>(null);
  const [pledges, setPledges] = useState<number[]>([]);

  useEffect(() => {
    (async () => {
      const r = await apiFetch(`/api/sustainability?lang=${lang}`);
      if (r.ok) { const d = await r.json(); setTips(d.tips || []); setArticles(d.articles || []); }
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
        <View style={styles.hero}>
          <Image source={{ uri: `${process.env.EXPO_PUBLIC_BACKEND_URL}/api/copertine/sardegna_natura_2.jpg` }} style={{ position: "absolute", left: 0, right: 0, top: -90, height: 300 }} contentFit="cover" />
          <LinearGradient colors={["rgba(20,58,104,0.25)", "rgba(20,58,104,0.95)"]} style={StyleSheet.absoluteFill} />
          <View style={styles.heroContent}>
            <View style={styles.leafBadge}><Ionicons name="leaf" size={18} color="#fff" /></View>
            <Text style={styles.heroTitle}>{t(lang, "sustain_title")}</Text>
            <Text style={styles.heroSubtitle}>{t(lang, "sustain_subtitle")}</Text>
          </View>
        </View>

        {loading ? (
          <View style={styles.centerPad}><ActivityIndicator color={colors.brandPrimary} /></View>
        ) : (
          <View style={styles.body}>
            {/* Badge card */}
            {user && badge ? (
              <View style={styles.badgeCard} testID="badge-card">
                <View style={styles.badgeIcon}><Ionicons name={badge.level.icon as any} size={26} color={colors.moodWild} /></View>
                <View style={{ flex: 1 }}>
                  <Text style={styles.badgeLevel}>{levelName(badge.level)}</Text>
                  <Text style={styles.badgePoints}>{badge.points} {t(lang, "badge_points")}</Text>
                  <View style={styles.progressTrack}>
                    <View style={[styles.progressFill, { width: `${progress * 100}%` }]} />
                  </View>
                  {badge.next_level ? (
                    <Text style={styles.badgeNext}>{badge.next_level.threshold - badge.points} pt {t(lang, "badge_next")}: {levelName(badge.next_level)}</Text>
                  ) : (
                    <Text style={styles.badgeNext}>🎉 {levelName(badge.level)}</Text>
                  )}
                </View>
              </View>
            ) : (
              <Pressable onPress={() => router.push("/auth")} style={styles.badgeLogin} testID="badge-login">
                <Ionicons name="ribbon-outline" size={20} color={colors.brandPrimary} />
                <Text style={styles.badgeLoginText}>{t(lang, "badge_login")}</Text>
              </Pressable>
            )}

            <Pressable onPress={() => router.push("/classifica")} style={styles.lbBtn} testID="sostenibile-leaderboard-btn">
              <Ionicons name="trophy-outline" size={18} color={colors.moodWild} />
              <Text style={styles.lbBtnText}>{t(lang, "leaderboard")}</Text>
              <Ionicons name="chevron-forward" size={16} color={colors.muted} />
            </Pressable>

            <View style={styles.behaviorHead}>
              <Text style={styles.sectionTitle}>{t(lang, "sustain_behaviors")}</Text>
              {user && <Text style={styles.pledgeHint}>{t(lang, "badge_pledge_hint")}</Text>}
            </View>
            <View style={styles.tipsGrid}>
              {tips.map((tip, i) => {
                const pledged = pledges.includes(i);
                return (
                  <Pressable key={i} onPress={() => togglePledge(i)} style={[styles.tipCard, pledged && styles.tipCardPledged]} testID={`tip-${i}`}>
                    <View style={styles.tipHead}>
                      <View style={[styles.tipIcon, pledged && { backgroundColor: colors.moodWild }]}>
                        <Ionicons name={tip.icon as any} size={20} color={pledged ? "#fff" : colors.moodWild} />
                      </View>
                      {pledged && <Ionicons name="checkmark-circle" size={18} color={colors.moodWild} />}
                    </View>
                    <Text style={styles.tipTitle}>{tip.title}</Text>
                    <Text style={styles.tipText}>{tip.text}</Text>
                  </Pressable>
                );
              })}
            </View>

            <Text style={[styles.sectionTitle, { marginTop: spacing.xl }]}>{t(lang, "sustain_articles")}</Text>
            <View style={{ gap: spacing.md }}>
              {articles.map((a, i) => (
                <Pressable key={i} onPress={() => openOut(a.url)} style={styles.articleCard} testID={`article-${i}`}>
                  <Image source={{ uri: a.image }} style={styles.articleImg} contentFit="cover" />
                  <View style={styles.articleBody}>
                    <View style={styles.catBadge}><Text style={styles.catText}>{a.category}</Text></View>
                    <Text style={styles.articleTitle} numberOfLines={2}>{a.title}</Text>
                    <Text style={styles.articleSummary} numberOfLines={3}>{a.summary}</Text>
                    <View style={styles.articleFooter}>
                      <Text style={styles.articleSource} numberOfLines={1}>{a.source}</Text>
                      <View style={styles.readBtn}>
                        <Text style={styles.readText}>{t(lang, "read_more")}</Text>
                        <Ionicons name="open-outline" size={13} color={colors.brandPrimary} />
                      </View>
                    </View>
                  </View>
                </Pressable>
              ))}
            </View>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  hero: { height: 180, position: "relative", overflow: "hidden" },
  heroContent: { position: "absolute", left: spacing.lg, right: spacing.lg, bottom: spacing.lg, gap: spacing.sm },
  leafBadge: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.moodWild, alignItems: "center", justifyContent: "center" },
  heroTitle: { fontFamily: titleFont(700), fontSize: 30, lineHeight: 36, color: LUCE },
  heroSubtitle: { fontFamily: mottoFont(), fontSize: 16, lineHeight: 21, color: "#fff" },
  centerPad: { paddingVertical: 64, alignItems: "center" },
  body: { padding: spacing.lg },
  badgeCard: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.moodWild + "12", borderRadius: radius.lg, borderWidth: 1, borderColor: colors.moodWild + "40", padding: spacing.md, marginBottom: spacing.xl },
  badgeIcon: { width: 52, height: 52, borderRadius: 26, backgroundColor: colors.surfaceSecondary, alignItems: "center", justifyContent: "center" },
  badgeLevel: { fontFamily: titleFont(), fontSize: 17, lineHeight: 22, color: colors.onSurface },
  badgePoints: { fontFamily: font(500), fontSize: 12, color: colors.moodWild, marginTop: 1 },
  progressTrack: { height: 6, borderRadius: 3, backgroundColor: colors.surfaceTertiary, marginTop: spacing.sm, overflow: "hidden" },
  progressFill: { height: 6, borderRadius: 3, backgroundColor: colors.moodWild },
  badgeNext: { fontFamily: font(400), fontSize: 11, color: colors.onSurfaceTertiary, marginTop: 4 },
  badgeLogin: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: "#E9F0E2", borderRadius: radius.lg, padding: spacing.lg, marginBottom: spacing.xl },
  badgeLoginText: { fontFamily: font(500), fontSize: 14, color: colors.brandPrimary, flex: 1 },
  behaviorHead: { marginBottom: spacing.md },
  lbBtn: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, padding: spacing.md, marginBottom: spacing.xl },
  lbBtnText: { flex: 1, fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  pledgeHint: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  sectionTitle: { fontFamily: accentFont(), fontSize: 20, lineHeight: 24, color: TITLE, marginBottom: spacing.md },
  tipsGrid: { flexDirection: "row", flexWrap: "wrap", gap: spacing.md },
  tipCard: { width: "47%", flexGrow: 1, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.md, gap: spacing.sm },
  tipCardPledged: { borderColor: colors.moodWild, backgroundColor: colors.moodWild + "10" },
  tipHead: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  tipIcon: { width: 40, height: 40, borderRadius: radius.md, backgroundColor: colors.moodWild + "18", alignItems: "center", justifyContent: "center" },
  tipTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  tipText: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, lineHeight: 19 },
  articleCard: { flexDirection: "row", backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, overflow: "hidden" },
  articleImg: { width: 100, height: "100%", minHeight: 120, backgroundColor: colors.surfaceTertiary },
  articleBody: { flex: 1, padding: spacing.md, gap: 4 },
  catBadge: { alignSelf: "flex-start", backgroundColor: colors.moodWild + "18", paddingHorizontal: 8, paddingVertical: 2, borderRadius: radius.pill },
  catText: { fontFamily: font(500), fontSize: 12, color: colors.moodWild },
  articleTitle: { fontFamily: titleFont(), fontSize: 18, lineHeight: 22, color: colors.onSurface, marginTop: 2 },
  articleSummary: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, lineHeight: 16 },
  articleFooter: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: 4 },
  articleSource: { fontFamily: font(500), fontSize: 11, color: colors.muted, flex: 1 },
  readBtn: { flexDirection: "row", alignItems: "center", gap: 4 },
  readText: { fontFamily: font(500), fontSize: 12, color: colors.brandPrimary },
});
