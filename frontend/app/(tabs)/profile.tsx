import React, { useCallback, useEffect, useState } from "react";
import { View, Text, StyleSheet, Pressable, ScrollView, Linking, ActivityIndicator, TextInput } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter, useFocusEffect } from "expo-router";
import { colors, spacing, radius, font, titleFont, NIGHT, TITLE, INK, LUCE, LIME, accentFont } from "@/src/theme";
import { privacyUrl, rulesUrl } from "@/src/site-pages";
import { openOut } from "@/src/open-out";
import { useAuth } from "@/src/auth";
import { t, Lang } from "@/src/i18n";
import { Avatar } from "@/src/avatars";

export default function ProfileScreen() {
  const router = useRouter();
  const { user, lang, setLang, logout, apiFetch } = useAuth();
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [showPwd, setShowPwd] = useState(false);
  const [curPwd, setCurPwd] = useState("");
  const [newPwd, setNewPwd] = useState("");
  const [confPwd, setConfPwd] = useState("");
  const [pwdSaving, setPwdSaving] = useState(false);
  const [pwdMsg, setPwdMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [nick, setNick] = useState("");
  const [me, setMe] = useState<any | null>(null);
  const [nickDraft, setNickDraft] = useState("");
  const [nickEdit, setNickEdit] = useState(false);
  const [nickMsg, setNickMsg] = useState<string | null>(null);

  useFocusEffect(useCallback(() => {
    if (!user) return;
    apiFetch("/api/auth/me").then((r) => (r.ok ? r.json() : null)).then((d) => { if (d) { setMe(d); if (d.nickname) setNick(d.nickname); } }).catch(() => {});
  }, [user, apiFetch]));

  const saveNick = async () => {
    setNickMsg(null);
    const r = await apiFetch("/api/auth/me/nickname", { method: "PATCH", body: JSON.stringify({ nickname: nickDraft.trim() }) });
    const d = await r.json().catch(() => ({}));
    if (r.ok) { setNick(d.nickname); setNickEdit(false); }
    else setNickMsg(typeof d.detail === "string" ? d.detail : t(lang, "pwd_error"));
  };

  const changePassword = async () => {
    setPwdMsg(null);
    if (newPwd !== confPwd) {
      setPwdMsg({ ok: false, text: t(lang, "passwords_no_match") });
      return;
    }
    setPwdSaving(true);
    try {
      const r = await apiFetch("/api/auth/me/password", {
        method: "PATCH",
        body: JSON.stringify({ current_password: curPwd, new_password: newPwd }),
      });
      if (r.status === 204) {
        setPwdMsg({ ok: true, text: t(lang, "password_changed") });
        setCurPwd(""); setNewPwd(""); setConfPwd("");
      } else {
        const d = await r.json().catch(() => ({}));
        setPwdMsg({ ok: false, text: typeof d.detail === "string" ? d.detail : t(lang, "pwd_error") });
      }
    } catch {
      setPwdMsg({ ok: false, text: t(lang, "pwd_error") });
    } finally {
      setPwdSaving(false);
    }
  };

  const deleteAccount = async () => {
    setDeleting(true);
    try {
      const r = await apiFetch("/api/auth/me", { method: "DELETE" });
      if (r.ok) await logout();
    } catch { /* silent */ }
    finally { setDeleting(false); setConfirmDelete(false); }
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="profile-screen">
      <ScrollView contentContainerStyle={styles.scroll}>
        <Text style={styles.headerTitle}>{t(lang, "tab_profile")}</Text>

        {user ? (
          <View style={styles.userCard} testID="profile-user-card">
            <View style={styles.avatar}>
              <Text style={styles.avatarText}>{(user.name || user.email || "?").charAt(0).toUpperCase()}</Text>
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.userName}>{user.name}</Text>
              <Text style={styles.userEmail}>{user.email}</Text>
              <View style={styles.roleBadge}>
                <Text style={styles.roleText}>{user.role === "admin" ? "ADMIN" : t(lang, user.role === "promoter" ? "role_promoter" : "role_tourist").toUpperCase()}</Text>
              </View>
            </View>
          </View>
        ) : (
          <View style={styles.userCard}>
            <View style={{ flex: 1 }}>
              <Text style={styles.userName}>{t(lang, "welcome")}</Text>
              <Text style={styles.userEmail}>{t(lang, "guest_hint")}</Text>
            </View>
            <Pressable onPress={() => router.push("/auth")} style={styles.loginBtn} testID="profile-login-btn">
              <Text style={styles.loginBtnText}>{t(lang, "login")}</Text>
            </Pressable>
          </View>
        )}

        <Text style={styles.sectionTitle}>{t(lang, "language")}</Text>
        <View style={styles.langRow}>
          {(["it", "en", "de", "fr", "es"] as Lang[]).map((l) => (
            <Pressable
              key={l}
              onPress={() => setLang(l)}
              style={[styles.langBtn, lang === l && styles.langBtnActive]}
              testID={`lang-${l}`}
            >
              <Text style={[styles.langText, lang === l && styles.langTextActive]}>{l.toUpperCase()}</Text>
            </Pressable>
          ))}
        </View>

        {user && (
          <Pressable onPress={() => router.push("/favorites")} style={[styles.rowBtn, { marginTop: spacing.lg }]} testID="profile-favorites-btn">
            <Ionicons name="heart-outline" size={20} color={colors.onSurface} />
            <Text style={styles.rowBtnText}>{t(lang, "favorites")}</Text>
            <Ionicons name="chevron-forward" size={18} color={colors.muted} />
          </Pressable>
        )}

        {user && (
          <Pressable onPress={() => router.push("/my-tables")} style={[styles.rowBtn, { marginTop: spacing.md }]} testID="profile-mytables-btn">
            <Ionicons name="restaurant-outline" size={20} color={colors.moodFood} />
            <Text style={styles.rowBtnText}>{t(lang, "my_tables")}</Text>
            <Ionicons name="chevron-forward" size={18} color={colors.muted} />
          </Pressable>
        )}

        {user && (
          <Pressable onPress={() => router.push("/my-itineraries")} style={[styles.rowBtn, { marginTop: spacing.md }]} testID="profile-myitineraries-btn">
            <Ionicons name="trail-sign-outline" size={20} color={colors.brandPrimary} />
            <Text style={styles.rowBtnText}>{t(lang, "my_itineraries")}</Text>
            <Ionicons name="chevron-forward" size={18} color={colors.muted} />
          </Pressable>
        )}

        <Pressable onPress={() => router.push("/community")} style={[styles.rowBtn, { marginTop: spacing.md }]} testID="profile-community-btn">
          <Ionicons name="people-outline" size={20} color={colors.brandPrimary} />
          <Text style={styles.rowBtnText}>{t(lang, "com_title")}</Text>
          <Ionicons name="chevron-forward" size={18} color={colors.muted} />
        </Pressable>

        <Pressable
          onPress={() => Linking.openURL("https://www.instagram.com/luminerasardegna/")}
          style={[styles.rowBtn, { marginTop: spacing.md }]}
          testID="profile-instagram-btn"
        >
          <Ionicons name="logo-instagram" size={20} color="#C13584" />
          <Text style={styles.rowBtnText}>{t(lang, "follow_instagram")}</Text>
          <Ionicons name="open-outline" size={16} color={colors.muted} />
        </Pressable>

        <Pressable onPress={() => router.push("/classifica")} style={[styles.rowBtn, { marginTop: spacing.md }]} testID="profile-leaderboard-btn">
          <Ionicons name="trophy-outline" size={20} color={colors.onSurface} />
          <Text style={styles.rowBtnText}>{t(lang, "leaderboard")}</Text>
          <Ionicons name="chevron-forward" size={18} color={colors.muted} />
        </Pressable>

        <Pressable onPress={() => router.push("/aziende")} style={[styles.rowBtn, { marginTop: spacing.md }]} testID="profile-aziende-btn">
          <Ionicons name="business-outline" size={20} color={colors.onSurface} />
          <Text style={styles.rowBtnText}>{t(lang, "for_business")}</Text>
          <Ionicons name="chevron-forward" size={18} color={colors.muted} />
        </Pressable>

        <Pressable onPress={() => router.push("/missione")} style={[styles.rowBtn, { marginTop: spacing.md }]} testID="profile-missione-btn">
          <Ionicons name="sparkles-outline" size={20} color={colors.moodWild} />
          <Text style={styles.rowBtnText}>{t(lang, "mission_title")}</Text>
          <Ionicons name="chevron-forward" size={18} color={colors.muted} />
        </Pressable>

        <Text style={styles.sectionTitle}>{t(lang, "rules_section")}</Text>
        {(["rules_link", "privacy_link"] as const).map((k) => (
          <Pressable key={k} onPress={() => openOut(k === "rules_link" ? rulesUrl(lang) : privacyUrl(lang))} style={[styles.rowBtn, k === "privacy_link" && { marginTop: spacing.md }]} testID={`profile-${k}`}>
            <Ionicons name={k === "rules_link" ? "document-text-outline" : "shield-outline"} size={20} color={colors.onSurface} />
            <Text style={styles.rowBtnText}>{t(lang, k)}</Text>
            <Ionicons name="open-outline" size={16} color={colors.muted} />
          </Pressable>
        ))}

        {user?.role === "admin" && (
          <>
            <Text style={styles.sectionTitle}>Admin</Text>
            <Pressable onPress={() => router.push("/admin")} style={styles.rowBtn} testID="admin-panel-btn">
              <Ionicons name="shield-checkmark-outline" size={20} color={colors.onSurface} />
              <Text style={styles.rowBtnText}>{t(lang, "admin_panel")}</Text>
              <Ionicons name="chevron-forward" size={18} color={colors.muted} />
            </Pressable>
            <Pressable onPress={() => router.push("/admin-visits")} style={styles.rowBtn} testID="admin-visits-row">
              <Ionicons name="stats-chart-outline" size={20} color={colors.onSurface} />
              <Text style={styles.rowBtnText}>Affluenza</Text>
              <Ionicons name="chevron-forward" size={18} color={colors.muted} />
            </Pressable>
          </>
        )}

        {user && (
          <Pressable onPress={() => router.push("/profilo-modifica")} style={[styles.pwdBox, { marginTop: spacing.lg, flexDirection: "row", alignItems: "center", gap: spacing.md }]} testID="community-profile">
            <Avatar avatar={me?.avatar} name={me?.show_real_name ? me?.name : nick} size={56} />
            <View style={{ flex: 1 }}>
              <Text style={styles.rowBtnText}>{me?.show_real_name ? me?.name : nick}</Text>
              <Text style={[styles.pwdMsg, { textAlign: "left" }]} numberOfLines={2}>{me?.bio || t(lang, "prof_intro")}</Text>
            </View>
            <Ionicons name="create-outline" size={20} color={colors.muted} />
          </Pressable>
        )}

        {user && (
          <Pressable onPress={() => { setShowPwd(!showPwd); setPwdMsg(null); }} style={[styles.rowBtn, { marginTop: spacing.lg }]} testID="change-password-btn">
            <Ionicons name="key-outline" size={20} color={colors.brandSecondary} />
            <Text style={styles.rowBtnText}>{t(lang, "change_password")}</Text>
            <Ionicons name={showPwd ? "chevron-up" : "chevron-forward"} size={18} color={colors.muted} />
          </Pressable>
        )}
        {user && showPwd && (
          <View style={styles.pwdBox} testID="change-password-box">
            <TextInput value={curPwd} onChangeText={setCurPwd} placeholder={t(lang, "current_password")} placeholderTextColor={colors.muted} secureTextEntry autoCapitalize="none" autoCorrect={false} style={styles.pwdInput} testID="pwd-current" />
            <TextInput value={newPwd} onChangeText={setNewPwd} placeholder={t(lang, "new_password")} placeholderTextColor={colors.muted} secureTextEntry autoCapitalize="none" autoCorrect={false} style={styles.pwdInput} testID="pwd-new" />
            <TextInput value={confPwd} onChangeText={setConfPwd} placeholder={t(lang, "confirm_password")} placeholderTextColor={colors.muted} secureTextEntry autoCapitalize="none" autoCorrect={false} style={styles.pwdInput} testID="pwd-confirm" />
            {pwdMsg && (
              <Text style={[styles.pwdMsg, { color: pwdMsg.ok ? colors.success : colors.error }]} testID="pwd-msg">{pwdMsg.text}</Text>
            )}
            <Pressable onPress={changePassword} disabled={pwdSaving || !curPwd || newPwd.length < 6 || !confPwd} style={[styles.pwdSaveBtn, (pwdSaving || !curPwd || newPwd.length < 6 || !confPwd) && { opacity: 0.5 }]} testID="pwd-save">
              {pwdSaving ? <ActivityIndicator size="small" color="#fff" /> : (
                <Text style={styles.pwdSaveText}>{t(lang, "save_password")}</Text>
              )}
            </Pressable>
          </View>
        )}

        {user && (
          <Pressable onPress={logout} style={[styles.rowBtn, { marginTop: spacing.lg }]} testID="logout-btn">
            <Ionicons name="log-out-outline" size={20} color={colors.error} />
            <Text style={[styles.rowBtnText, { color: colors.error }]}>{t(lang, "logout")}</Text>
            <View style={{ width: 18 }} />
          </Pressable>
        )}

        {user && !confirmDelete && (
          <Pressable onPress={() => setConfirmDelete(true)} style={[styles.rowBtn, { marginTop: spacing.md }]} testID="delete-account-btn">
            <Ionicons name="trash-outline" size={20} color={colors.error} />
            <Text style={[styles.rowBtnText, { color: colors.error }]}>{t(lang, "delete_account")}</Text>
            <View style={{ width: 18 }} />
          </Pressable>
        )}
        {user && confirmDelete && (
          <View style={styles.deleteBox} testID="delete-account-confirm-box">
            <Text style={styles.deleteWarn}>{t(lang, "delete_account_warn")}</Text>
            <View style={{ flexDirection: "row", gap: spacing.sm }}>
              <Pressable onPress={() => setConfirmDelete(false)} disabled={deleting} style={styles.deleteCancelBtn} testID="delete-account-cancel">
                <Text style={styles.deleteCancelText}>{t(lang, "cancel_generic")}</Text>
              </Pressable>
              <Pressable onPress={deleteAccount} disabled={deleting} style={[styles.deleteConfirmBtn, deleting && { opacity: 0.6 }]} testID="delete-account-confirm">
                {deleting ? <ActivityIndicator size="small" color="#fff" /> : (
                  <Text style={styles.deleteConfirmText}>{t(lang, "delete_account_confirm")}</Text>
                )}
              </Pressable>
            </View>
          </View>
        )}

        <View style={{ height: 40 }} />
        <Text style={styles.footer}>LUMI · Sardinia experiential tourism</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: NIGHT },
  scroll: { padding: spacing.lg, paddingBottom: 120, width: "100%", maxWidth: 760, alignSelf: "center" },
  headerTitle: { fontFamily: titleFont(700), fontSize: 30, lineHeight: 36, color: INK, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8", marginHorizontal: -spacing.lg, marginTop: -spacing.lg, paddingHorizontal: spacing.lg, paddingVertical: spacing.md, marginBottom: spacing.lg },
  userCard: {
    flexDirection: "row", alignItems: "center", gap: spacing.md,
    backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg,
    padding: spacing.lg, borderWidth: 1, borderColor: colors.border,
  },
  avatar: { width: 52, height: 52, borderRadius: 26, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  avatarText: { fontFamily: font(500), fontSize: 20, color: colors.onBrandTertiary },
  userName: { fontFamily: titleFont(), fontSize: 19, lineHeight: 23, color: colors.onSurface },
  userEmail: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: 2 },
  roleBadge: { alignSelf: "flex-start", marginTop: 6, paddingHorizontal: 8, paddingVertical: 2, borderRadius: radius.pill, backgroundColor: colors.onSurface },
  roleText: { color: colors.onSurfaceInverse, fontFamily: font(500), fontSize: 11, letterSpacing: 0.5 },
  loginBtn: { backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, borderRadius: radius.pill },
  loginBtnText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 13 },
  sectionTitle: { fontFamily: accentFont(), fontSize: 20, lineHeight: 24, color: TITLE, marginTop: spacing.xl, marginBottom: spacing.sm },
  langRow: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  langBtn: { flexGrow: 1, minWidth: 56, paddingVertical: spacing.md, paddingHorizontal: spacing.sm, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary, alignItems: "center" },
  langBtnActive: { backgroundColor: colors.onSurface, borderColor: colors.onSurface },
  langText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  langTextActive: { color: colors.onSurfaceInverse },
  rowBtn: {
    flexDirection: "row", alignItems: "center", gap: spacing.md,
    backgroundColor: colors.surfaceSecondary, borderRadius: radius.md,
    padding: spacing.md, borderWidth: 1, borderColor: colors.border,
  },
  rowBtnText: { flex: 1, fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  footer: { textAlign: "center", fontFamily: font(400), fontSize: 11, color: colors.muted, marginTop: spacing.xl },
  deleteBox: { marginTop: spacing.md, backgroundColor: "#FBE1E8", borderWidth: 1, borderColor: colors.error + "33", borderRadius: radius.lg, padding: spacing.md, gap: spacing.md },
  deleteWarn: { fontFamily: font(400), fontSize: 13, color: colors.onSurface, lineHeight: 18 },
  deleteCancelBtn: { flex: 1, alignItems: "center", justifyContent: "center", paddingVertical: 11, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface },
  deleteCancelText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  deleteConfirmBtn: { flex: 1, alignItems: "center", justifyContent: "center", paddingVertical: 11, borderRadius: radius.pill, backgroundColor: colors.error },
  deleteConfirmText: { fontFamily: font(500), fontSize: 13, color: "#fff" },
  pwdBox: { marginTop: spacing.md, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, borderRadius: radius.lg, padding: spacing.md, gap: spacing.sm },
  pwdInput: { borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 11, fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, backgroundColor: colors.surface },
  pwdMsg: { fontFamily: font(500), fontSize: 12, textAlign: "center" },
  pwdSaveBtn: { alignItems: "center", justifyContent: "center", paddingVertical: 12, borderRadius: radius.pill, backgroundColor: colors.brandSecondary },
  pwdSaveText: { fontFamily: font(500), fontSize: 13, color: "#fff" },
});
