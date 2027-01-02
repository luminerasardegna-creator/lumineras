import React, { useState } from "react";
import { View, Text, StyleSheet, TextInput, Pressable, ActivityIndicator, ScrollView } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, BRAND_GREEN, titleFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

// Without a token: asks for the email and sends the link. With ?token=... (from the email): sets the new password.
export default function ResetPasswordScreen() {
  const router = useRouter();
  const { lang, apiFetch, logout } = useAuth();
  const { token } = useLocalSearchParams<{ token?: string }>();
  const [badLink, setBadLink] = useState(false);
  const [value, setValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const choosing = !!token && !badLink;

  const submit = async () => {
    const text = choosing ? value : value.trim();
    if (choosing ? text.length < 6 : !text.includes("@")) {
      setError(choosing ? t(lang, "pwd_new_hint") : t(lang, "pwd_forgot_text"));
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const r = choosing
        ? await apiFetch("/api/auth/reset-password", { method: "POST", body: JSON.stringify({ token, new_password: text }) })
        : await apiFetch("/api/auth/forgot-password", { method: "POST", body: JSON.stringify({ email: text, lang }) });
      if (r.ok) {
        if (choosing) await logout();
        setDone(true);
      } else if (choosing && r.status === 400) {
        setBadLink(true);
        setValue("");
        setError(t(lang, "pwd_bad_link"));
      } else {
        setError(t(lang, "pwd_error"));
      }
    } catch {
      setError(t(lang, "pwd_error"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.container} testID="reset-password-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/auth"))} style={styles.backBtn} testID="reset-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
      </View>
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <Text style={styles.title}>{t(lang, choosing ? "pwd_new_title" : "pwd_forgot")}</Text>
        {done ? (
          <>
            <Text style={styles.text} testID="reset-done">{t(lang, choosing ? "pwd_saved" : "pwd_sent")}</Text>
            <Pressable onPress={() => router.replace("/auth")} style={styles.btn} testID="reset-login">
              <Text style={styles.btnText}>{t(lang, "login")}</Text>
            </Pressable>
          </>
        ) : (
          <>
            <Text style={styles.text}>{t(lang, choosing ? "pwd_new_hint" : "pwd_forgot_text")}</Text>
            <TextInput
              key={choosing ? "password" : "email"}
              value={value}
              onChangeText={setValue}
              secureTextEntry={choosing}
              autoCapitalize="none"
              keyboardType={choosing ? "default" : "email-address"}
              autoComplete={choosing ? "new-password" : "email"}
              placeholder={t(lang, choosing ? "password" : "email")}
              placeholderTextColor={colors.muted}
              onSubmitEditing={submit}
              style={styles.input}
              testID="reset-input"
            />
            {error && <Text style={styles.error} testID="reset-error">{error}</Text>}
            <Pressable onPress={submit} disabled={loading} style={[styles.btn, loading && { opacity: 0.6 }]} testID="reset-submit">
              {loading ? <ActivityIndicator color="#fff" /> : <Text style={styles.btnText}>{t(lang, choosing ? "pwd_save" : "pwd_send")}</Text>}
            </Pressable>
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  backBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  scroll: { padding: spacing.lg, paddingTop: spacing.xl, width: "100%", maxWidth: 480, alignSelf: "center" },
  title: { fontFamily: titleFont(700), fontSize: 31, lineHeight: 35, color: colors.onSurface, marginBottom: spacing.sm },
  text: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurfaceTertiary, marginBottom: spacing.lg },
  input: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 16, color: colors.onSurface },
  error: { color: colors.error, fontFamily: font(500), fontSize: 13, marginTop: spacing.sm },
  btn: { backgroundColor: BRAND_GREEN, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center", marginTop: spacing.lg },
  btnText: { color: "#fff", fontFamily: font(600), fontSize: 15 },
});
