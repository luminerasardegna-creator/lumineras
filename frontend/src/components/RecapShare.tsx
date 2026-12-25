import React, { useEffect, useRef, useState } from "react";
import { View, Text, StyleSheet, Modal, Pressable, Platform, ScrollView, ActivityIndicator, Dimensions } from "react-native";
import * as FileSystem from "expo-file-system/legacy";
import * as Sharing from "expo-sharing";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { font, spacing, radius, colors, BRAND_GREEN, NIGHT_CARD, TITLE } from "@/src/theme";
import { t, Lang } from "@/src/i18n";

const API = process.env.EXPO_PUBLIC_BACKEND_URL;
const APP = "https://lumineras-frontend.vercel.app";
type Size = "post" | "story";
const MAX = 10;

/** The pictures of a weekly recap: preview, "post" or "story", and the button that opens the phone's share sheet. */
export default function RecapShare({ zone, name, lang, onClose }: { zone: string; name: string; lang: Lang; onClose: () => void }) {
  const [size, setSize] = useState<Size>("post");
  const [urls, setUrls] = useState<string[]>([]);
  const [state, setState] = useState<"loading" | "ready" | "failed">("loading");
  const [msg, setMsg] = useState<string | null>(null);
  const files = useRef<File[]>([]);
  const web = Platform.OS === "web";

  // The pictures are fetched before the tap: phones open the share sheet only right after it
  useEffect(() => {
    let on = true;
    const made: string[] = [];
    files.current = [];
    setUrls([]); setMsg(null); setState("loading");
    (async () => {
      try {
        const got: File[] = [];
        for (let i = 1; i <= MAX; i++) {
          const url = `${API}/api/share/recap/${zone}/${size}-${i}.jpg`;
          const r = await fetch(url, { cache: "reload" });
          if (r.status === 404 && i > 1) break; // past the last picture
          if (!r.ok) throw new Error(String(r.status));
          const blob = web ? await r.blob() : null;
          if (!on) return;
          if (blob) {
            got.push(new File([blob], `lumi-${zone}-${size}-${String(i).padStart(2, "0")}${size === "post" && i === 1 ? "-copertina" : ""}.jpg`, { type: "image/jpeg" }));
            const u = URL.createObjectURL(blob);
            made.push(u);
            setUrls((p) => [...p, u]);
          } else setUrls((p) => [...p, url]);
        }
        files.current = got;
        if (on) setState("ready");
      } catch { if (on) setState("failed"); }
    })();
    return () => { on = false; made.forEach((u) => URL.revokeObjectURL(u)); };
  }, [zone, size, web]);

  const share = async () => {
    if (!web) {
      try {
        const dl = await FileSystem.downloadAsync(urls[0], `${FileSystem.cacheDirectory}lumi-recap-${Date.now()}.jpg`);
        if (await Sharing.isAvailableAsync()) await Sharing.shareAsync(dl.uri, { mimeType: "image/jpeg", dialogTitle: name });
      } catch { /* closed by the person */ }
      return;
    }
    const nav: any = navigator;
    const list = files.current;
    // not awaited: the share window must open directly from this tap
    nav.clipboard?.writeText?.(`${window.location?.origin || APP}/settimana/${zone}`)?.catch?.(() => {});
    if (nav.canShare?.({ files: list })) {
      setMsg(t(lang, size === "post" ? "recap_how_post" : "recap_how_story"));
      try { await nav.share({ files: list }); } catch { /* closed by the person */ }
      return;
    }
    list.forEach((f, i) => setTimeout(() => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(f);
      a.download = f.name;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 10000);
    }, i * 300));
    setMsg(t(lang, "recap_saved"));
  };

  const win = Dimensions.get("window");
  const w = Math.min(win.width - 110, size === "post" ? 300 : 230, (win.height - 330) * (size === "post" ? 0.8 : 0.5625));
  const h = size === "post" ? w * 1.25 : w * (16 / 9);

  return (
    <Modal visible transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.backdrop} testID="recap-share-modal">
        <View style={styles.top}>
          <View style={styles.tabs}>
            {(["post", "story"] as Size[]).map((s) => (
              <Pressable key={s} onPress={() => setSize(s)} style={[styles.tab, s === size && styles.tabOn]} testID={`recap-size-${s}`}>
                <Text style={[styles.tabText, s === size && { color: "#fff" }]}>{t(lang, `recap_${s}`)}</Text>
              </Pressable>
            ))}
          </View>
          <Pressable onPress={onClose} style={styles.close} testID="recap-share-close" accessibilityLabel={t(lang, "close")}>
            <Ionicons name="close" size={22} color={colors.onSurface} />
          </Pressable>
        </View>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ flexGrow: 0 }} contentContainerStyle={styles.strip}>
          {urls.map((u, i) => <Image key={u} source={{ uri: u }} style={{ width: w, height: h, borderRadius: 16, backgroundColor: NIGHT_CARD }} contentFit="cover" testID={`recap-picture-${i + 1}`} />)}
          {state === "loading" && <View style={{ width: w, height: h, alignItems: "center", justifyContent: "center" }}><ActivityIndicator color="#fff" /></View>}
        </ScrollView>
        <View style={styles.box}>
          <Pressable onPress={share} disabled={state !== "ready"} style={[styles.btn, state !== "ready" && { opacity: 0.6 }]} testID="recap-share-go">
            <Ionicons name="logo-instagram" size={20} color="#fff" />
            <Text style={styles.btnText}>{t(lang, "recap_share")}</Text>
          </Pressable>
          <Text style={styles.how}>
            {state === "loading" ? t(lang, "recap_wait") : state === "failed" ? t(lang, "recap_fail") : msg || t(lang, size === "post" ? "recap_how_post" : "recap_how_story")}
          </Text>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: "rgba(28,28,26,0.72)", justifyContent: "center", gap: spacing.lg, paddingVertical: spacing.lg },
  top: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingHorizontal: spacing.lg },
  tabs: { flexDirection: "row", backgroundColor: colors.surface, borderRadius: radius.pill, padding: 4 },
  tab: { minHeight: 40, justifyContent: "center", paddingHorizontal: 20, borderRadius: radius.pill },
  tabOn: { backgroundColor: BRAND_GREEN },
  tabText: { fontFamily: font(600), fontSize: 14, color: colors.onSurface },
  close: { width: 44, height: 44, borderRadius: 22, backgroundColor: colors.surface, alignItems: "center", justifyContent: "center" },
  strip: { gap: spacing.md, paddingHorizontal: spacing.lg },
  box: { marginHorizontal: spacing.lg, gap: spacing.sm, backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.md },
  btn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8, minHeight: 48, borderRadius: radius.pill, backgroundColor: TITLE },
  btnText: { fontFamily: font(600), fontSize: 15, color: "#fff" },
  how: { fontFamily: font(400), fontSize: 13.5, lineHeight: 19, color: "#24332C", textAlign: "center" },
});
