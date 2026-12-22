import React, { useEffect, useState, useCallback } from "react";
import { View, Text, StyleSheet, FlatList, Pressable, ActivityIndicator, RefreshControl, TextInput, KeyboardAvoidingView, Platform, Linking } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import * as DocumentPicker from "expo-document-picker";
import { pickFromGallery } from "@/src/image-picker";
import { colors, spacing, radius, font, moodColor } from "@/src/theme";
import { useAuth } from "@/src/auth";
import { t, localizedTitle, Lang } from "@/src/i18n";

const API = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function AdminScreen() {
  const router = useRouter();
  const { user, lang, apiFetch, token } = useAuth();
  const [events, setEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [importText, setImportText] = useState("");
  const [importing, setImporting] = useState(false);
  const [importMsg, setImportMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [drafts, setDrafts] = useState<any[]>([]);
  const [selectedDrafts, setSelectedDrafts] = useState<Record<number, boolean>>({});
  const [confirming, setConfirming] = useState(false);
  const [siteStatus, setSiteStatus] = useState<any>(null);
  const [siteImporting, setSiteImporting] = useState(false);
  const [icalText, setIcalText] = useState("");
  const [icalImporting, setIcalImporting] = useState(false);
  const [icalMsg, setIcalMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [contest, setContest] = useState<any>(null);
  const [contestSaving, setContestSaving] = useState(false);
  const [contestMsg, setContestMsg] = useState<string | null>(null);
  const [customSources, setCustomSources] = useState<any[]>([]);
  const [srcName, setSrcName] = useState("");
  const [srcUrl, setSrcUrl] = useState("");
  const [srcAdding, setSrcAdding] = useState(false);
  const [srcMsg, setSrcMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [posterLoading, setPosterLoading] = useState(false);
  const [posterMsg, setPosterMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [approvingAll, setApprovingAll] = useState(false);
  const [noLink, setNoLink] = useState<any[]>([]);
  const [noLinkChecking, setNoLinkChecking] = useState(false);
  const [noLinkDeletingAll, setNoLinkDeletingAll] = useState(false);
  const [noLinkMsg, setNoLinkMsg] = useState<string | null>(null);
  const [brokenCheck, setBrokenCheck] = useState<any>(null);

  const loadNoLink = useCallback(async (showMsg = false) => {
    setNoLinkChecking(true);
    try {
      const r = await apiFetch("/api/admin/events/no-link");
      if (r.ok) {
        const d = await r.json();
        setNoLink(d.events || []);
        setBrokenCheck(d.broken_check || null);
        if (showMsg) setNoLinkMsg(d.flagged_now > 0 ? `✓ Controllo eseguito: ${d.flagged_now} nuovi eventi senza link spostati qui` : "✓ Controllo eseguito: nessun nuovo evento senza link");
        return d;
      }
    } catch { /* silent */ }
    finally { setNoLinkChecking(false); }
    return null;
  }, [apiFetch]);

  const runBrokenCheck = async () => {
    setNoLinkMsg(null);
    try {
      const r = await apiFetch("/api/admin/events/no-link/check-broken", { method: "POST" });
      if (!r.ok) return;
      setBrokenCheck((p: any) => ({ ...(p || {}), running: true, checked: 0, total: 0 }));
      let tries = 0;
      const poll = async () => {
        const d = await loadNoLink();
        if (d?.broken_check?.running && tries < 80) { tries += 1; setTimeout(poll, 3000); }
        else if (d?.broken_check) {
          setNoLinkMsg(d.broken_check.flagged > 0
            ? `✓ Verifica completata: ${d.broken_check.flagged} eventi con link rotto spostati qui (${d.broken_check.total} link controllati)`
            : `✓ Verifica completata: tutti i ${d.broken_check.total} link rispondono`);
        }
      };
      setTimeout(poll, 3000);
    } catch { /* silent */ }
  };

  const deleteAllNoLink = async () => {
    setNoLinkDeletingAll(true);
    setNoLinkMsg(null);
    try {
      const r = await apiFetch("/api/admin/events/no-link", { method: "DELETE" });
      if (r.ok) {
        const d = await r.json();
        setNoLink([]);
        setNoLinkMsg(`✓ Eliminati ${d.deleted} eventi senza link`);
      }
    } catch { /* silent */ }
    finally { setNoLinkDeletingAll(false); }
  };

  const deleteNoLinkOne = async (id: string) => {
    const r = await apiFetch(`/api/admin/events/${id}`, { method: "DELETE" });
    if (r.ok) setNoLink((prev) => prev.filter((e) => e.id !== id));
  };

  const restoreNoLink = async (id: string) => {
    const r = await apiFetch(`/api/admin/events/${id}/moderate`, { method: "POST", body: JSON.stringify({ action: "approve" }) });
    if (r.ok) setNoLink((prev) => prev.filter((e) => e.id !== id));
  };

  const loadSources = useCallback(async () => {
    const r = await apiFetch("/api/admin/import-sources");
    if (r.ok) { const d = await r.json(); setCustomSources(d.custom || []); }
  }, [apiFetch]);

  const addSource = async () => {
    if (srcName.trim().length < 2 || srcUrl.trim().length < 8) return;
    setSrcAdding(true);
    setSrcMsg(null);
    try {
      const r = await apiFetch("/api/admin/import-sources", {
        method: "POST",
        body: JSON.stringify({ name: srcName.trim(), url: srcUrl.trim() }),
      });
      if (r.ok) {
        setSrcName(""); setSrcUrl("");
        setSrcMsg({ ok: true, text: "✓ Sito aggiunto: verrà scansionato ad ogni import" });
        await loadSources();
      } else {
        const err = await r.json().catch(() => ({}));
        setSrcMsg({ ok: false, text: err.detail || "Errore aggiunta sito" });
      }
    } catch { setSrcMsg({ ok: false, text: "Errore di rete" }); }
    finally { setSrcAdding(false); }
  };

  const removeSource = async (id: string) => {
    const r = await apiFetch(`/api/admin/import-sources/${id}`, { method: "DELETE" });
    if (r.ok) setCustomSources((prev) => prev.filter((s) => s.id !== id));
  };

  const uploadPoster = async () => {
    setPosterMsg(null);
    const picked = await pickFromGallery();
    if (!picked.uri) return;
    setPosterLoading(true);
    try {
      const form = new FormData();
      const name = `poster_${Date.now()}.jpg`;
      if (Platform.OS === "web") {
        const blob = await (await fetch(picked.uri)).blob();
        form.append("file", blob, name);
      } else {
        form.append("file", { uri: picked.uri, name, type: "image/jpeg" } as any);
      }
      const r = await fetch(`${API}/api/admin/import-poster`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: form,
      });
      if (r.ok) {
        const data = await r.json();
        const newDrafts = (data.drafts || []).map((d: any) => ({
          ...d,
          image_url: d.image_url && !String(d.image_url).startsWith("http") ? `${API}${d.image_url}` : d.image_url,
        }));
        if (newDrafts.length === 0) { setPosterMsg({ ok: false, text: "Nessun evento riconosciuto nella locandina" }); return; }
        setDrafts((prev) => {
          const merged = [...prev, ...newDrafts];
          const sel: Record<number, boolean> = {};
          merged.forEach((d: any, i: number) => { sel[i] = !d.duplicate_of; });
          setSelectedDrafts(sel);
          return merged;
        });
        setPosterMsg({ ok: true, text: `✓ ${newDrafts.length} evento/i letti dalla locandina: controlla l'anteprima e conferma` });
      } else {
        const err = await r.json().catch(() => ({}));
        setPosterMsg({ ok: false, text: err.detail || "Errore lettura locandina" });
      }
    } catch { setPosterMsg({ ok: false, text: "Errore di rete" }); }
    finally { setPosterLoading(false); }
  };

  const approveAll = async () => {
    setApprovingAll(true);
    try {
      const r = await apiFetch("/api/admin/events/approve-all", { method: "POST" });
      if (r.ok) await load();
    } catch { /* silent */ }
    finally { setApprovingAll(false); }
  };

  const loadContest = useCallback(async () => {
    const r = await apiFetch("/api/contest");
    if (r.ok) setContest(await r.json());
  }, [apiFetch]);

  const saveContest = async () => {
    if (!contest) return;
    setContestSaving(true);
    setContestMsg(null);
    const r = await apiFetch("/api/contest", {
      method: "PUT",
      body: JSON.stringify({
        instagram_handle: contest.instagram_handle || "@lumi",
        prize: contest.prize || "",
        winner_name: contest.winner_name || "",
        winner_photo: contest.winner_photo || "",
        winner_week: contest.winner_week || "",
      }),
    });
    if (r.ok) { setContest(await r.json()); setContestMsg("✓ Contest aggiornato"); }
    else setContestMsg("Errore salvataggio");
    setContestSaving(false);
  };

  const loadSiteStatus = useCallback(async () => {
    const r = await apiFetch("/api/admin/import-sites/status");
    if (r.ok) setSiteStatus(await r.json());
  }, [apiFetch]);

  const runSiteImport = async () => {
    setSiteImporting(true);
    try {
      await apiFetch("/api/admin/import-sites/run", { method: "POST" });
      let tries = 0;
      const poll = async () => {
        const r = await apiFetch("/api/admin/import-sites/status");
        if (r.ok) {
          const s = await r.json();
          setSiteStatus(s);
          if (s.running && tries < 40) { tries += 1; setTimeout(poll, 5000); }
          else { setSiteImporting(false); await load(); }
        } else { setSiteImporting(false); }
      };
      setTimeout(poll, 4000);
    } catch { setSiteImporting(false); }
  };

  const load = useCallback(async () => {
    const r = await apiFetch("/api/admin/events/pending");
    if (r.ok) setEvents(await r.json());
    else setEvents([]);
    setLoading(false);
    setRefreshing(false);
  }, [apiFetch]);

  useEffect(() => { load(); loadSiteStatus(); loadContest(); loadSources(); loadNoLink(); }, [load, loadSiteStatus, loadContest, loadSources, loadNoLink]);

  const moderate = async (id: string, action: "approve" | "reject") => {
    const r = await apiFetch(`/api/admin/events/${id}/moderate`, { method: "POST", body: JSON.stringify({ action }) });
    if (r.ok) setEvents((prev) => prev.filter((e) => e.id !== id));
  };

  const runPreview = async () => {
    if (importText.trim().length < 5) return;
    setImporting(true);
    setImportMsg(null);
    setDrafts([]);
    try {
      const r = await apiFetch("/api/admin/import-social/preview", { method: "POST", body: JSON.stringify({ content: importText.trim() }) });
      if (r.ok) {
        const data = await r.json();
        const ds = data.drafts || [];
        setDrafts(ds);
        // pre-select all that are NOT duplicates
        const sel: Record<number, boolean> = {};
        ds.forEach((d: any, i: number) => { sel[i] = !d.duplicate_of; });
        setSelectedDrafts(sel);
        if (ds.length === 0) setImportMsg({ ok: false, text: "Nessun evento estratto" });
      } else {
        const err = await r.json().catch(() => ({}));
        setImportMsg({ ok: false, text: err.detail || "Errore estrazione" });
      }
    } catch {
      setImportMsg({ ok: false, text: "Errore di rete" });
    } finally {
      setImporting(false);
    }
  };

  const importIcal = async (contentArg?: string) => {
    const content = (contentArg ?? icalText).trim();
    if (content.length < 20 || !content.includes("BEGIN:VEVENT")) {
      setIcalMsg({ ok: false, text: "Incolla o carica un file .ics valido (deve contenere BEGIN:VEVENT)" });
      return;
    }
    setIcalImporting(true);
    setIcalMsg(null);
    try {
      const r = await apiFetch("/api/admin/import-ical", { method: "POST", body: JSON.stringify({ content, source_name: "Salude & Trigu" }) });
      if (r.ok) {
        const data = await r.json();
        setIcalText("");
        setIcalMsg({ ok: true, text: `✓ Importati ${data.created} eventi da ${data.source}` });
        await load();
      } else {
        const err = await r.json().catch(() => ({}));
        setIcalMsg({ ok: false, text: err.detail || "Errore import calendario" });
      }
    } catch {
      setIcalMsg({ ok: false, text: "Errore di rete" });
    } finally {
      setIcalImporting(false);
    }
  };

  const pickIcalFile = async () => {
    try {
      const res = await DocumentPicker.getDocumentAsync({ type: ["text/calendar", "application/octet-stream", "*/*"], copyToCacheDirectory: true });
      if (res.canceled || !res.assets?.[0]) return;
      const asset = res.assets[0];
      setIcalMsg(null);
      const text = await (await fetch(asset.uri)).text();
      if (!text.includes("BEGIN:VEVENT")) {
        setIcalMsg({ ok: false, text: `Il file "${asset.name}" non contiene eventi (.ics non valido)` });
        return;
      }
      setIcalText(text);
      await importIcal(text);
    } catch {
      setIcalMsg({ ok: false, text: "Impossibile leggere il file selezionato" });
    }
  };

  const confirmDrafts = async () => {
    const chosen = drafts.filter((_, i) => selectedDrafts[i]);
    if (chosen.length === 0) return;
    setConfirming(true);
    try {
      const r = await apiFetch("/api/admin/import-social/confirm", { method: "POST", body: JSON.stringify({ drafts: chosen }) });
      if (r.ok) {
        const data = await r.json();
        setDrafts([]);
        setSelectedDrafts({});
        setImportText("");
        setImportMsg({ ok: true, text: `✓ Create ${data.count} bozze` });
        await load();
      } else {
        setImportMsg({ ok: false, text: "Errore creazione" });
      }
    } catch {
      setImportMsg({ ok: false, text: "Errore di rete" });
    } finally {
      setConfirming(false);
    }
  };

  if (user?.role !== "admin") {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.center}>
          <Text style={styles.errorText}>Admin only</Text>
          <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.backBtn}><Text style={styles.backText}>{t(lang, "close")}</Text></Pressable>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="admin-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.iconBtn} testID="admin-back">
          <Ionicons name="chevron-back" size={22} color={colors.onSurface} />
        </Pressable>
        <View style={{ flex: 1 }}>
          <Text style={styles.title}>{t(lang, "admin_panel")}</Text>
          <Text style={styles.subtitle}>{events.length} pending</Text>
        </View>
        <Pressable onPress={() => router.push("/admin-visits")} style={styles.iconBtn} accessibilityLabel="Affluenza" testID="admin-visits-btn">
          <Ionicons name="stats-chart" size={18} color={colors.brandPrimary} />
        </Pressable>
        <Pressable onPress={() => router.push("/admin-events")} style={styles.iconBtn} testID="admin-events-btn">
          <Ionicons name="albums-outline" size={20} color={colors.brandPrimary} />
        </Pressable>
        <Pressable onPress={() => router.push("/admin-places")} style={styles.iconBtn} testID="admin-places-btn">
          <Ionicons name="location" size={20} color={colors.brandPrimary} />
        </Pressable>
      </View>

      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={80}>
        <FlatList
          data={loading ? [] : events}
          keyExtractor={(e) => e.id}
          contentContainerStyle={{ padding: spacing.lg, paddingBottom: 40, gap: spacing.md }}
          keyboardShouldPersistTaps="handled"
          ItemSeparatorComponent={() => <View style={{ height: spacing.md }} />}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} />}
          ListHeaderComponent={
            <View>
            {events.length > 0 && (
              <View style={styles.approveAllBar} testID="approve-all-topbar">
                <View style={{ flexDirection: "row", alignItems: "center", gap: 8, flex: 1 }}>
                  <Ionicons name="hourglass-outline" size={18} color={colors.brandPrimary} />
                  <Text style={styles.approveAllBarText}>{events.length} eventi in attesa</Text>
                </View>
                <Pressable onPress={approveAll} disabled={approvingAll} style={[styles.approveAllBtn, approvingAll && { opacity: 0.6 }]} testID="approve-all-top-btn">
                  {approvingAll ? <ActivityIndicator size="small" color="#fff" /> : (
                    <>
                      <Ionicons name="checkmark-done" size={14} color="#fff" />
                      <Text style={styles.approveAllText}>Approva tutti</Text>
                    </>
                  )}
                </Pressable>
              </View>
            )}
            <View style={styles.siteBox} testID="site-import-box">
              <View style={styles.importHead}>
                <Ionicons name="globe-outline" size={16} color={colors.moodWild} />
                <Text style={styles.importTitle}>Import automatico dai siti</Text>
              </View>
              <Text style={styles.importHint}>Ogni sito viene letto automaticamente una volta al giorno ({siteStatus?.sources?.length ?? "molti"} siti). Gli eventi trovati vengono <Text style={{ fontFamily: font(600) }}>pubblicati subito</Text>: qui sotto puoi controllarli e toglierli se qualcosa non va.</Text>
              {customSources.length > 0 && (
                <View style={styles.siteResult} testID="custom-sources-list">
                  {customSources.map((s) => (
                    <View key={s.id} style={styles.siteRow}>
                      <Text style={styles.siteName} numberOfLines={1}>{s.name} · {s.url.replace(/^https?:\/\//, "")}</Text>
                      <Pressable onPress={() => removeSource(s.id)} hitSlop={8} testID={`remove-source-${s.id}`}>
                        <Ionicons name="trash-outline" size={16} color={colors.error} />
                      </Pressable>
                    </View>
                  ))}
                </View>
              )}
              <Text style={styles.fieldLabel}>Aggiungi un sito alla lista</Text>
              <TextInput
                value={srcName}
                onChangeText={setSrcName}
                style={styles.fieldInput}
                placeholder="Nome (es. Comune di Bosa)"
                placeholderTextColor={colors.muted}
                testID="source-name-input"
              />
              <TextInput
                value={srcUrl}
                onChangeText={setSrcUrl}
                style={[styles.fieldInput, { marginTop: spacing.sm }]}
                placeholder="https://... (pagina con la lista eventi)"
                placeholderTextColor={colors.muted}
                autoCapitalize="none"
                autoCorrect={false}
                testID="source-url-input"
              />
              <Pressable
                onPress={addSource}
                disabled={srcAdding || srcName.trim().length < 2 || srcUrl.trim().length < 8}
                style={[styles.srcAddBtn, (srcAdding || srcName.trim().length < 2 || srcUrl.trim().length < 8) && { opacity: 0.5 }]}
                testID="source-add-btn"
              >
                {srcAdding ? <ActivityIndicator color={colors.moodWild} /> : (
                  <>
                    <Ionicons name="add-circle-outline" size={16} color={colors.moodWild} />
                    <Text style={styles.srcAddText}>Aggiungi sito</Text>
                  </>
                )}
              </Pressable>
              {srcMsg && (
                <View style={[styles.importToast, { backgroundColor: srcMsg.ok ? colors.success + "18" : colors.error + "18" }]}>
                  <Text style={[styles.importToastText, { color: srcMsg.ok ? colors.success : colors.error }]}>{srcMsg.text}</Text>
                </View>
              )}
              {siteStatus?.last_result && (
                <View style={styles.siteResult} testID="site-import-result">
                  {Object.entries(siteStatus.last_result.per_source || {}).map(([name, v]: any) => (
                    <View key={name} style={styles.siteRow}>
                      <Text style={styles.siteName} numberOfLines={1}>{name}</Text>
                      <Text style={styles.siteCount}>{v.note ? "non raggiungibile" : `+${v.created}`}</Text>
                    </View>
                  ))}
                  <Text style={styles.siteWhen}>Ultimo: {new Date(siteStatus.last_run).toLocaleString(lang === "it" ? "it-IT" : lang === "de" ? "de-DE" : lang === "fr" ? "fr-FR" : lang === "es" ? "es-ES" : "en-GB")}</Text>
                </View>
              )}
              <Pressable onPress={runSiteImport} disabled={siteImporting} style={[styles.siteBtn, siteImporting && { opacity: 0.6 }]} testID="site-import-btn">
                {siteImporting ? <ActivityIndicator color="#fff" /> : (
                  <>
                    <Ionicons name="cloud-download-outline" size={16} color="#fff" />
                    <Text style={styles.importBtnText}>Importa ora</Text>
                  </>
                )}
              </Pressable>
            </View>
            <View style={styles.icalBox} testID="ical-import-box">
              <View style={styles.importHead}>
                <Ionicons name="calendar-outline" size={16} color={colors.moodFood} />
                <Text style={styles.importTitle}>Calendario .ics (Salude &amp; Trigu)</Text>
              </View>
              <Text style={styles.importHint}>Il feed live di Salude &amp; Trigu è protetto da CAPTCHA e non è importabile in automatico. Carica il file .ics dal telefono oppure incolla il contenuto qui sotto: gli eventi verranno pubblicati subito.</Text>
              <Pressable onPress={pickIcalFile} disabled={icalImporting} style={[styles.icalPickBtn, icalImporting && { opacity: 0.6 }]} testID="ical-pick-btn">
                <Ionicons name="document-attach-outline" size={16} color={colors.moodFood} />
                <Text style={styles.icalPickText}>Carica file .ics dal telefono</Text>
              </Pressable>
              <TextInput
                value={icalText}
                onChangeText={setIcalText}
                style={styles.importInput}
                multiline
                placeholder="…oppure incolla qui: BEGIN:VCALENDAR … BEGIN:VEVENT … END:VEVENT … END:VCALENDAR"
                placeholderTextColor={colors.muted}
                autoCapitalize="none"
                autoCorrect={false}
                testID="ical-input"
              />
              <Pressable onPress={() => importIcal()} disabled={icalImporting || icalText.trim().length < 20} style={[styles.icalBtn, (icalImporting || icalText.trim().length < 20) && { opacity: 0.5 }]} testID="ical-import-btn">
                {icalImporting ? <ActivityIndicator color="#fff" /> : (
                  <>
                    <Ionicons name="calendar" size={16} color="#fff" />
                    <Text style={styles.importBtnText}>Importa calendario</Text>
                  </>
                )}
              </Pressable>
              {icalMsg && (
                <View style={[styles.importToast, { backgroundColor: icalMsg.ok ? colors.success + "18" : colors.error + "18" }]}>
                  <Text style={[styles.importToastText, { color: icalMsg.ok ? colors.success : colors.error }]}>{icalMsg.text}</Text>
                </View>
              )}
            </View>
            <View style={styles.contestBox} testID="admin-contest-box">
              <View style={styles.importHead}>
                <Ionicons name="logo-instagram" size={16} color="#DD2A7B" />
                <Text style={styles.importTitle}>Contest Fotografico</Text>
              </View>
              <Text style={styles.importHint}>Imposta l&apos;handle Instagram, il premio e il vincitore della settimana.</Text>
              <Text style={styles.fieldLabel}>Handle Instagram</Text>
              <TextInput
                value={contest?.instagram_handle ?? ""}
                onChangeText={(v) => setContest((c: any) => ({ ...(c || {}), instagram_handle: v }))}
                style={styles.fieldInput}
                placeholder="@lumi.sardegna"
                placeholderTextColor={colors.muted}
                autoCapitalize="none"
                testID="contest-handle-input"
              />
              <Text style={styles.fieldLabel}>Premio della settimana</Text>
              <TextInput
                value={contest?.prize ?? ""}
                onChangeText={(v) => setContest((c: any) => ({ ...(c || {}), prize: v }))}
                style={styles.fieldInput}
                placeholder="Es. Cena per due"
                placeholderTextColor={colors.muted}
                testID="contest-prize-input"
              />
              <Text style={styles.fieldLabel}>Vincitore (nome)</Text>
              <TextInput
                value={contest?.winner_name ?? ""}
                onChangeText={(v) => setContest((c: any) => ({ ...(c || {}), winner_name: v }))}
                style={styles.fieldInput}
                placeholder="Nome del vincitore"
                placeholderTextColor={colors.muted}
                testID="contest-winner-input"
              />
              <Text style={styles.fieldLabel}>Vincitore (URL foto, opzionale)</Text>
              <TextInput
                value={contest?.winner_photo ?? ""}
                onChangeText={(v) => setContest((c: any) => ({ ...(c || {}), winner_photo: v }))}
                style={styles.fieldInput}
                placeholder="https://..."
                placeholderTextColor={colors.muted}
                autoCapitalize="none"
                testID="contest-photo-input"
              />
              <Text style={styles.fieldLabel}>Settimana (opzionale)</Text>
              <TextInput
                value={contest?.winner_week ?? ""}
                onChangeText={(v) => setContest((c: any) => ({ ...(c || {}), winner_week: v }))}
                style={styles.fieldInput}
                placeholder="Es. Settimana 24"
                placeholderTextColor={colors.muted}
                testID="contest-week-input"
              />
              <Pressable onPress={saveContest} disabled={contestSaving} style={[styles.contestSaveBtn, contestSaving && { opacity: 0.6 }]} testID="contest-save-btn">
                {contestSaving ? <ActivityIndicator color="#fff" /> : (
                  <>
                    <Ionicons name="save-outline" size={16} color="#fff" />
                    <Text style={styles.importBtnText}>Salva contest</Text>
                  </>
                )}
              </Pressable>
              {contestMsg && (
                <View style={[styles.importToast, { backgroundColor: contestMsg.startsWith("✓") ? colors.success + "18" : colors.error + "18" }]}>
                  <Text style={[styles.importToastText, { color: contestMsg.startsWith("✓") ? colors.success : colors.error }]}>{contestMsg}</Text>
                </View>
              )}
            </View>
            <View style={styles.noLinkBox} testID="no-link-box">
              <View style={styles.importHead}>
                <Ionicons name="unlink-outline" size={16} color={colors.error} />
                <Text style={styles.importTitle}>Senza link esterno (no link) · {noLink.length}</Text>
              </View>
              <Text style={styles.importHint}>Controllo interno: gli eventi che non hanno un link esterno (sito o biglietti) vengono tolti dalla pubblicazione e raccolti qui. &quot;Verifica link rotti&quot; controlla anche i link che esistono ma non rispondono più (pagina rimossa o sito irraggiungibile).</Text>
              <View style={{ flexDirection: "row", gap: spacing.sm, marginTop: spacing.sm }}>
                <Pressable onPress={() => loadNoLink(true)} disabled={noLinkChecking} style={[styles.noLinkCheckBtn, noLinkChecking && { opacity: 0.6 }]} testID="no-link-check-btn">
                  {noLinkChecking ? <ActivityIndicator size="small" color={colors.error} /> : (
                    <>
                      <Ionicons name="refresh-outline" size={15} color={colors.error} />
                      <Text style={styles.noLinkCheckText}>Esegui controllo</Text>
                    </>
                  )}
                </Pressable>
                <Pressable onPress={runBrokenCheck} disabled={!!brokenCheck?.running} style={[styles.noLinkCheckBtn, brokenCheck?.running && { opacity: 0.6 }]} testID="broken-check-btn">
                  {brokenCheck?.running ? <ActivityIndicator size="small" color={colors.error} /> : (
                    <>
                      <Ionicons name="pulse-outline" size={15} color={colors.error} />
                      <Text style={styles.noLinkCheckText}>Verifica link rotti</Text>
                    </>
                  )}
                </Pressable>
              </View>
              {brokenCheck?.running && (
                <Text style={styles.brokenProgress} testID="broken-progress">Verifica link in corso… {brokenCheck.checked}/{brokenCheck.total || "?"} controllati</Text>
              )}
              {noLink.length > 0 && (
                <Pressable onPress={deleteAllNoLink} disabled={noLinkDeletingAll} style={[styles.noLinkDeleteAllBtn, { marginTop: spacing.sm }, noLinkDeletingAll && { opacity: 0.6 }]} testID="no-link-delete-all-btn">
                  {noLinkDeletingAll ? <ActivityIndicator size="small" color="#fff" /> : (
                    <>
                      <Ionicons name="trash-outline" size={15} color="#fff" />
                      <Text style={styles.noLinkDeleteAllText}>Elimina tutti ({noLink.length})</Text>
                    </>
                  )}
                </Pressable>
              )}
              {noLinkMsg && (
                <View style={[styles.importToast, { backgroundColor: colors.success + "18" }]}>
                  <Text style={[styles.importToastText, { color: colors.success }]}>{noLinkMsg}</Text>
                </View>
              )}
              {noLink.length > 0 && (
                <View style={{ gap: spacing.sm, marginTop: spacing.sm }} testID="no-link-list">
                  {noLink.map((e) => (
                    <View key={e.id} style={styles.noLinkRow} testID={`no-link-${e.id}`}>
                      <View style={{ flex: 1 }}>
                        <Text style={styles.draftTitle} numberOfLines={1}>{e.title_it}</Text>
                        <Text style={styles.draftMeta} numberOfLines={1}>
                          {e.location_name || "—"}{e.start_datetime ? ` · ${new Date(e.start_datetime).toLocaleDateString("it-IT", { day: "2-digit", month: "short" })}` : ""}
                        </Text>
                        {e.link_broken && (
                          <View style={styles.brokenBadge}>
                            <Ionicons name="unlink-outline" size={10} color={colors.error} />
                            <Text style={styles.brokenBadgeText}>link rotto</Text>
                          </View>
                        )}
                      </View>
                      <Pressable onPress={() => restoreNoLink(e.id)} hitSlop={6} style={styles.noLinkActBtn} testID={`no-link-restore-${e.id}`}>
                        <Ionicons name="arrow-undo-outline" size={17} color={colors.success} />
                      </Pressable>
                      <Pressable onPress={() => deleteNoLinkOne(e.id)} hitSlop={6} style={styles.noLinkActBtn} testID={`no-link-delete-${e.id}`}>
                        <Ionicons name="trash-outline" size={17} color={colors.error} />
                      </Pressable>
                    </View>
                  ))}
                </View>
              )}
            </View>
            <View style={styles.importBox} testID="import-social-box">
              <View style={styles.importHead}>
                <Ionicons name="sparkles" size={16} color={colors.brandPrimary} />
                <Text style={styles.importTitle}>Import da Social (AI)</Text>
              </View>
              <Text style={styles.importHint}>Incolla il testo di uno o più post Facebook/Instagram o un link. L&apos;AI estrae le bozze e le mostri in anteprima prima di crearle. I link Instagram/Facebook non sono leggibili: incolla il testo del post oppure carica la locandina qui sotto.</Text>
              <TextInput
                value={importText}
                onChangeText={setImportText}
                style={styles.importInput}
                multiline
                placeholder="Es: Sabato festa al Poetto, Cagliari, DJ dalle 22, 15€. Domenica sagra a Sassari, pomeriggio, gratis..."
                placeholderTextColor={colors.muted}
                testID="import-input"
              />
              <Pressable onPress={runPreview} disabled={importing || importText.trim().length < 5} style={[styles.importBtn, (importing || importText.trim().length < 5) && { opacity: 0.5 }]} testID="import-run-btn">
                {importing ? <ActivityIndicator color="#fff" /> : (
                  <>
                    <Ionicons name="sparkles-outline" size={16} color="#fff" />
                    <Text style={styles.importBtnText}>Estrai anteprima</Text>
                  </>
                )}
              </Pressable>
              <Pressable onPress={uploadPoster} disabled={posterLoading} style={[styles.posterBtn, posterLoading && { opacity: 0.6 }]} testID="poster-upload-btn">
                {posterLoading ? <ActivityIndicator color={colors.brandPrimary} /> : (
                  <>
                    <Ionicons name="image-outline" size={16} color={colors.brandPrimary} />
                    <Text style={styles.posterBtnText}>Carica locandina (AI)</Text>
                  </>
                )}
              </Pressable>
              {posterMsg && (
                <View style={[styles.importToast, { backgroundColor: posterMsg.ok ? colors.success + "18" : colors.error + "18" }]}>
                  <Text style={[styles.importToastText, { color: posterMsg.ok ? colors.success : colors.error }]}>{posterMsg.text}</Text>
                </View>
              )}

              {drafts.length > 0 && (
                <View style={styles.previewWrap} testID="import-preview-list">
                  <Text style={styles.previewLabel}>{t(lang, "import_preview_title")} · {drafts.length}</Text>
                  {drafts.map((d, i) => {
                    const sel = !!selectedDrafts[i];
                    const dt = d.start_datetime ? new Date(d.start_datetime) : null;
                    return (
                      <Pressable key={i} onPress={() => setSelectedDrafts((p) => ({ ...p, [i]: !p[i] }))} style={[styles.draftRow, sel && styles.draftRowActive]} testID={`draft-${i}`}>
                        <Ionicons name={sel ? "checkbox" : "square-outline"} size={20} color={sel ? colors.brandPrimary : colors.muted} />
                        <View style={{ flex: 1 }}>
                          <Text style={styles.draftTitle} numberOfLines={1}>{d.title_it}</Text>
                          <Text style={styles.draftMeta} numberOfLines={1}>
                            {d.location_name}{dt ? ` · ${dt.toLocaleDateString(lang === "en" ? "en-GB" : lang === "de" ? "de-DE" : "it-IT", { day: "2-digit", month: "short" })}` : ""}{!d.geocoded ? " · 📍?" : ""}
                          </Text>
                          {d.duplicate_of && (
                            <View style={styles.dupBadge}>
                              <Ionicons name="warning-outline" size={11} color={colors.warning} />
                              <Text style={styles.dupText} numberOfLines={1}>{t(lang, "import_dup")}: {d.duplicate_of.title}</Text>
                            </View>
                          )}
                        </View>
                      </Pressable>
                    );
                  })}
                  <Pressable onPress={confirmDrafts} disabled={confirming || Object.values(selectedDrafts).every((v) => !v)} style={[styles.confirmBtn, (confirming || Object.values(selectedDrafts).every((v) => !v)) && { opacity: 0.5 }]} testID="import-confirm-btn">
                    {confirming ? <ActivityIndicator color="#fff" /> : (
                      <>
                        <Ionicons name="checkmark" size={16} color="#fff" />
                        <Text style={styles.importBtnText}>{t(lang, "import_confirm")} ({Object.values(selectedDrafts).filter(Boolean).length})</Text>
                      </>
                    )}
                  </Pressable>
                </View>
              )}

              {importMsg && (
                <View style={[styles.importToast, { backgroundColor: importMsg.ok ? colors.success + "18" : colors.error + "18" }]}>
                  <Text style={[styles.importToastText, { color: importMsg.ok ? colors.success : colors.error }]}>{importMsg.text}</Text>
                </View>
              )}
              <View style={styles.pendingHead}>
                <Text style={styles.pendingLabel}>In attesa di approvazione · {events.length}</Text>
                {events.length > 0 && (
                  <Pressable onPress={approveAll} disabled={approvingAll} style={[styles.approveAllBtn, approvingAll && { opacity: 0.6 }]} testID="approve-all-btn">
                    {approvingAll ? <ActivityIndicator size="small" color="#fff" /> : (
                      <>
                        <Ionicons name="checkmark-done" size={14} color="#fff" />
                        <Text style={styles.approveAllText}>Approva tutti</Text>
                      </>
                    )}
                  </Pressable>
                )}
              </View>
            </View>
            </View>
          }
          ListEmptyComponent={
            loading ? (
              <View style={styles.centerPad}><ActivityIndicator color={colors.brandPrimary} /></View>
            ) : (
              <View style={styles.centerPad}>
                <Ionicons name="checkmark-done-circle-outline" size={56} color={colors.success} />
                <Text style={styles.emptyText}>{t(lang, "empty_pending")}</Text>
              </View>
            )
          }
          renderItem={({ item }) => (
            <View style={styles.card} testID={`pending-${item.id}`}>
              <Image source={{ uri: item.image_url || "https://images.unsplash.com/photo-1620745272999-a22511077298?w=400" }} style={styles.cardImg} contentFit="cover" />
              <View style={styles.cardBody}>
                <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
                  <Text style={[styles.cardTitle, { flex: 1 }]} numberOfLines={2}>{localizedTitle(lang as Lang, item)}</Text>
                  {item.source === "social_import" && (
                    <View style={styles.sourceBadge}><Ionicons name="sparkles" size={9} color={colors.brandPrimary} /><Text style={styles.sourceText}>AI</Text></View>
                  )}
                </View>
                <Text style={styles.cardMeta} numberOfLines={1}>{item.location_name}</Text>
                <Text style={styles.cardMeta}>
                  {new Date(item.start_datetime).toLocaleString("it-IT", { weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" })}
                  {item.end_datetime ? ` → ${new Date(item.end_datetime).toLocaleDateString("it-IT", { day: "numeric", month: "short" })}` : ""}
                  {item.is_free ? " · gratis" : item.price ? ` · ${item.price} €` : ""}
                </Text>
                {item.description_it ? <Text style={styles.cardMeta} numberOfLines={4}>{item.description_it}</Text> : null}
                {item.ticket_link ? (
                  <Pressable onPress={() => Linking.openURL(item.ticket_link)} style={styles.modLink} testID={`pending-link-${item.id}`}>
                    <Ionicons name="open-outline" size={14} color={colors.moodFood} />
                    <Text style={styles.modLinkText} numberOfLines={2}>Controlla il link: {item.ticket_link}</Text>
                  </Pressable>
                ) : null}
                <View style={styles.moodRow}>
                  {(item.mood_ids || []).map((mid: string) => (
                    <View key={mid} style={[styles.moodDot, { backgroundColor: moodColor(mid) }]} />
                  ))}
                </View>
                <View style={styles.actions}>
                  <Pressable onPress={() => moderate(item.id, "reject")} style={[styles.actBtn, { borderColor: colors.error }]} testID={`reject-${item.id}`}>
                    <Ionicons name="close" size={18} color={colors.error} />
                    <Text style={[styles.actText, { color: colors.error }]}>{t(lang, "reject")}</Text>
                  </Pressable>
                  <Pressable onPress={() => router.push({ pathname: "/edit-event/[id]", params: { id: item.id } })} style={[styles.actBtn, { borderColor: colors.border }]} testID={`edit-${item.id}`}>
                    <Ionicons name="create-outline" size={18} color={colors.onSurface} />
                    <Text style={[styles.actText, { color: colors.onSurface }]}>Modifica</Text>
                  </Pressable>
                  <Pressable onPress={() => moderate(item.id, "approve")} style={[styles.actBtn, { backgroundColor: colors.success, borderColor: colors.success }]} testID={`approve-${item.id}`}>
                    <Ionicons name="checkmark" size={18} color="#fff" />
                    <Text style={[styles.actText, { color: "#fff" }]}>{t(lang, "approve")}</Text>
                  </Pressable>
                </View>
              </View>
            </View>
          )}
        />
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", gap: spacing.md, paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.md },
  iconBtn: { width: 40, height: 40, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  title: { fontFamily: font(500), fontSize: 22, color: colors.onSurface },
  subtitle: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: spacing.md, padding: spacing.xl },
  centerPad: { alignItems: "center", justifyContent: "center", gap: spacing.md, paddingVertical: spacing.xxxl },
  importBox: { backgroundColor: colors.surfaceSecondary, borderRadius: radius.lg, borderWidth: 1, borderColor: colors.border, padding: spacing.lg, marginBottom: spacing.sm },
  importHead: { flexDirection: "row", alignItems: "center", gap: spacing.sm },
  importTitle: { fontFamily: font(500), fontSize: 15, color: colors.onSurface },
  importHint: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 4, lineHeight: 17 },
  modeRow: { flexDirection: "row", backgroundColor: colors.surfaceTertiary, borderRadius: radius.pill, padding: 3, marginTop: spacing.md },
  modeBtn: { flex: 1, paddingVertical: 7, borderRadius: radius.pill, alignItems: "center" },
  modeBtnActive: { backgroundColor: colors.surfaceSecondary },
  modeText: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary },
  modeTextActive: { color: colors.onSurface },
  importInput: { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, padding: spacing.md, minHeight: 90, textAlignVertical: "top", fontFamily: font(400), fontSize: 14, color: colors.onSurface, marginTop: spacing.md },
  importBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, backgroundColor: colors.brandPrimary, borderRadius: radius.pill, paddingVertical: 12, marginTop: spacing.md },
  importBtnText: { color: colors.onBrandPrimary, fontFamily: font(500), fontSize: 14 },
  importToast: { padding: spacing.md, borderRadius: radius.md, marginTop: spacing.md },
  importToastText: { fontFamily: font(500), fontSize: 13 },
  modLink: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: 6 },
  modLinkText: { flex: 1, fontFamily: font(500), fontSize: 12.5, color: colors.moodFood, textDecorationLine: "underline" },
  pendingLabel: { fontFamily: font(500), fontSize: 11, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1 },
  pendingHead: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", marginTop: spacing.lg },
  approveAllBtn: { flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: colors.success, borderRadius: radius.pill, paddingHorizontal: spacing.md, paddingVertical: 7 },
  approveAllBar: { flexDirection: "row", alignItems: "center", gap: spacing.sm, backgroundColor: colors.brandPrimary + "12", borderWidth: 1, borderColor: colors.brandPrimary + "35", borderRadius: radius.lg, padding: spacing.md, marginBottom: spacing.md },
  approveAllBarText: { fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  approveAllText: { color: "#fff", fontFamily: font(500), fontSize: 12 },
  srcAddBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, borderWidth: 1, borderColor: colors.moodWild + "55", borderRadius: radius.pill, paddingVertical: 11, marginTop: spacing.sm, backgroundColor: colors.surface },
  srcAddText: { fontFamily: font(500), fontSize: 13, color: colors.moodWild },
  posterBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, borderWidth: 1, borderColor: colors.brandPrimary + "55", borderRadius: radius.pill, paddingVertical: 11, marginTop: spacing.sm, backgroundColor: colors.surface },
  posterBtnText: { fontFamily: font(500), fontSize: 13, color: colors.brandPrimary },
  contestBox: { backgroundColor: "#DD2A7B10", borderRadius: radius.lg, borderWidth: 1, borderColor: "#DD2A7B33", padding: spacing.md, marginBottom: spacing.md },
  fieldLabel: { fontFamily: font(500), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: spacing.sm, marginBottom: 4 },
  fieldInput: { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: 10, fontFamily: font(400), fontSize: 14, color: colors.onSurface },
  contestSaveBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, backgroundColor: "#DD2A7B", borderRadius: radius.pill, paddingVertical: 12, marginTop: spacing.md },
  noLinkBox: { backgroundColor: colors.error + "0D", borderRadius: radius.lg, borderWidth: 1, borderColor: colors.error + "33", padding: spacing.md, marginBottom: spacing.md },
  noLinkCheckBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, borderWidth: 1, borderColor: colors.error + "55", borderRadius: radius.pill, paddingVertical: 10, backgroundColor: colors.surface },
  noLinkCheckText: { fontFamily: font(500), fontSize: 13, color: colors.error },
  noLinkDeleteAllBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, backgroundColor: colors.error, borderRadius: radius.pill, paddingVertical: 10 },
  noLinkDeleteAllText: { fontFamily: font(500), fontSize: 13, color: "#fff" },
  noLinkRow: { flexDirection: "row", alignItems: "center", gap: spacing.sm, padding: spacing.md, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface },
  noLinkActBtn: { width: 34, height: 34, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, alignItems: "center", justifyContent: "center" },
  brokenProgress: { fontFamily: font(500), fontSize: 12, color: colors.error, marginTop: spacing.sm, textAlign: "center" },
  brokenBadge: { flexDirection: "row", alignItems: "center", gap: 3, marginTop: 3, backgroundColor: colors.error + "18", alignSelf: "flex-start", paddingHorizontal: 6, paddingVertical: 2, borderRadius: radius.pill },
  brokenBadgeText: { fontFamily: font(500), fontSize: 10, color: colors.error },
  siteBox: { backgroundColor: colors.moodWild + "10", borderRadius: radius.lg, borderWidth: 1, borderColor: colors.moodWild + "33", padding: spacing.md, marginBottom: spacing.md, gap: spacing.sm },
  siteResult: { backgroundColor: colors.surface, borderRadius: radius.md, padding: spacing.sm, gap: 4 },
  siteRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  siteName: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, flex: 1 },
  siteCount: { fontFamily: font(500), fontSize: 12, color: colors.moodWild },
  siteWhen: { fontFamily: font(400), fontSize: 10, color: colors.muted, marginTop: 2 },
  siteBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm, backgroundColor: colors.moodWild, borderRadius: radius.pill, paddingVertical: spacing.md },
  icalBox: { backgroundColor: colors.moodFood + "10", borderRadius: radius.lg, borderWidth: 1, borderColor: colors.moodFood + "33", padding: spacing.md, marginBottom: spacing.md },
  icalBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, backgroundColor: colors.moodFood, borderRadius: radius.pill, paddingVertical: 12, marginTop: spacing.md },
  icalPickBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, borderWidth: 1, borderColor: colors.moodFood + "55", borderRadius: radius.pill, paddingVertical: 11, marginTop: spacing.md, backgroundColor: colors.surface },
  icalPickText: { fontFamily: font(500), fontSize: 13, color: colors.moodFood },
  sourceBadge: { flexDirection: "row", alignItems: "center", gap: 2, backgroundColor: colors.brandTertiary, paddingHorizontal: 6, paddingVertical: 2, borderRadius: radius.pill },
  sourceText: { fontFamily: font(500), fontSize: 9, color: colors.onBrandTertiary },
  previewWrap: { marginTop: spacing.md, gap: spacing.sm },
  previewLabel: { fontFamily: font(500), fontSize: 11, color: colors.onSurfaceTertiary, textTransform: "uppercase", letterSpacing: 1 },
  draftRow: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.md, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface },
  draftRowActive: { borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary + "30" },
  draftTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  draftMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary, marginTop: 2 },
  dupBadge: { flexDirection: "row", alignItems: "center", gap: 4, marginTop: 4, backgroundColor: colors.warning + "22", alignSelf: "flex-start", paddingHorizontal: 6, paddingVertical: 2, borderRadius: radius.pill },
  dupText: { fontFamily: font(500), fontSize: 10, color: colors.warning, maxWidth: 200 },
  confirmBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6, backgroundColor: colors.success, borderRadius: radius.pill, paddingVertical: 12, marginTop: spacing.sm },
  errorText: { fontFamily: font(500), fontSize: 15, color: colors.error },
  backBtn: { paddingHorizontal: spacing.lg, paddingVertical: spacing.sm, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary },
  backText: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  emptyText: { fontFamily: font(400), fontSize: 15, color: colors.onSurfaceTertiary, textAlign: "center" },
  card: { flexDirection: "row", gap: spacing.md, backgroundColor: colors.surfaceSecondary, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, padding: spacing.md },
  cardImg: { width: 80, height: 80, borderRadius: radius.sm, backgroundColor: colors.surfaceTertiary },
  cardBody: { flex: 1, gap: 4 },
  cardTitle: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  cardMeta: { fontFamily: font(400), fontSize: 12, color: colors.onSurfaceTertiary },
  moodRow: { flexDirection: "row", gap: 4, marginTop: 4 },
  moodDot: { width: 8, height: 8, borderRadius: 4 },
  actions: { flexDirection: "row", gap: 6, marginTop: spacing.sm },
  actBtn: { flex: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 3, paddingVertical: 8, paddingHorizontal: 4, borderRadius: radius.pill, borderWidth: 1, backgroundColor: colors.surfaceSecondary },
  actText: { fontFamily: font(500), fontSize: 11 },
});
