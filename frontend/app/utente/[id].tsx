import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { Avatar, interestLabel } from "@/src/avatars";

/** Community card of a person (from Sa Mesa): avatar, shown name, a few words, interests. */
export default function UserCard() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch, user } = useAuth();
  const [p, setP] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) { router.replace("/auth"); return; }
    (async () => {
      try {
        const r = await apiFetch(`/api/users/${id}/public`);
        if (r.ok) setP(await r.json());
      } catch { /* not found */ }
      setLoading(false);
    })();
  }, [id, user, apiFetch, router]);

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="user-card">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn}>
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
      </View>
      {loading ? <ActivityIndicator style={{ marginTop: 60 }} color={BRAND_GREEN} /> : !p ? (
        <Text style={styles.bio}>—</Text>
      ) : (
        <ScrollView contentContainerStyle={styles.scroll}>
          <View style={styles.card}>
            <Avatar avatar={p.avatar} name={p.name} size={96} />
            <Text style={styles.name}>{p.name}</Text>
            {p.tables > 0 && <Text style={styles.meta}>{t(lang, "prof_tables")}: {p.tables}</Text>}
            {p.bio ? <Text style={styles.bio}>{p.bio}</Text> : null}
            {p.interests?.length > 0 && (
              <View style={styles.chips}>
                {p.interests.map((k: string) => (
                  <View key={k} style={styles.chip}><Text style={styles.chipText}>{interestLabel(k, lang)}</Text></View>
                ))}
              </View>
            )}
          </View>
          {user?.id === id && (
            <Pressable onPress={() => router.push("/profilo-modifica")} style={styles.editBtn}>
              <Text style={styles.editText}>{t(lang, "prof_edit")}</Text>
            </Pressable>
          )}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", paddingHorizontal: spacing.lg, paddingTop: spacing.sm },
  iconBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  scroll: { padding: spacing.lg },
  card: { alignItems: "center", gap: spacing.sm, borderWidth: 1, borderColor: "#7A2812", borderRadius: radius.lg, padding: spacing.xl },
  name: { fontFamily: titleFont(700), fontSize: 22, color: TITLE, marginTop: spacing.sm },
  meta: { fontFamily: font(500), fontSize: 13, color: BRAND_GREEN },
  bio: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: spacing.sm },
  chips: { flexDirection: "row", flexWrap: "wrap", justifyContent: "center", gap: 8, marginTop: spacing.md },
  chip: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: radius.pill, backgroundColor: BRAND_GREEN + "22" },
  chipText: { fontFamily: font(500), fontSize: 13, color: BRAND_GREEN },
  editBtn: { marginTop: spacing.lg, alignItems: "center", paddingVertical: 12, borderRadius: radius.pill, borderWidth: 1, borderColor: BRAND_GREEN },
  editText: { fontFamily: font(600), fontSize: 14, color: BRAND_GREEN },
});
