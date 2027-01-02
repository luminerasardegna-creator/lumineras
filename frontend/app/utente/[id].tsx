import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, Alert, Platform, ScrollView, Pressable, ActivityIndicator } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useLocalSearchParams, useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, BRAND_GREEN, TITLE, LIME } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t } from "@/src/i18n";
import { Avatar, interestLabel, isPhoto } from "@/src/avatars";

const REASONS = ["inappropriate", "not_theirs", "text", "other"] as const;

/** Community card of a person (from Sa Mesa): avatar, shown name, a few words, interests. */
export default function UserCard() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { lang, apiFetch, user, loading: checking } = useAuth();
  const [p, setP] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (checking) return;   // the login is still being read
    if (!user) { router.replace("/auth"); return; }
    (async () => {
      try {
        const r = await apiFetch(`/api/users/${id}/public`);
        if (r.ok) setP(await r.json());
      } catch { /* not found */ }
      setLoading(false);
    })();
  }, [id, user, checking, apiFetch, router]);

  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const hasPhoto = isPhoto(p?.avatar);
  const isAdmin = user?.role === "admin";
  const reports: string[] = p?.reports || [];

  const send = async (path: string, init: any) => {
    setBusy(true); setNote(null);
    let ok = false;
    try { ok = (await apiFetch(path, init)).ok; } catch { /* shown below */ }
    setBusy(false);
    if (!ok) setNote(t(lang, "report_fail"));
    return ok;
  };
  const report = async (reason: string) => {
    if (await send(`/api/users/${id}/report`, { method: "POST", body: JSON.stringify({ reason }) })) {
      setAsking(false); setNote(t(lang, "report_ok"));
    }
  };
  const remove = async (part: "photo" | "bio" | "name", what: string) => {
    const q = `${what}? La persona riceverà una notifica.`;
    const sure = Platform.OS === "web" ? window.confirm(q)
      : await new Promise<boolean>((res) => Alert.alert(what, q, [
        { text: "Annulla", style: "cancel", onPress: () => res(false) },
        { text: "Conferma", style: "destructive", onPress: () => res(true) },
      ], { onDismiss: () => res(false) }));
    if (!sure || !(await send(`/api/admin/users/${id}/profile/${part}`, { method: "DELETE" }))) return;
    setNote("Fatto. La persona è stata avvisata.");
    try {
      const r = await apiFetch(`/api/users/${id}/public`);
      if (r.ok) setP(await r.json());
    } catch { /* the old card stays until reopened */ }
  };
  const dismiss = async () => {
    if (await send(`/api/admin/users/${id}/reports`, { method: "DELETE" })) {
      setP({ ...p, reports: [] }); setNote("Segnalazioni chiuse, il profilo resta com'è.");
    }
  };
  const removeBtn = (part: "photo" | "bio" | "name", what: string) => (
    <Pressable onPress={() => remove(part, what)} disabled={busy} style={[styles.boxBtn, { borderColor: colors.error }, busy && { opacity: 0.6 }]} testID={`admin-remove-${part}`}>
      <Text style={[styles.boxBtnText, { color: colors.error }]}>{what}</Text>
    </Pressable>
  );

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="user-card">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn}>
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
      </View>
      {loading ? <ActivityIndicator style={{ marginTop: 60 }} color={BRAND_GREEN} /> : !p ? (
        <Text style={styles.bio}>—</Text>
      ) : (
        <ScrollView contentContainerStyle={styles.scroll}>
          <View style={styles.card}>
            <Avatar avatar={p.avatar} name={p.name} size={96} />
            <Text style={styles.name}>{p.name}</Text>
            {p.tables > 0 && <Text style={styles.meta}>{t(lang, "prof_tables")}: {p.tables}</Text>}
            {p.bio ? <Text style={styles.bio}>{p.bio}</Text> : null}
            {p.interests?.length > 0 && (
              <View style={styles.chips}>
                {p.interests.map((k: string) => (
                  <View key={k} style={styles.chip}><Text style={styles.chipText}>{interestLabel(k, lang)}</Text></View>
                ))}
              </View>
            )}
          </View>
          {user?.id === id && (
            <Pressable onPress={() => router.push("/profilo-modifica")} style={styles.editBtn}>
              <Text style={styles.editText}>{t(lang, "prof_edit")}</Text>
            </Pressable>
          )}
          {user?.id !== id && !isAdmin && (asking ? (
            <View style={styles.box}>
              <Text style={styles.boxTitle}>{t(lang, "report_why")}</Text>
              {REASONS.filter((r) => hasPhoto || r === "text" || r === "other").map((r) => (
                <Pressable key={r} onPress={() => report(r)} disabled={busy} style={[styles.boxBtn, busy && { opacity: 0.6 }]} testID={`report-${r}`}>
                  <Text style={styles.boxBtnText}>{t(lang, `report_${r}`)}</Text>
                </Pressable>
              ))}
              <Pressable onPress={() => setAsking(false)} style={styles.reportBtn}><Text style={styles.reportText}>{t(lang, "report_cancel")}</Text></Pressable>
            </View>
          ) : (
            <Pressable onPress={() => { setNote(null); setAsking(true); }} style={styles.reportBtn} testID="report-profile">
              <Ionicons name="flag-outline" size={16} color={colors.onSurfaceTertiary} />
              <Text style={styles.reportText}>{t(lang, "report_profile")}</Text>
            </Pressable>
          ))}
          {user?.id !== id && isAdmin && (
            <View style={styles.box} testID="profile-moderation">
              <Text style={styles.boxTitle}>Moderazione profilo</Text>
              <Text style={styles.reportText}>
                {reports.length ? `Segnalazioni: ${reports.length} (${[...new Set(reports)].map((r) => t(lang, `report_${r}`)).join(", ")})` : "Nessuna segnalazione aperta."}
              </Text>
              {hasPhoto && removeBtn("photo", "Rimuovi foto")}
              {!!p.bio && removeBtn("bio", "Rimuovi descrizione")}
              {removeBtn("name", "Cambia nome")}
              {reports.length > 0 && (
                <Pressable onPress={dismiss} disabled={busy} style={[styles.boxBtn, busy && { opacity: 0.6 }]} testID="admin-dismiss-reports">
                  <Text style={styles.boxBtnText}>Il profilo va bene, chiudi</Text>
                </Pressable>
              )}
            </View>
          )}
          {note && <Text style={styles.bio} testID="report-note">{note}</Text>}
        </ScrollView>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", paddingHorizontal: spacing.lg, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  iconBtn: { width: 44, height: 44, borderRadius: radius.pill, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  scroll: { padding: spacing.lg, width: "100%", maxWidth: 760, alignSelf: "center" },
  card: { alignItems: "center", gap: spacing.sm, borderWidth: 1, borderColor: "#1F5697", borderRadius: radius.lg, padding: spacing.xl },
  name: { fontFamily: titleFont(700), fontSize: 19, color: TITLE, marginTop: spacing.sm },
  meta: { fontFamily: font(500), fontSize: 13, color: BRAND_GREEN },
  bio: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: spacing.sm },
  chips: { flexDirection: "row", flexWrap: "wrap", justifyContent: "center", gap: 8, marginTop: spacing.md },
  chip: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: radius.pill, backgroundColor: BRAND_GREEN + "22" },
  chipText: { fontFamily: font(500), fontSize: 13, color: BRAND_GREEN },
  reportBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, marginTop: spacing.md, paddingVertical: 12 },
  reportText: { fontFamily: font(500), fontSize: 13, color: colors.onSurfaceTertiary },
  box: { marginTop: spacing.lg, gap: spacing.sm, borderWidth: 1, borderColor: colors.border, borderRadius: radius.lg, padding: spacing.lg },
  boxTitle: { fontFamily: font(600), fontSize: 15, color: TITLE },
  boxBtn: { alignItems: "center", paddingVertical: 12, borderRadius: radius.pill, borderWidth: 1, borderColor: BRAND_GREEN },
  boxBtnText: { fontFamily: font(500), fontSize: 14, color: BRAND_GREEN },
  editBtn: { marginTop: spacing.lg, alignItems: "center", paddingVertical: 12, borderRadius: radius.pill, borderWidth: 1, borderColor: BRAND_GREEN },
  editText: { fontFamily: font(600), fontSize: 14, color: BRAND_GREEN },
});
