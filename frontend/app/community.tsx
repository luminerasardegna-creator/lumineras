import React, { useCallback, useState } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useFocusEffect, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, INK, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { Avatar, INTERESTS, interestLabel } from "@/src/avatars";

type Person = { id: string; name: string; avatar?: string | null; bio: string; interests: string[] };
type Data = { count: number; min: number; me_visible: boolean; people: Person[] };

/** People who chose to be seen. Registered users only; the list opens once enough people joined. */
export default function CommunityScreen() {
  const router = useRouter();
  const { lang, apiFetch, user, loading: authLoading } = useAuth();
  const [data, setData] = useState<Data | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(false);
  const [interest, setInterest] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!user) { setLoading(false); return; }
    let ok = false;
    try {
      const r = await apiFetch("/api/community");
      if (r.ok) { setData(await r.json()); ok = true; }
    } catch { /* shown below */ }
    setError(!ok); setLoading(false); setRefreshing(false);
  }, [apiFetch, user]);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  const setVisible = async (on: boolean) => {
    setSaving(true);
    let ok = false;
    try { ok = (await apiFetch("/api/auth/me/profile", { method: "PATCH", body: JSON.stringify({ show_in_community: on }) })).ok; } catch { /* shown below */ }
    if (ok) await load(); else setError(true);
    setSaving(false);
  };

  const all = data?.people || [];
  const used = INTERESTS.filter((i) => all.some((p) => p.interests.includes(i.key)));
  const active = used.some((i) => i.key === interest) ? interest : null;
  const people = active ? all.filter((p) => p.interests.includes(active)) : all;
  const closed = !!data && data.count < data.min;

  const chip = (key: string | null, label: string) => (
    <Pressable key={key || "all"} onPress={() => setInterest(key)} style={[styles.chip, active === key && styles.chipOn]} testID={`community-filter-${key || "all"}`}>
      <Text style={[styles.chipText, active === key && { color: "#fff" }]}>{label}</Text>
    </Pressable>
  );

  const header = (
    <View style={{ gap: spacing.md, marginBottom: spacing.md }}>
      <Text style={styles.text}>{t(lang, "com_intro")}</Text>
      {error && <Text style={[styles.text, { color: colors.error }]}>{t(lang, "com_fail")}</Text>}
      {data && (
        <View style={styles.box}>
          {closed && <Text style={styles.text} testID="community-soon">{t(lang, "com_soon").replace("{n}", String(data.min))}</Text>}
          <Text style={styles.count}>{t(lang, "com_count")}: {data.count}</Text>
          {data.me_visible && <Text style={styles.text}>{t(lang, "com_joined")}</Text>}
          {!data.me_visible && <Text style={styles.hint}>{t(lang, "com_switch_hint")}</Text>}
          <Pressable onPress={() => setVisible(!data.me_visible)} disabled={saving} style={[styles.btn, data.me_visible && styles.btnOff, saving && { opacity: 0.6 }]} testID="community-toggle">
            <Text style={[styles.btnText, data.me_visible && { color: BRAND_GREEN }]}>{t(lang, data.me_visible ? "com_leave" : "com_join")}</Text>
          </Pressable>
          <Pressable onPress={() => router.push("/profilo-modifica")} style={styles.link} testID="community-edit"><Text style={styles.linkText}>{t(lang, "prof_edit")}</Text></Pressable>
        </View>
      )}
      {used.length > 0 && <View style={styles.chips}>{chip(null, t(lang, "com_all"))}{used.map((i) => chip(i.key, interestLabel(i.key, lang)))}</View>}
    </View>
  );

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="community-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="community-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title}>{t(lang, "com_title")}</Text>
      </View>
      {authLoading || (user && loading) ? <ActivityIndicator style={{ marginTop: 60 }} color={BRAND_GREEN} /> : !user ? (
        <View style={styles.guest}>
          <Ionicons name="people-outline" size={52} color={BRAND_GREEN} />
          <Text style={[styles.text, { textAlign: "center" }]}>{t(lang, "com_intro")}</Text>
          <Pressable onPress={() => router.push("/auth")} style={styles.btn} testID="community-login"><Text style={styles.btnText}>{t(lang, "com_login")}</Text></Pressable>
        </View>
      ) : (
        <FlatList
          data={people}
          keyExtractor={(p) => p.id}
          contentContainerStyle={styles.list}
          ListHeaderComponent={header}
          ItemSeparatorComponent={() => <View style={{ height: spacing.sm }} />}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          renderItem={({ item }) => (
            <Pressable onPress={() => router.push({ pathname: "/utente/[id]", params: { id: item.id } })} style={styles.card} testID={`person-${item.id}`}>
              <Avatar avatar={item.avatar} name={item.name} size={56} />
              <View style={{ flex: 1 }}>
                <Text style={styles.name} numberOfLines={1}>{item.name}</Text>
                {!!item.bio && <Text style={styles.hint} numberOfLines={2}>{item.bio}</Text>}
                {item.interests.length > 0 && <Text style={styles.interests} numberOfLines={1}>{item.interests.map((k) => interestLabel(k, lang)).join(" · ")}</Text>}
              </View>
              <Ionicons name="chevron-forward" size={18} color={colors.muted} />
            </Pressable>
          )}
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  list: { padding: spacing.lg, paddingBottom: 60, width: "100%", maxWidth: 760, alignSelf: "center" },
  guest: { alignItems: "center", gap: spacing.lg, padding: spacing.xl, marginTop: 40 },
  text: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurface },
  hint: { fontFamily: font(400), fontSize: 13, lineHeight: 18, color: colors.onSurfaceTertiary },
  box: { gap: spacing.sm, padding: spacing.lg, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  count: { fontFamily: font(600), fontSize: 14, color: BRAND_GREEN },
  btn: { alignItems: "center", paddingVertical: 12, paddingHorizontal: spacing.lg, borderRadius: radius.pill, borderWidth: 1, borderColor: BRAND_GREEN, backgroundColor: BRAND_GREEN },
  btnOff: { backgroundColor: "transparent" },
  btnText: { fontFamily: font(600), fontSize: 14, color: "#fff" },
  link: { alignItems: "center", paddingVertical: 8 },
  linkText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary, textDecorationLine: "underline" },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: radius.pill, borderWidth: 1, borderColor: BRAND_GREEN },
  chipOn: { backgroundColor: BRAND_GREEN },
  chipText: { fontFamily: font(500), fontSize: 13, color: BRAND_GREEN },
  card: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.md, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  name: { fontFamily: titleFont(700), fontSize: 16, color: TITLE },
  interests: { fontFamily: font(500), fontSize: 12, color: BRAND_GREEN, marginTop: 3 },
});
