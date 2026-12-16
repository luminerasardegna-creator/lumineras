import React, { useEffect, useState } from "react";
import {
  View, Text, StyleSheet, ScrollView, Pressable, TextInput,
  ActivityIndicator, KeyboardAvoidingView, Platform,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { LinearGradient } from "expo-linear-gradient";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";

type Plan = { id: string; name: string; tagline: string; price: number; period: string; popular: boolean; features: string[] };

export default function AziendeScreen() {
  const router = useRouter();
  const { lang, apiFetch } = useAuth();
  const [plans, setPlans] = useState<Plan[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedPlan, setSelectedPlan] = useState<string>("premium");
  const [company, setCompany] = useState("");
  const [contact, setContact] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  useEffect(() => {
    (async () => {
      const r = await apiFetch("/api/plans");
      if (r.ok) setPlans(await r.json());
      setLoading(false);
    })();
  }, [apiFetch]);

  const send = async () => {
    if (!company || !contact || !email) { setMsg({ ok: false, text: lang === "en" ? "Fill company, contact, email" : lang === "de" ? "Firma, Kontakt, E-Mail ausfüllen" : "Compila azienda, referente, email" }); return; }
    setSending(true); setMsg(null);
    const r = await apiFetch("/api/partner-leads", { method: "POST", body: JSON.stringify({ company_name: company, contact_name: contact, email, phone, plan: selectedPlan, message }) });
    setSending(false);
    if (r.ok) {
      setMsg({ ok: true, text: t(lang, "lead_ok") });
      setCompany(""); setContact(""); setEmail(""); setPhone(""); setMessage("");
    } else {
      const e = await r.json().catch(() => ({}));
      setMsg({ ok: false, text: (e.detail && typeof e.detail === "string") ? e.detail : "Errore" });
    }
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="aziende-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="aziende-back"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>{t(lang, "for_business")}</Text>
        <View style={{ width: 40 }} />
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <ScrollView contentContainerStyle={{ paddingBottom: 60 }} keyboardShouldPersistTaps="handled">
          <LinearGradient colors={[colors.brandPrimary, "#B8412F"]} style={styles.hero}>
            <Ionicons name="business-outline" size={26} color="#fff" />
            <Text style={styles.heroTitle}>{t(lang, "business_title")}</Text>
            <Text style={styles.heroSub}>{t(lang, "business_sub")}</Text>
          </LinearGradient>

          {loading ? (
            <View style={{ paddingVertical: spacing.xxl }}><ActivityIndicator color={colors.brandPrimary} /></View>
          ) : (
            <>
              <Text style={styles.sectionTitle}>{t(lang, "choose_plan")}</Text>
              <View style={{ paddingHorizontal: spacing.lg, gap: spacing.md }}>
                {plans.map((p) => {
                  const active = selectedPlan === p.id;
                  return (
                    <Pressable key={p.id} onPress={() => setSelectedPlan(p.id)} style={[styles.planCard, active && styles.planCardActive, p.popular && styles.planPopularBorder]} testID={`plan-${p.id}`}>
                      {p.popular && <View style={styles.popularBadge}><Text style={styles.popularText}>{t(lang, "most_popular")}</Text></View>}
                      <View style={styles.planHead}>
                        <View style={{ flex: 1 }}>
                          <Text style={styles.planName}>{p.name}</Text>
                          <Text style={styles.planTagline}>{p.tagline}</Text>
                        </View>
                        <Ionicons name={active ? "radio-button-on" : "radio-button-off"} size={22} color={active ? colors.brandPrimary : colors.muted} />
                      </View>
                      <View style={styles.priceRow}>
                        <Text style={styles.price}>€{p.price}</Text>
                        <Text style={styles.period}>{t(lang, "per_month")}</Text>
                      </View>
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

              <Text style={styles.sectionTitle}>{t(lang, "become_partner")}</Text>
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
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  iconBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  title: { fontFamily: font(500), fontSize: 18, color: colors.onSurface },
  hero: { margin: spacing.lg, borderRadius: radius.lg, padding: spacing.lg, gap: spacing.sm, alignItems: "flex-start" },
  heroTitle: { fontFamily: font(500), fontSize: 22, color: "#fff" },
  heroSub: { fontFamily: font(400), fontSize: 14, color: "#fff", opacity: 0.9 },
  sectionTitle: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1, marginHorizontal: spacing.lg, marginTop: spacing.lg, marginBottom: spacing.md },
  planCard: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.lg },
  planCardActive: { borderColor: colors.brandPrimary, borderWidth: 2 },
  planPopularBorder: {},
  popularBadge: { position: "absolute", top: -1, right: spacing.lg, backgroundColor: colors.warning, paddingHorizontal: spacing.md, paddingVertical: 4, borderBottomLeftRadius: radius.md, borderBottomRightRadius: radius.md },
  popularText: { fontFamily: font(500), fontSize: 10, color: colors.onWarning, textTransform: "uppercase", letterSpacing: 0.5 },
  planHead: { flexDirection: "row", alignItems: "flex-start", gap: spacing.md, marginTop: spacing.sm },
  planName: { fontFamily: font(500), fontSize: 18, color: colors.onSurface },
  planTagline: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  priceRow: { flexDirection: "row", alignItems: "flex-end", gap: 4, marginTop: spacing.md },
  price: { fontFamily: font(500), fontSize: 30, color: colors.brandPrimary },
  period: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary, marginBottom: 5 },
  features: { gap: spacing.sm, marginTop: spacing.md },
  featureRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  featureText: { fontFamily: font(400), fontSize: 13, color: colors.onSurface, flex: 1 },
  input: { backgroundColor: colors.surfaceSecondary, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 12, fontFamily: font(400), fontSize: 15, color: colors.onSurface },
  toast: { padding: spacing.md, borderRadius: radius.md },
  toastText: { color: "#fff", fontFamily: font(500), fontSize: 13, textAlign: "center" },
  sendBtn: { backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 14, alignItems: "center", marginTop: spacing.sm },
  sendText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 15 },
});
