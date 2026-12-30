import React, { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, Linking } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useFocusEffect, useRouter } from "expo-router";
import { colors, spacing, radius, font, INK, titleFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";

type Lead = { id: string; company_name: string; contact_name: string; email: string; phone: string; plan: string; message: string; created_at: string };
const PLAN: Record<string, string> = { evidenza: "Evento in evidenza", pacchetto3: "Pacchetto 3 eventi", partner: "Scheda partner", base: "Vetrina Base", premium: "Vetrina Premium", partnership: "Partnership Completa" };

export default function AdminLeadsScreen() {
  const router = useRouter();
  const { user, apiFetch } = useAuth();
  const [leads, setLeads] = useState<Lead[] | null>(null);
  const [failed, setFailed] = useState(false);
  const isAdmin = user?.role === "admin";

  const load = useCallback(async () => {
    setFailed(false);
    try {
      const r = await apiFetch("/api/admin/partner-leads");
      if (r.ok) setLeads(await r.json()); else setFailed(true);
    } catch { setFailed(true); }
  }, [apiFetch]);
  useFocusEffect(useCallback(() => { if (isAdmin) load(); }, [isAdmin, load]));

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-leads-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/admin"))} style={styles.iconBtn} accessibilityLabel="Indietro"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>Richieste dalle aziende</Text>
        <View style={{ width: 40 }} />
      </View>
      <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.md, paddingBottom: 60 }}>
        {!isAdmin ? <Text style={styles.text}>Pagina riservata agli amministratori.</Text>
          : failed ? <Pressable onPress={load}><Text style={styles.text}>Non riesco a caricare le richieste. Tocca per riprovare.</Text></Pressable>
          : !leads ? <ActivityIndicator color={colors.brandPrimary} />
          : leads.length === 0 ? <Text style={styles.text}>Ancora nessuna richiesta.</Text>
          : leads.map((l) => (
            <View key={l.id} style={styles.card} testID={`lead-${l.id}`}>
              <Text style={styles.company}>{l.company_name}</Text>
              <Text style={styles.text}>{l.contact_name} · {new Date(l.created_at).toLocaleString("it-IT", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}</Text>
              <Text style={styles.text}>Interesse: {PLAN[l.plan] || "non indicato"}</Text>
              {l.message ? <Text style={styles.message}>{l.message}</Text> : null}
              <View style={styles.actions}>
                <Pressable onPress={() => Linking.openURL(`mailto:${l.email}`)} style={styles.btn}><Ionicons name="mail-outline" size={16} color={colors.onBrandTertiary} /><Text style={styles.btnText}>{l.email}</Text></Pressable>
                {l.phone ? <Pressable onPress={() => Linking.openURL(`tel:${l.phone.replace(/[^+\d]/g, "")}`)} style={styles.btn}><Ionicons name="call-outline" size={16} color={colors.onBrandTertiary} /><Text style={styles.btnText}>{l.phone}</Text></Pressable> : null}
              </View>
            </View>
          ))}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: 10, paddingBottom: 10, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  title: { flex: 1, fontFamily: titleFont(700), fontSize: 23, lineHeight: 26, color: INK },
  card: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.lg, gap: spacing.xs },
  company: { fontFamily: font(600), fontSize: 17, color: colors.onSurface },
  text: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
  message: { fontFamily: font(400), fontSize: 14, lineHeight: 21, color: colors.onSurfaceTertiary, marginTop: spacing.sm },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm, marginTop: spacing.sm },
  btn: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, borderRadius: radius.pill, backgroundColor: colors.brandTertiary, paddingHorizontal: spacing.md },
  btnText: { fontFamily: font(500), fontSize: 14, color: colors.onBrandTertiary },
});
