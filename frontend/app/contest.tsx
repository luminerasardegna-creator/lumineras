import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, Linking, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Contest = {
  instagram_handle: string; prize: string; active: boolean;
  winner_name: string; winner_photo: string; winner_week: string;
};

export default function ContestScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [contest, setContest] = useState<Contest | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      const r = await apiFetch("/api/contest");
      if (r.ok) setContest(await r.json());
      setLoading(false);
    })();
  }, [apiFetch]);

  const handle = (contest?.instagram_handle || "@lumi").replace(/^@/, "");
  const openInstagram = () => Linking.openURL(`https://instagram.com/${handle}`);

  const steps = [
    t(lang, "contest_step1"),
    `${t(lang, "contest_step2")} @${handle}`,
    t(lang, "contest_step3"),
  ];

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="contest-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.backBtn} testID="contest-back">
          <Ionicons name="chevron-back" size={24} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.headerTitle}>{t(lang, "contest_title")}</Text>
        <View style={{ width: 40 }} />
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
          <View style={styles.hero}>
            <LinearGradient colors={["#F58529", "#DD2A7B", "#8134AF"]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.heroIcon}>
              <Ionicons name="camera" size={34} color="#fff" />
            </LinearGradient>
            <Text style={styles.tagline}>{t(lang, "contest_tagline")}</Text>
          </View>

          <View style={styles.steps}>
            {steps.map((s, i) => (
              <View key={i} style={styles.stepRow}>
                <View style={styles.stepNum}><Text style={styles.stepNumText}>{i + 1}</Text></View>
                <Text style={styles.stepText}>{s}</Text>
              </View>
            ))}
          </View>

          {!!contest?.prize && (
            <View style={styles.prizeCard} testID="contest-prize">
              <Ionicons name="gift" size={20} color={colors.brandPrimary} />
              <View style={{ flex: 1 }}>
                <Text style={styles.prizeLabel}>{t(lang, "contest_prize_label")}</Text>
                <Text style={styles.prizeText}>{contest.prize}</Text>
              </View>
            </View>
          )}

          <Pressable onPress={openInstagram} style={styles.igBtn} testID="contest-instagram-btn">
            <Ionicons name="logo-instagram" size={20} color="#fff" />
            <Text style={styles.igBtnText}>{t(lang, "contest_cta")}</Text>
          </Pressable>
          <Text style={styles.handleText}>@{handle}</Text>

          <View style={styles.winnerSection}>
            <Text style={styles.winnerLabel}>{t(lang, "contest_winner_label")}</Text>
            {contest?.winner_name ? (
              <View style={styles.winnerCard} testID="contest-winner">
                {!!contest.winner_photo && (
                  <Image source={{ uri: contest.winner_photo }} style={styles.winnerPhoto} contentFit="cover" />
                )}
                <View style={styles.winnerBody}>
                  <Ionicons name="trophy" size={20} color="#C9A227" />
                  <Text style={styles.winnerName}>{contest.winner_name}</Text>
                  {!!contest.winner_week && <Text style={styles.winnerWeek}>{contest.winner_week}</Text>}
                </View>
              </View>
            ) : (
              <View style={styles.noWinner}>
                <Ionicons name="sparkles-outline" size={18} color={colors.onSurfaceTertiary} />
                <Text style={styles.noWinnerText}>{t(lang, "contest_no_winner")}</Text>
              </View>
            )}
          </View>
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.md, paddingVertical: spacing.sm },
  backBtn: { width: 40, height: 40, alignItems: "center", justifyContent: "center", borderRadius: 20 },
  headerTitle: { fontFamily: font(600), fontSize: 18, color: colors.onSurface },
  content: { padding: spacing.lg, paddingBottom: spacing.xxxl, gap: spacing.lg },
  hero: { alignItems: "center", gap: spacing.md },
  heroIcon: { width: 72, height: 72, borderRadius: 24, alignItems: "center", justifyContent: "center" },
  tagline: { fontFamily: font(500), fontSize: 15, lineHeight: 22, color: colors.onSurface, textAlign: "center" },
  steps: { gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.lg },
  stepRow: { flexDirection: "row", alignItems: "center", gap: spacing.md },
  stepNum: { width: 28, height: 28, borderRadius: 14, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center" },
  stepNumText: { fontFamily: font(600), fontSize: 14, color: "#fff" },
  stepText: { flex: 1, fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurface },
  prizeCard: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.brandTertiary + "20", borderWidth: 1, borderColor: colors.brandTertiary + "55", borderRadius: radius.lg, padding: spacing.md },
  prizeLabel: { fontFamily: font(500), fontSize: 11, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 0.5 },
  prizeText: { fontFamily: font(600), fontSize: 16, color: colors.onSurface },
  igBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, backgroundColor: "#DD2A7B", borderRadius: radius.pill, paddingVertical: 15 },
  igBtnText: { fontFamily: font(600), fontSize: 15, color: "#fff" },
  handleText: { fontFamily: font(500), fontSize: 14, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: -spacing.sm },
  winnerSection: { gap: spacing.sm },
  winnerLabel: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1 },
  winnerCard: { borderRadius: radius.lg, overflow: "hidden", borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  winnerPhoto: { width: "100%", height: 200, backgroundColor: colors.surfaceTertiary },
  winnerBody: { flexDirection: "row", alignItems: "center", gap: spacing.sm, padding: spacing.md },
  winnerName: { fontFamily: font(600), fontSize: 16, color: colors.onSurface, flex: 1 },
  winnerWeek: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  noWinner: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.lg },
  noWinnerText: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, flex: 1 },
});
