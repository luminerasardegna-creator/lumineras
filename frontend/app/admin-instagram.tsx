import React, { useCallback, useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, ActivityIndicator, Linking } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useFocusEffect, useRouter } from "expo-router";
import { colors, spacing, radius, font, INK, titleFont, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";

type Profile = { username: string; state: string; posts: number; read: number; events: number; note: string };
type Found = {
  post: string; n: number; link: string | null; username: string; title: string; date: string; time: string | null; place: string; town: string;
  price: number | null; is_free: boolean; status: string; doubts: string[]; twin: { title: string; wrong: string[] } | null; verdict: boolean | null;
};
type Report = {
  ready: boolean; running: boolean; error: string | null; days_left: number | null; profiles: Profile[]; events: Found[];
  outcome: { readable: number; profiles: number; found: number; checked: number; right: number; step: string };
};

const STATES: Record<string, string> = {
  ok: "leggibile", waiting: "da leggere", unreadable: "non leggibile", access: "Meta non dà il permesso", limit: "limite di Meta raggiunto", token: "token non valido",
};
const STEPS: Record<string, string> = {
  not_finished: "La prova non è ancora completa.",
  stop_profiles: "Meno di 3 profili leggibili: la fase 2 non parte.",
  more_venues: "Meno di 10 eventi: servono altri locali nella prova.",
  to_check: "Confronta con le locandine gli eventi senza risposta.",
  go: "Prova superata: si può passare alla fase 2.",
  stop_quality: "Meno di 9 eventi giusti su 10: la fase 2 non parte.",
};
const day = (d: string) => new Date(`${d}T12:00:00`).toLocaleDateString("it-IT", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

export default function AdminInstagramScreen() {
  const router = useRouter();
  const { user, apiFetch } = useAuth();
  const [data, setData] = useState<Report | null>(null);
  const [message, setMessage] = useState("");
  const isAdmin = user?.role === "admin";

  const load = useCallback(async () => {
    try {
      const r = await apiFetch("/api/admin/instagram/trial");
      if (r.ok) { setData(await r.json()); setMessage(""); } else setMessage("Non riesco a caricare la prova. Tocca per riprovare.");
    } catch { setMessage("Errore di rete. Tocca per riprovare."); }
  }, [apiFetch]);
  useFocusEffect(useCallback(() => { if (isAdmin) load(); }, [isAdmin, load]));
  const running = !!data?.running;
  useEffect(() => {
    if (!running) return;
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [running, load]);

  const send = async (path: string, body?: object) => {
    try {
      const r = await apiFetch(path, { method: "POST", body: body ? JSON.stringify(body) : undefined });
      if (r.ok) await load(); else setMessage("Operazione non riuscita. Tocca per ricaricare.");
    } catch { setMessage("Errore di rete. Tocca per riprovare."); }
  };
  const answer = (e: Found, right: boolean) => send("/api/admin/instagram/trial/verdict", { post: e.post, n: e.n, title: e.title, right });

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-instagram-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/admin"))} style={styles.iconBtn} accessibilityLabel="Indietro"><Ionicons name="chevron-back" size={22} color={colors.onSurface} /></Pressable>
        <Text style={styles.title}>Prova Instagram</Text>
      </View>
      <ScrollView contentContainerStyle={{ padding: spacing.lg, gap: spacing.md, paddingBottom: 60 }}>
        {!!message && <Pressable onPress={load}><Text style={[styles.text, { color: colors.error }]}>{message}</Text></Pressable>}
        {!isAdmin ? <Text style={styles.text}>Pagina riservata agli amministratori.</Text>
          : !data ? (!message && <ActivityIndicator color={colors.brandPrimary} />)
          : (
            <>
              <View style={styles.card}>
                <Text style={styles.name}>{STEPS[data.outcome.step]}</Text>
                <Text style={styles.text}>{data.outcome.readable} profili leggibili su {data.profiles.length} · {data.outcome.found} eventi trovati · {data.outcome.right} giusti su {data.outcome.checked} controllati</Text>
                <Text style={styles.text}>Gli eventi della prova non vanno su Lumi.</Text>
                {!!data.error && <Text style={[styles.text, { color: colors.error }]}>{data.error}</Text>}
                {data.days_left !== null && <Text style={styles.text}>Il token scade tra {data.days_left} giorni.</Text>}
                {!data.ready ? <Text style={styles.text}>Manca il token: va inserito su Render come INSTAGRAM_TOKEN.</Text>
                  : running ? <View style={styles.actions}><ActivityIndicator color={colors.brandPrimary} /><Text style={styles.text}>Sto leggendo i profili…</Text></View>
                  : <View style={styles.actions}><Pressable onPress={() => send("/api/admin/instagram/trial")} style={styles.btn} testID="instagram-start"><Ionicons name="play" size={16} color={colors.onBrandTertiary} /><Text style={styles.btnText}>Avvia la prova</Text></Pressable></View>}
              </View>
              <View style={styles.card}>
                {data.profiles.map((p) => (
                  <View key={p.username} style={{ paddingVertical: 4 }}>
                    <Text style={styles.strong}>@{p.username}: {STATES[p.state] ?? p.state}</Text>
                    {p.state === "ok" && <Text style={styles.text}>{p.posts} post recenti, {p.read} letti dall&apos;AI, {p.events} eventi</Text>}
                    {!!p.note && <Text style={styles.text}>{p.note}</Text>}
                  </View>
                ))}
              </View>
              {data.events.map((e) => (
                <View key={`${e.post}-${e.n}`} style={styles.card} testID="instagram-event">
                  <Text style={styles.name}>{e.title}</Text>
                  <Text style={styles.message}>{day(e.date)}, {e.time ? `ore ${e.time}` : "ora non indicata"}</Text>
                  <Text style={styles.message}>{e.place}, {e.town}{e.is_free ? " · gratis" : e.price ? ` · ${e.price} €` : ""}</Text>
                  {e.status !== "ok" && <Text style={styles.strong}>{e.status === "cancelled" ? "Annullato" : "Data cambiata"}</Text>}
                  {e.doubts.length > 0 && <Text style={styles.text}>Dubbi: {e.doubts.join(", ")}</Text>}
                  {!!e.twin && <Text style={styles.text}>{e.twin.wrong.length ? `Diverso dalla scheda già su Lumi: ${e.twin.wrong.join(", ")}` : "Uguale alla scheda già su Lumi"}</Text>}
                  <View style={styles.actions}>
                    {!!e.link && <Pressable onPress={() => Linking.openURL(e.link!)} style={styles.btn}><Ionicons name="logo-instagram" size={16} color={colors.onBrandTertiary} /><Text style={styles.btnText}>Apri il post</Text></Pressable>}
                    <Pressable onPress={() => answer(e, true)} style={[styles.btn, e.verdict !== true && styles.off]} accessibilityState={{ selected: e.verdict === true }}><Ionicons name="checkmark" size={16} color={colors.onBrandTertiary} /><Text style={styles.btnText}>Giusto</Text></Pressable>
                    <Pressable onPress={() => answer(e, false)} style={[styles.btn, e.verdict !== false && styles.off]} accessibilityState={{ selected: e.verdict === false }}><Ionicons name="close" size={16} color={colors.error} /><Text style={[styles.btnText, { color: colors.error }]}>Sbagliato</Text></Pressable>
                  </View>
                </View>
              ))}
            </>
          )}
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
  strong: { fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  text: { fontFamily: font(400), fontSize: 14, color: colors.onSurfaceTertiary },
  message: { fontFamily: font(400), fontSize: 14, lineHeight: 21, color: colors.onSurface },
  actions: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: spacing.sm, marginTop: spacing.sm },
  btn: { flexDirection: "row", alignItems: "center", gap: 6, minHeight: 44, borderRadius: radius.pill, backgroundColor: colors.brandTertiary, borderWidth: 1, borderColor: colors.border, paddingHorizontal: spacing.md },
  off: { backgroundColor: colors.surface },
  btnText: { fontFamily: font(500), fontSize: 14, color: colors.onBrandTertiary },
});
