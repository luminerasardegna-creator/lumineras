import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, Pressable, TextInput,
  ActivityIndicator, KeyboardAvoidingView, Platform,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { LinearGradient } from "expo-linear-gradient";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, TITLE, INK, titleFont, LIME, accentFont, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { BUSINESSES, SERVICES } from "@/src/aziende";

type Plan = { id: string; name: string; tagline: string; features: string[] };

export default function AziendeScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [plans, setPlans] = useState<Plan[]>([]);
  const [loading, setLoading] = useState(true);
  const [service, setService] = useState("");
  const [selectedPlan, setSelectedPlan] = useState<string>("");
  const [company, setCompany] = useState("");
  const [contact, setContact] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    (async () => {
      const r = await apiFetch(`/api/plans?lang=${lang}`);
      if (r.ok) setPlans(await r.json());
      setLoading(false);
    })();
  }, [apiFetch, lang]);

  const send = async () => {
    if (!company || !contact || !email) { setMsg({ ok: false, text: t(lang, "lead_missing") }); return; }
    setSending(true); setMsg(null);
    const r = await apiFetch("/api/partner-leads", { method: "POST", body: JSON.stringify({ company_name: company, contact_name: contact, email, phone, plan: selectedPlan, message }) });
    setSending(false);
    if (r.ok) {
      setMsg({ ok: true, text: t(lang, "lead_ok") });
      setCompany(""); setContact(""); setEmail(""); setPhone(""); setMessage("");
    } else {
      setMsg({ ok: false, text: t(lang, "lead_error") });
    }
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="aziende-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="aziende-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>{t(lang, "biz_title")}</Text>
        <View style={{ width: 40 }} />
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <ScrollView contentContainerStyle={{ paddingBottom: 60 }} keyboardShouldPersistTaps="handled">
          <View style={styles.services}>
            {["", ...SERVICES].map((s) => (
              <Pressable key={s || "all"} onPress={() => setService(s)} style={[styles.service, service === s && styles.serviceOn]} accessibilityState={{ selected: service === s }} testID={`service-${s || "all"}`}>
                <Text style={[styles.serviceText, service === s && { color: "#FFFFFF" }]}>{t(lang, s ? `biz_${s}` : "biz_all")}</Text>
              </Pressable>
            ))}
          </View>
          {BUSINESSES.filter((b) => !service || b.services.includes(service)).map((b) => (
            <Pressable key={b.id} onPress={() => router.push({ pathname: "/azienda/[id]", params: { id: b.id } })} style={[styles.planCard, styles.planHead, { marginTop: 0, marginBottom: spacing.md, marginHorizontal: spacing.lg, alignItems: "center" }]} testID={`business-${b.id}`}>
              <View style={{ flex: 1 }}>
                <Text style={styles.planName}>{b.name}</Text>
                <Text style={styles.planTagline}>{b.kind}, {b.town}</Text>
              </View>
              <Ionicons name="chevron-forward" size={18} color={colors.muted} />
            </Pressable>
          ))}

          <LinearGradient colors={[colors.brandPrimary, "#0A6875"]} style={styles.hero}>
            <Ionicons name="business-outline" size={26} color="#fff" />
            <Text style={styles.heroTitle}>{t(lang, "business_title")}</Text>
            <Text style={styles.heroSub}>{t(lang, "business_sub")}</Text>
          </LinearGradient>

          <View style={styles.soonCard} testID="aziende-soon">
            <Text style={styles.soonTitle}>{t(lang, "biz_soon")}</Text>
            <Text style={styles.soonText}>{t(lang, "biz_soon_text")}</Text>
            <Text style={styles.soonText}>{t(lang, "biz_free")}</Text>
          </View>

          {loading ? (
            <View style={{ paddingVertical: spacing.xxl }}><ActivityIndicator color={colors.brandPrimary} /></View>
          ) : (
            <>
              <Text style={styles.sectionTitle}>{t(lang, "biz_preparing")}</Text>
              <View style={{ paddingHorizontal: spacing.lg, gap: spacing.md }}>
                {plans.map((p) => {
                  const active = selectedPlan === p.id;
                  return (
                    <Pressable key={p.id} onPress={() => setSelectedPlan(active ? "" : p.id)} style={[styles.planCard, active && styles.planCardActive]} testID={`plan-${p.id}`}>
                      <View style={styles.planHead}>
                        <View style={{ flex: 1 }}>
                          <Text style={styles.planName}>{p.name}</Text>
                          <Text style={styles.planTagline}>{p.tagline}</Text>
                        </View>
                        <Ionicons name={active ? "radio-button-on" : "radio-button-off"} size={22} color={active ? colors.brandPrimary : colors.muted} />
                      </View>
                      <View style={styles.soonBadge}><Text style={styles.soonBadgeText}>{t(lang, "biz_soon")}</Text></View>
                      <View style={styles.features}>
                        {p.features.map((f, i) => (
                          <View key={i} style={styles.featureRow}>
                            <Ionicons name="checkmark-circle" size={16} color={colors.success} />
                            <Text style={styles.featureText}>{f}</Text>
                          </View>
                        ))}
                      </View>
                    </Pressable>
                  );
                })}
              </View>

              <Text style={styles.sectionTitle}>{t(lang, "biz_leave_contact")}</Text>
              <View style={{ paddingHorizontal: spacing.lg, gap: spacing.md }}>
                <TextInput value={company} onChangeText={setCompany} style={styles.input} placeholder={t(lang, "lead_company")} placeholderTextColor={colors.muted} testID="lead-company" />
                <TextInput value={contact} onChangeText={setContact} style={styles.input} placeholder={t(lang, "lead_contact")} placeholderTextColor={colors.muted} testID="lead-contact" />
                <TextInput value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" style={styles.input} placeholder={t(lang, "email")} placeholderTextColor={colors.muted} testID="lead-email" />
                <TextInput value={phone} onChangeText={setPhone} keyboardType="phone-pad" style={styles.input} placeholder={t(lang, "lead_phone")} placeholderTextColor={colors.muted} testID="lead-phone" />
                <TextInput value={message} onChangeText={setMessage} multiline style={[styles.input, { height: 80, textAlignVertical: "top" }]} placeholder={t(lang, "lead_message")} placeholderTextColor={colors.muted} testID="lead-message" />
                {msg && <View style={[styles.toast, { backgroundColor: msg.ok ? colors.success : colors.error }]}><Text style={styles.toastText}>{msg.text}</Text></View>}
                <Pressable onPress={send} disabled={sending} style={[styles.sendBtn, sending && { opacity: 0.6 }]} testID="lead-send-btn">
                  {sending ? <ActivityIndicator color="#fff" /> : <Text style={styles.sendText}>{t(lang, "lead_send")}</Text>}
                </Pressable>
              </View>
            </>
          )}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  services: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm, paddingHorizontal: spacing.lg, paddingVertical: spacing.lg },
  service: { minHeight: 44, justifyContent: "center", paddingHorizontal: spacing.lg, borderRadius: radius.pill, borderWidth: 1, borderColor: INK },
  serviceOn: { backgroundColor: INK },
  serviceText: { fontFamily: font(500), fontSize: 14, color: INK },
  hero: { margin: spacing.lg, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, alignItems: "flex-start" },
  heroTitle: { fontFamily: font(500), fontSize: 22, color: "#fff" },
  heroSub: { fontFamily: mottoFont(), fontSize: 15, color: "#fff", opacity: 0.9 },
  soonCard: { marginHorizontal: spacing.lg, backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.lg, gap: spacing.xs },
  soonTitle: { fontFamily: font(600), fontSize: 18, color: TITLE },
  soonText: { fontFamily: font(400), fontSize: 14, lineHeight: 21, color: colors.onSurfaceTertiary },
  soonBadge: { alignSelf: "flex-start", marginTop: spacing.md, backgroundColor: colors.brandTertiary, borderRadius: radius.pill, paddingHorizontal: spacing.md, paddingVertical: 4 },
  soonBadgeText: { fontFamily: font(500), fontSize: 13, color: colors.onBrandTertiary },
  sectionTitle: { fontFamily: accentFont(), fontSize: 20, lineHeight: 24, color: TITLE, marginHorizontal: spacing.lg, marginTop: spacing.lg, marginBottom: spacing.md },
  planCard: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.lg },
  planCardActive: { borderColor: colors.brandPrimary, borderWidth: 2 },
  planHead: { flexDirection: "row", alignItems: "flex-start", gap: spacing.md, marginTop: spacing.sm },
  planName: { fontFamily: font(500), fontSize: 18, color: colors.onSurface },
  planTagline: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  features: { gap: spacing.sm, marginTop: spacing.md },
  featureRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  featureText: { fontFamily: font(400), fontSize: 13, color: colors.onSurface, flex: 1 },
  input: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  toast: { padding: spacing.md, borderRadius: radius.md },
  toastText: { color: "#fff", fontFamily: font(500), fontSize: 13, textAlign: "center" },
  sendBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center", marginTop: spacing.sm },
  sendText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 15 },
});
