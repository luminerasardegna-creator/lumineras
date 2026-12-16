import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, TextInput, ActivityIndicator, Switch } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { AVATARS, INTERESTS, Avatar } from "@/src/avatars";

/** Edit the community profile: avatar, shown name (Lumi nickname or real name), a few words, interests. */
export default function EditProfile() {
  const router = useRouter();
  const { first } = useLocalSearchParams<{ first?: string }>();
  const { lang, apiFetch, user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [avatar, setAvatar] = useState<string | null>(null);
  const [nickname, setNickname] = useState("");
  const [realName, setRealName] = useState("");
  const [showReal, setShowReal] = useState(false);
  const [bio, setBio] = useState("");
  const [interests, setInterests] = useState<string[]>([]);

  useEffect(() => {
    if (!user) { router.replace("/auth"); return; }
    (async () => {
      try {
        const r = await apiFetch("/api/auth/me");
        if (r.ok) {
          const d = await r.json();
          setAvatar(d.avatar || null); setNickname(d.nickname || ""); setRealName(d.name || "");
          setShowReal(!!d.show_real_name); setBio(d.bio || ""); setInterests(d.interests || []);
        }
      } catch { /* empty form */ }
      setLoading(false);
    })();
  }, [user, apiFetch, router]);

  const close = () => (router.canGoBack() ? router.back() : router.replace("/discover"));

  const toggleInterest = (k: string) =>
    setInterests((prev) => (prev.includes(k) ? prev.filter((x) => x !== k) : prev.length >= 8 ? prev : [...prev, k]));

  const save = async () => {
    setSaving(true); setMsg(null);
    try {
      const r = await apiFetch("/api/auth/me/profile", {
        method: "PATCH",
        body: JSON.stringify({ avatar: avatar || undefined, nickname: nickname.trim() || undefined, bio, interests, show_real_name: showReal }),
      });
      if (r.ok) close();
      else { const d = await r.json().catch(() => ({})); setMsg(typeof d.detail === "string" ? d.detail : "Errore, riprova"); }
    } catch { setMsg("Errore di rete, riprova"); }
    setSaving(false);
  };

  const skip = async () => {
    try { await apiFetch("/api/auth/me/profile", { method: "PATCH", body: JSON.stringify({}) }); } catch { /* ignore */ }
    close();
  };

  const shown = showReal ? realName : nickname;

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="edit-profile">
      <View style={styles.header}>
        <Pressable onPress={close} style={styles.iconBtn} testID="edit-profile-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <Text style={styles.title}>{t(lang, first ? "prof_welcome" : "prof_title")}</Text>
      </View>
      {loading ? <ActivityIndicator style={{ marginTop: 60 }} color={BRAND_GREEN} /> : (
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          {!!first && <Text style={styles.intro}>{t(lang, "prof_intro")}</Text>}

          <View style={styles.preview}>
            <Avatar avatar={avatar} name={shown} size={84} />
            <Text style={styles.previewName}>{shown || "—"}</Text>
          </View>

          <Text style={styles.label}>{t(lang, "prof_avatar")}</Text>
          <View style={styles.avatarGrid}>
            {AVATARS.map((a) => (
              <Pressable key={a.key} onPress={() => setAvatar(a.key)} style={[styles.avatarCell, avatar === a.key && styles.avatarCellOn]} testID={`avatar-${a.key}`}>
                <Avatar avatar={a.key} size={52} />
              </Pressable>
            ))}
          </View>

          <Text style={styles.label}>{t(lang, "prof_nickname")}</Text>
          <TextInput value={nickname} onChangeText={setNickname} maxLength={24} autoCorrect={false} style={styles.input} testID="prof-nickname" />
          <View style={styles.switchRow}>
            <Text style={styles.switchText}>{t(lang, "prof_show_real")}{realName ? ` (${realName})` : ""}</Text>
            <Switch value={showReal} onValueChange={setShowReal} trackColor={{ true: BRAND_GREEN, false: colors.border }} testID="prof-show-real" />
          </View>

          <Text style={styles.label}>{t(lang, "prof_bio")}</Text>
          <TextInput
            value={bio} onChangeText={setBio} maxLength={160} multiline
            placeholder={t(lang, "prof_bio_ph")} placeholderTextColor={colors.muted}
            style={[styles.input, { minHeight: 80, textAlignVertical: "top" }]} testID="prof-bio"
          />
          <Text style={styles.counter}>{bio.length}/160</Text>

          <Text style={styles.label}>{t(lang, "prof_interests")}</Text>
          <View style={styles.chips}>
            {INTERESTS.map((it) => {
              const on = interests.includes(it.key);
              return (
                <Pressable key={it.key} onPress={() => toggleInterest(it.key)} style={[styles.chip, on && styles.chipOn]} testID={`interest-${it.key}`}>
                  <Text style={[styles.chipText, on && { color: "#fff" }]}>{lang === "it" ? it.it : it.en}</Text>
                </Pressable>
              );
            })}
          </View>

          {msg && <Text style={styles.error}>{msg}</Text>}
          <Pressable onPress={save} disabled={saving} style={[styles.saveBtn, saving && { opacity: 0.6 }]} testID="prof-save">
            {saving ? <ActivityIndicator color="#fff" /> : <Text style={styles.saveText}>{t(lang, "prof_save")}</Text>}
          </Pressable>
          {!!first && (
            <Pressable onPress={skip} style={{ alignItems: "center", marginTop: spacing.md }} testID="prof-skip">
              <Text style={styles.skip}>{t(lang, "prof_skip")}</Text>
            </Pressable>
          )}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.sm },
  iconBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 20, color: TITLE },
  scroll: { paddingHorizontal: spacing.lg, paddingBottom: 80 },
  intro: { fontFamily: font(400), fontSize: 14, lineHeight: 20, color: colors.onSurfaceTertiary, marginBottom: spacing.md },
  preview: { alignItems: "center", gap: spacing.sm, marginVertical: spacing.md },
  previewName: { fontFamily: titleFont(700), fontSize: 18, color: TITLE },
  label: { fontFamily: font(600), fontSize: 13, color: BRAND_GREEN, textTransform: "uppercase", letterSpacing: 0.5, marginTop: spacing.lg, marginBottom: spacing.sm },
  avatarGrid: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  avatarCell: { padding: 3, borderRadius: 40, borderWidth: 2, borderColor: "transparent" },
  avatarCellOn: { borderColor: "#7A2812" },
  input: { borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 11, fontFamily: font(400), fontSize: 15, color: colors.onSurface, backgroundColor: colors.surface },
  switchRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: spacing.md, marginTop: spacing.sm },
  switchText: { flex: 1, fontFamily: font(400), fontSize: 13.5, color: colors.onSurfaceTertiary },
  counter: { fontFamily: font(400), fontSize: 11, color: colors.muted, textAlign: "right", marginTop: 4 },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: { paddingHorizontal: 12, paddingVertical: 7, borderRadius: radius.pill, borderWidth: 1, borderColor: BRAND_GREEN },
  chipOn: { backgroundColor: BRAND_GREEN },
  chipText: { fontFamily: font(500), fontSize: 13, color: BRAND_GREEN },
  error: { fontFamily: font(500), fontSize: 13, color: colors.error, textAlign: "center", marginTop: spacing.md },
  saveBtn: { marginTop: spacing.xl, alignItems: "center", justifyContent: "center", paddingVertical: 14, borderRadius: radius.pill, backgroundColor: BRAND_GREEN },
  saveText: { fontFamily: font(600), fontSize: 15, color: "#fff" },
  skip: { fontFamily: font(500), fontSize: 14, color: colors.muted, textDecorationLine: "underline" },
});
