import React, { useState, useCallback } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { LinearGradient } from "expo-linear-gradient";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, INK, titleFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

export default function LeaderboardScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [rows, setRows] = useState<any[]>([]);
  const [myRank, setMyRank] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    const r = await apiFetch(`/api/leaderboard?lang=${lang}`);
    if (r.ok) { const d = await r.json(); setRows(d.leaderboard || []); setMyRank(d.my_rank); }
    setLoading(false);
  }, [apiFetch, lang]);

  useFocusEffect(useCallback(() => { setLoading(true); load(); }, [load]));

  const medal = (rank: number) => rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : `${rank}`;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="leaderboard-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="lb-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>{t(lang, "leaderboard")}</Text>
        <View style={{ width: 40 }} />
      </View>

      {loading ? (
        <View style={styles.center}><ActivityIndicator color={colors.brandPrimary} /></View>
      ) : (
        <FlatList
          data={rows}
          keyExtractor={(r) => r.user_id}
          contentContainerStyle={{ padding: spacing.lg, gap: spacing.sm, paddingBottom: 40 }}
          ItemSeparatorComponent={() => <View style={{ height: spacing.sm }} />}
          ListHeaderComponent={
            <LinearGradient colors={[colors.moodWild, "#143A68"]} style={styles.hero}>
              <Ionicons name="trophy-outline" size={28} color="#fff" />
              <Text style={styles.heroTitle}>{t(lang, "leaderboard_sub")}</Text>
              {myRank && <Text style={styles.heroRank}>{t(lang, "my_rank")}: #{myRank.rank} · {myRank.points} pt</Text>}
            </LinearGradient>
          }
          ListEmptyComponent={<View style={styles.center}><Ionicons name="leaf-outline" size={48} color={colors.muted} /><Text style={styles.empty}>—</Text></View>}
          renderItem={({ item }) => (
            <View style={[styles.row, item.is_me && styles.rowMe]} testID={`lb-row-${item.rank}`}>
              <Text style={styles.rank}>{medal(item.rank)}</Text>
              <View style={styles.avatar}><Text style={styles.avatarText}>{item.name.charAt(0).toUpperCase()}</Text></View>
              <View style={{ flex: 1 }}>
                <Text style={styles.name} numberOfLines={1}>{item.name}{item.is_me ? ` (${t(lang, "you_suffix")})` : ""}</Text>
                <Text style={styles.level}>{item.level}</Text>
              </View>
              <View style={styles.pointsPill}><Ionicons name="leaf" size={12} color={colors.moodWild} /><Text style={styles.points}>{item.points}</Text></View>
            </View>
          )}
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
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: 64 },
  empty: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary },
  hero: { borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, marginBottom: spacing.md, alignItems: "flex-start" },
  heroTitle: { fontFamily: font(500), fontSize: 16, color: "#fff" },
  heroRank: { fontFamily: font(500), fontSize: 13, color: "#fff", opacity: 0.9 },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  rowMe: { borderColor: colors.moodWild, backgroundColor: colors.moodWild + "10" },
  rank: { fontFamily: font(500), fontSize: 16, color: colors.onSurface, width: 28, textAlign: "center" },
  avatar: { width: 36, height: 36, borderRadius: 18, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  avatarText: { fontFamily: font(500), fontSize: 15, color: colors.onBrandTertiary },
  name: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  level: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 1 },
  pointsPill: { flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: colors.moodWild + "18", paddingHorizontal: spacing.md, paddingVertical: 6, borderRadius: radius.pill },
  points: { fontFamily: font(500), fontSize: 14, color: colors.moodWild },
});
