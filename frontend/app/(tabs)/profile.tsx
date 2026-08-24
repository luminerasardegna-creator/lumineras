import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, Pressable, ScrollView, Dimensions } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, Lang } from "@/src/i18n";

const BANNER = require("../../assets/discover-banner.png");

export default function ProfileScreen() {
  const router = useRouter();
  const { user, lang, setLang, logout, apiFetch } = useAuth();
  const [bannerCrop, setBannerCrop] = useState<number | null>(null);

  useEffect(() => {
    if (user?.role !== "admin") return;
    (async () => {
      try {
        const r = await apiFetch("/api/settings/ui");
        if (r.ok) { const d = await r.json(); setBannerCrop(typeof d.banner_crop === "number" ? d.banner_crop : 7); }
      } catch { /* silent */ }
    })();
  }, [user?.role, apiFetch]);

  const saveCrop = (v: number) => {
    const clamped = Math.max(0, Math.min(60, v));
    setBannerCrop(clamped);
    apiFetch("/api/admin/settings/ui", { method: "PUT", body: JSON.stringify({ banner_crop: clamped }) }).catch(() => {});
  };

  const previewW = Dimensions.get("window").width - spacing.lg * 4;
  const previewScale = previewW / Dimensions.get("window").width;
  const crop = bannerCrop ?? 7;
  const cropPx = crop * previewScale;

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
                <Text style={styles.roleText}>{user.role.toUpperCase()}</Text>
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

        {user?.role === "admin" && (
          <>
            <Text style={styles.sectionTitle}>Admin</Text>
            <Pressable onPress={() => router.push("/admin")} style={styles.rowBtn} testID="admin-panel-btn">
              <Ionicons name="shield-checkmark-outline" size={20} color={colors.onSurface} />
              <Text style={styles.rowBtnText}>{t(lang, "admin_panel")}</Text>
              <Ionicons name="chevron-forward" size={18} color={colors.muted} />
            </Pressable>

            <View style={[styles.rowBtn, styles.cropCard]} testID="banner-crop-card">
              <View style={{ flexDirection: "row", alignItems: "center", gap: spacing.sm }}>
                <Ionicons name="crop-outline" size={18} color={colors.onSurface} />
                <Text style={styles.rowBtnText}>{t(lang, "banner_crop")}</Text>
              </View>
              <Text style={styles.cropHint}>{t(lang, "banner_crop_hint")}</Text>
              <View style={[styles.cropPreview, { width: previewW, height: previewW / 1.75 }]}>
                <Image
                  source={BANNER}
                  style={{ marginLeft: -cropPx, marginTop: -cropPx, width: previewW + cropPx * 2, height: (previewW + cropPx * 2) / 1.75 }}
                  contentFit="cover"
                />
              </View>
              <View style={styles.cropStepper}>
                <Pressable
                  onPress={() => saveCrop(crop - 2)}
                  disabled={bannerCrop === null || crop <= 0}
                  style={[styles.cropBtn, (bannerCrop === null || crop <= 0) && styles.cropBtnDisabled]}
                  testID="banner-crop-minus"
                >
                  <Ionicons name="remove" size={20} color={crop <= 0 ? colors.muted : colors.brandPrimary} />
                </Pressable>
                <View style={styles.cropValue} testID="banner-crop-value">
                  <Text style={styles.cropValueText}>{bannerCrop === null ? "…" : `${crop} px`}</Text>
                </View>
                <Pressable
                  onPress={() => saveCrop(crop + 2)}
                  disabled={bannerCrop === null || crop >= 60}
                  style={[styles.cropBtn, (bannerCrop === null || crop >= 60) && styles.cropBtnDisabled]}
                  testID="banner-crop-plus"
                >
                  <Ionicons name="add" size={20} color={crop >= 60 ? colors.muted : colors.brandPrimary} />
                </Pressable>
              </View>
            </View>
          </>
        )}

        {user && (
          <Pressable onPress={logout} style={[styles.rowBtn, { marginTop: spacing.lg }]} testID="logout-btn">
            <Ionicons name="log-out-outline" size={20} color={colors.error} />
            <Text style={[styles.rowBtnText, { color: colors.error }]}>{t(lang, "logout")}</Text>
            <View style={{ width: 18 }} />
          </Pressable>
        )}

        <View style={{ height: 40 }} />
        <Text style={styles.footer}>LUMI · Sardinia experiential tourism</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#E4F0F6" },
  scroll: { padding: spacing.lg, paddingBottom: 120 },
  headerTitle: { fontFamily: titleFont(700), fontSize: 24, color: colors.onSurface, marginBottom: spacing.lg },
  userCard: {
    flexDirection: "row", alignItems: "center", gap: spacing.md,
    backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg,
    padding: spacing.lg, borderWidth: 1, borderColor: colors.border,
  },
  avatar: { width: 52, height: 52, borderRadius: 26, backgroundColor: colors.brandTertiary, alignItems: "center", justifyContent: "center" },
  avatarText: { fontFamily: font(500), fontSize: 20, color: colors.onBrandTertiary },
  userName: { fontFamily: font(500), fontSize: 16, color: colors.onSurface },
  userEmail: { fontFamily: font(400), fontSize: 13, color: colors.onSurfaceTertiary, marginTop: 2 },
  roleBadge: { alignSelf: "flex-start", marginTop: 6, paddingHorizontal: 8, paddingVertical: 2, borderRadius: radius.pill, backgroundColor: colors.onSurface },
  roleText: { color: colors.onSurfaceInverse, fontFamily: font(500), fontSize: 9, letterSpacing: 1 },
  loginBtn: { backgroundColor: colors.brandPrimary, paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, borderRadius: radius.pill },
  loginBtnText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 13 },
  sectionTitle: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: spacing.xl, marginBottom: spacing.sm, textTransform: "uppercase", letterSpacing: 1 },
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
  rowBtnText: { flex: 1, fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  cropCard: { flexDirection: "column", alignItems: "stretch", marginTop: spacing.md, gap: spacing.sm },
  cropHint: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, lineHeight: 17 },
  cropPreview: { borderRadius: radius.md, overflow: "hidden", backgroundColor: colors.surfaceTertiary, alignSelf: "center" },
  cropStepper: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.md, marginTop: spacing.xs },
  cropBtn: { width: 40, height: 40, borderRadius: 20, borderWidth: 1.5, borderColor: colors.brandPrimary, alignItems: "center", justifyContent: "center", backgroundColor: colors.surfaceSecondary },
  cropBtnDisabled: { borderColor: colors.border, backgroundColor: colors.surfaceTertiary },
  cropValue: { minWidth: 80, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center", backgroundColor: colors.brandPrimary + "12", borderWidth: 1, borderColor: colors.brandPrimary + "40", paddingHorizontal: spacing.md },
  cropValueText: { fontFamily: font(600), fontSize: 15, color: colors.brandPrimary },
  footer: { textAlign: "center", fontFamily: font(400), fontSize: 11, color: colors.muted, marginTop: spacing.xl },
});
