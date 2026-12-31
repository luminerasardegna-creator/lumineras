import React, { useCallback, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, Alert, Linking, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useFocusEffect, useRouter, type Href } from "expo-router";
import { colors, spacing, radius, font, INK, titleFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";

type Report = { id: string; what: string; why: string; note: string; text: string; page: string; email: string | null; created_at: string; still_there: boolean };

export default function AdminReportsScreen() {
  const router = useRouter();
  const { user, apiFetch } = useAuth();
  const [rows, setRows] = useState<Report[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<{ text: string; emails: string[] } | null>(null);
  const isAdmin = user?.role === "admin";

  const load = useCallback(async () => {
    setFailed(false);
    try {
      const r = await apiFetch("/api/admin/reports");
      if (r.ok) setRows(await r.json()); else setFailed(true);
    } catch { setFailed(true); }
  }, [apiFetch]);
  useFocusEffect(useCallback(() => { if (isAdmin) load(); }, [isAdmin, load]));

  const decide = async (r: Report, remove: boolean) => {
    if (remove) {
      const q = "Lo rimuovo? Chi l'ha pubblicato e chi l'ha segnalato riceveranno una notifica.";
      const sure = Platform.OS === "web" ? window.confirm(q)
        : await new Promise<boolean>((res) => Alert.alert("Rimuovi", q, [
          { text: "Annulla", style: "cancel", onPress: () => res(false) },
          { text: "Rimuovi", style: "destructive", onPress: () => res(true) },
        ], { onDismiss: () => res(false) }));
      if (!sure) return;
    }
    setBusy(true);
    try {
      const x = await apiFetch(`/api/admin/reports/${r.id}/decide`, { method: "POST", body: JSON.stringify({ remove }) });
      if (x.ok) setDone({ text: remove ? "Rimosso. Le persone iscritte sono state avvisate." : "Lasciato online. Chi l'ha segnalato è stato avvisato.", emails: (await x.json()).emails });
      else setDone({ text: "Operazione non riuscita, riprova.", emails: [] });
    } catch { setDone({ text: "Errore di rete, riprova.", emails: [] }); }
    setBusy(false);
    load();
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-reports-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/admin"))} style={styles.iconBtn} accessibilityLabel="Indietro"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>Segnalazioni</Text>
      </View>
      <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.md, paddingBottom: 60 }}>
        {done && (
          <View style={styles.card}>
            <Text style={styles.message}>{done.text}</Text>
            {done.emails.map((m) => <Pressable key={m} onPress={() => Linking.openURL(`mailto:${m}`)} style={styles.btn}><Ionicons name="mail-outline" size={16} color={colors.onBrandTertiary} /><Text style={styles.btnText}>Rispondi a {m}</Text></Pressable>)}
          </View>
        )}
        {!isAdmin ? <Text style={styles.text}>Pagina riservata agli amministratori.</Text>
          : failed ? <Pressable onPress={load}><Text style={styles.text}>Non riesco a caricare le segnalazioni. Tocca per riprovare.</Text></Pressable>
          : !rows ? <ActivityIndicator color={colors.brandPrimary} />
          : rows.length === 0 ? <Text style={styles.text}>Nessuna segnalazione da controllare.</Text>
          : rows.map((r) => (
            <View key={r.id} style={styles.card} testID={`report-${r.id}`}>
              <Text style={styles.text}>{r.what} · {new Date(r.created_at).toLocaleString("it-IT", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}</Text>
              <Text style={styles.name}>{r.text}</Text>
              <Text style={styles.message}>Motivo: {r.why}{r.note ? `. ${r.note}` : ""}</Text>
              {!r.still_there && <Text style={styles.text}>Non è più online.</Text>}
              <View style={styles.actions}>
                {r.still_there && <Pressable onPress={() => router.push(r.page as Href)} style={styles.btn}><Ionicons name="eye-outline" size={16} color={colors.onBrandTertiary} /><Text style={styles.btnText}>Apri</Text></Pressable>}
                <Pressable onPress={() => decide(r, true)} disabled={busy} style={[styles.btn, styles.danger]} testID="report-remove"><Ionicons name="trash-outline" size={16} color={colors.error} /><Text style={[styles.btnText, { color: colors.error }]}>Rimuovi</Text></Pressable>
                <Pressable onPress={() => decide(r, false)} disabled={busy} style={styles.btn} testID="report-keep"><Ionicons name="checkmark" size={16} color={colors.onBrandTertiary} /><Text style={styles.btnText}>Va bene così</Text></Pressable>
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
  name: { fontFamily: font(600), fontSize: 17, color: colors.onSurface },
  text: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
  message: { fontFamily: font(400), fontSize: 14, lineHeight: 21, color: colors.onSurfaceTertiary },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm, marginTop: spacing.sm },
  btn: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, borderRadius: radius.pill, backgroundColor: colors.brandTertiary, paddingHorizontal: spacing.md },
  btnText: { fontFamily: font(500), fontSize: 14, color: colors.onBrandTertiary },
  danger: { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.error },
});
