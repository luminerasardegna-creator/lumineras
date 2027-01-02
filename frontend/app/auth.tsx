import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, TextInput, Pressable, ActivityIndicator, ScrollView, KeyboardAvoidingView, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter, type Href } from "expo-router";
import { colors, spacing, radius, font, titleFont, INK, LIME } from "@/src/theme";
import { AuthError, useAuth } from "@/src/auth";
import { googleReturn } from "@/src/google-login";
import { pageBeforeLogin, safePage } from "@/src/after-login";
import { t } from "@/src/i18n";
import RulesBox from "@/src/components/RulesBox";

// Set EXPO_PUBLIC_GOOGLE_LOGIN=off to hide the Google button.
const GOOGLE_LOGIN_ENABLED = process.env.EXPO_PUBLIC_GOOGLE_LOGIN !== "off";

export default function AuthScreen() {
  const router = useRouter();
  // the page the person asked for before the login, when it is not the one behind this screen
  const next = safePage(useLocalSearchParams<{ next?: string }>().next) || googleReturn?.next || "";
  const { lang, login, register, loginWithGoogle, googleFailed, user, loading: authLoading, apiFetch } = useAuth();
  const [canReset, setCanReset] = useState(false);
  const [googleHere, setGoogleHere] = useState(true);
  // this page was opened by Google after the account was chosen: the login is being completed
  const returning = !!googleReturn?.idToken && authLoading;
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState<"tourist" | "promoter">("tourist");
  const [accepted, setAccepted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const r = await apiFetch("/api/auth/options");
        if (!r.ok) return;
        const o = await r.json();
        setCanReset(!!o.password_reset);
        // the direct Google login works in the web app only
        setGoogleHere(Platform.OS === "web" || !o.google_client_id);
      } catch { /* the link stays hidden */ }
    })();
  }, [apiFetch]);

  useEffect(() => {
    // the router puts back the address it started from: take Google's answer out of it again
    if (!googleReturn || authLoading || !window.location.hash) return;
    window.history.replaceState(window.history.state, "", window.location.pathname);
  }, [authLoading]);

  useEffect(() => {
    if (googleReturn?.idToken && !authLoading && user && !googleFailed) router.replace((next || "/(tabs)/discover") as Href);
  }, [authLoading, user, googleFailed, router, next]);

  const closeAuth = () => {
    if (router.canGoBack()) (router.canGoBack() ? router.back() : router.replace("/discover"));
    else router.replace("/(tabs)/discover");
  };

  const afterLogin = () => (next ? router.replace(next as Href) : closeAuth());

  const submit = async () => {
    setError(null);
    if (mode === "register" && !accepted) { setError(t(lang, "rules_needed")); return; }
    setLoading(true);
    try {
      if (mode === "login") {
        await login(email.trim(), password);
      } else {
        await register(email.trim(), password, name.trim() || email.split("@")[0], role, accepted);
      }
      afterLogin();
    } catch (e: any) {
      setError(e instanceof AuthError ? (e.key ? t(lang, e.key) : e.message || t(lang, "pwd_error")) : t(lang, "pwd_error"));
    } finally {
      setLoading(false);
    }
  };

  const onGoogle = async () => {
    setError(null);
    setGoogleLoading(true);
    try {
      await loginWithGoogle(next || pageBeforeLogin());
      // web redirects away; on mobile, close modal if we got a session
      if (Platform.OS !== "web") afterLogin();
    } catch {
      setError(t(lang, "google_failed"));
    } finally {
      setGoogleLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.container} testID="auth-screen">
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <View style={styles.header}>
          <Pressable onPress={closeAuth} style={styles.closeBtn} testID="auth-close">
            <Ionicons name="close" size={22} color={colors.onSurface} />
          </Pressable>
          <Text style={styles.brand}>LUMI</Text>
          <View style={{ width: 40 }} />
        </View>

        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <Text style={styles.title}>{mode === "login" ? t(lang, "login") : t(lang, "register")}</Text>
          {next === "/create-event" && <Text style={styles.why} testID="auth-why">{t(lang, "auth_why_event")}</Text>}

          <View style={styles.segRow}>
            <Pressable onPress={() => setMode("login")} style={[styles.segBtn, mode === "login" && styles.segBtnActive]} testID="auth-mode-login">
              <Text style={[styles.segText, mode === "login" && styles.segTextActive]}>{t(lang, "login")}</Text>
            </Pressable>
            <Pressable onPress={() => setMode("register")} style={[styles.segBtn, mode === "register" && styles.segBtnActive]} testID="auth-mode-register">
              <Text style={[styles.segText, mode === "register" && styles.segTextActive]}>{t(lang, "register")}</Text>
            </Pressable>
          </View>

          {mode === "register" && (
            <>
              <Field label={t(lang, "name")}>
                <TextInput value={name} onChangeText={setName} style={styles.input} placeholder="Marco Rossi" placeholderTextColor={colors.muted} testID="input-name" />
              </Field>
              <Field label="">
                <View style={styles.roleRow}>
                  <Pressable onPress={() => setRole("tourist")} style={[styles.roleCard, role === "tourist" && styles.roleCardActive]} testID="role-tourist">
                    <Ionicons name="airplane-outline" size={22} color={role === "tourist" ? colors.onBrandPrimary : colors.onSurface} />
                    <Text style={[styles.roleText, role === "tourist" && styles.roleTextActive]}>{t(lang, "role_tourist")}</Text>
                  </Pressable>
                  <Pressable onPress={() => setRole("promoter")} style={[styles.roleCard, role === "promoter" && styles.roleCardActive]} testID="role-promoter">
                    <Ionicons name="megaphone-outline" size={22} color={role === "promoter" ? colors.onBrandPrimary : colors.onSurface} />
                    <Text style={[styles.roleText, role === "promoter" && styles.roleTextActive]}>{t(lang, "role_promoter")}</Text>
                  </Pressable>
                </View>
              </Field>
            </>
          )}

          <Field label={t(lang, "email")}>
            <TextInput value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" style={styles.input} placeholder="nome@esempio.it" placeholderTextColor={colors.muted} testID="input-email" />
          </Field>

          <Field label={t(lang, "password")}>
            <TextInput value={password} onChangeText={setPassword} secureTextEntry onSubmitEditing={submit} returnKeyType="go" style={styles.input} placeholder={mode === "register" ? t(lang, "pwd_min") : "••••••"} placeholderTextColor={colors.muted} testID="input-password" />
          </Field>

          {mode === "login" && canReset && (
            <Pressable onPress={() => router.push("/reset-password")} hitSlop={8} style={{ alignSelf: "flex-start" }} testID="auth-forgot">
              <Text style={styles.forgotText}>{t(lang, "pwd_forgot")}</Text>
            </Pressable>
          )}

          {mode === "register" && <RulesBox checked={accepted} onChange={(v) => { setAccepted(v); setError(null); }} />}

          {(error || googleFailed) && <Text style={styles.errorText} testID="auth-error">{error || t(lang, "google_failed")}</Text>}

          <Pressable onPress={submit} disabled={loading} style={[styles.submitBtn, loading && { opacity: 0.6 }]} testID="auth-submit">
            {loading ? <ActivityIndicator color="#fff" /> : <Text style={styles.submitText}>{mode === "login" ? t(lang, "login") : t(lang, "register")}</Text>}
          </Pressable>

          {GOOGLE_LOGIN_ENABLED && googleHere && (<>
          <View style={styles.dividerRow}>
            <View style={styles.divider} />
            <Text style={styles.dividerText}>{t(lang, "or_divider")}</Text>
            <View style={styles.divider} />
          </View>

          <Pressable onPress={onGoogle} disabled={googleLoading || returning} style={[styles.googleBtn, (googleLoading || returning) && { opacity: 0.6 }]} testID="auth-google">
            {googleLoading || returning ? <ActivityIndicator color={colors.onSurface} /> : (
              <>
                <Ionicons name="logo-google" size={18} color="#EA4335" />
                <Text style={styles.googleText}>{t(lang, "continue_google")}</Text>
              </>
            )}
          </Pressable>
          </>)}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const Field = ({ label, children }: { label: string; children: React.ReactNode }) => (
  <View style={{ marginBottom: spacing.md }}>
    {label ? <Text style={styles.label}>{label}</Text> : null}
    {children}
  </View>
);

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", gap: spacing.md, alignItems: "center", paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  closeBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  brand: { fontFamily: titleFont(), fontSize: 24, lineHeight: 30, color: INK },
  scroll: { padding: spacing.lg, paddingBottom: spacing.xxl, width: "100%", maxWidth: 480, alignSelf: "center" },
  title: { fontFamily: titleFont(700), fontSize: 31, lineHeight: 35, color: colors.onSurface, marginBottom: spacing.lg },
  why: { fontFamily: font(400), fontSize: 16, lineHeight: 23, color: colors.onSurface, marginTop: -spacing.sm, marginBottom: spacing.lg },
  segRow: { flexDirection: "row", backgroundColor: colors.surfaceTertiary, borderRadius: radius.pill, padding: 4, marginBottom: spacing.xl },
  segBtn: { flex: 1, paddingVertical: 10, borderRadius: radius.pill, alignItems: "center" },
  segBtnActive: { backgroundColor: colors.surfaceSecondary },
  segText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  segTextActive: { color: colors.onSurface },
  label: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary, marginBottom: spacing.sm },
  input: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  roleRow: { flexDirection: "row", gap: spacing.md },
  roleCard: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.sm, paddingVertical: spacing.lg, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surfaceSecondary },
  roleCardActive: { backgroundColor: colors.brandPrimary, borderColor: colors.brandPrimary },
  roleText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  roleTextActive: { color: colors.onBrandPrimary },
  forgotText: { color: colors.onSurface, fontFamily: font(500), fontSize: 13, textDecorationLine: "underline" },
  errorText: { color: colors.error, fontFamily: font(500), fontSize: 13, marginTop: spacing.sm },
  submitBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center", marginTop: spacing.lg },
  submitText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 15 },
  dividerRow: { flexDirection: "row", alignItems: "center", gap: spacing.md, marginTop: spacing.lg },
  divider: { flex: 1, height: 1, backgroundColor: colors.border },
  dividerText: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1 },
  googleBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.pill, paddingVertical: 14, marginTop: spacing.lg },
  googleText: { color: colors.onSurface, fontFamily: font(500), fontSize: 15 },
});
