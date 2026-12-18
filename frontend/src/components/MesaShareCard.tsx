import React, { useEffect, useRef, useState } from "react";
import { View, Text, StyleSheet, Modal, Pressable, Platform, Share, ActivityIndicator, Linking, Dimensions } from "react-native";
import * as FileSystem from "expo-file-system/legacy";
import * as Sharing from "expo-sharing";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { font, spacing, radius, colors, BRAND_GREEN, NIGHT_CARD, TITLE } from "@/src/theme";
import { t, Lang } from "@/src/i18n";

const API = process.env.EXPO_PUBLIC_BACKEND_URL;

export function ShareCardModal({ visible, onClose, lang, cardUrl, link, message, title, testPrefix, storyUrl, storyLink }: {
  visible: boolean; onClose: () => void; lang: Lang | string;
  cardUrl: string; link: string; message: string; title: string; testPrefix?: string;
  // vertical image + direct link to the event: they add the "share to your story" button (web app)
  storyUrl?: string; storyLink?: string;
}) {
  const [sharing, setSharing] = useState(false);
  const prefix = testPrefix || "mesa-sharecard";

  const doShare = async () => {
    setSharing(true);
    try {
      if (Platform.OS !== "web") {
        // download the rendered card and open the native share sheet (Instagram Stories, WhatsApp, ...)
        const dest = `${FileSystem.cacheDirectory}lumi-card-${Date.now()}.png`;
        const dl = await FileSystem.downloadAsync(cardUrl, dest);
        if (await Sharing.isAvailableAsync()) {
          await Sharing.shareAsync(dl.uri, { mimeType: "image/png", dialogTitle: title });
        } else {
          await Share.share({ message, url: link, title });
        }
      } else {
        const navAny: any = typeof navigator !== "undefined" ? navigator : null;
        try {
          const blob = await (await fetch(cardUrl)).blob();
          const file = new File([blob], "lumi-card.png", { type: "image/png" });
          if (navAny?.canShare && navAny.canShare({ files: [file] })) {
            await navAny.share({ files: [file], title, text: message });
            return;
          }
        } catch { /* fall through */ }
        if (navAny?.share) await navAny.share({ title, text: message, url: link });
        else await Linking.openURL(`https://wa.me/?text=${encodeURIComponent(message)}`);
      }
    } catch { /* user cancelled */ }
    finally { setSharing(false); }
  };

  const hasStory = Platform.OS === "web" && !!storyUrl && !!storyLink;
  const storyFile = useRef<File | null>(null);
  const [storyState, setStoryState] = useState<"loading" | "ready" | "failed">("loading");
  const [storyMsg, setStoryMsg] = useState<string | null>(null);

  const loadStory = async (alive: () => boolean = () => true) => {
    setStoryState("loading");
    try {
      // "reload": never an older copy kept by the phone (the poster may have just changed)
      const r = await fetch(storyUrl!, { cache: "reload" });
      if (!r.ok) throw new Error(String(r.status));
      const blob = await r.blob();
      if (!alive()) return;
      storyFile.current = new File([blob], "lumi-storia.jpg", { type: "image/jpeg" });
      setStoryState("ready");
    } catch { if (alive()) setStoryState("failed"); }
  };

  // The image is prepared as soon as the window opens: phones only allow sharing right after the tap
  useEffect(() => {
    if (!visible || !hasStory) return;
    let on = true;
    storyFile.current = null;
    setStoryMsg(null);
    loadStory(() => on);
    return () => { on = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [visible, hasStory, storyUrl]);

  const shareStory = async () => {
    const file = storyFile.current;
    if (!file) { setStoryMsg(t(lang as Lang, "story_fail")); if (storyState === "failed") loadStory(); return; }
    const nav: any = navigator;
    // not awaited: the share window must open directly from this tap
    nav.clipboard?.writeText?.(storyLink)?.catch?.(() => {});
    if (nav.canShare?.({ files: [file] })) {
      setStoryMsg(t(lang as Lang, "story_done"));
      try { await nav.share({ files: [file] }); } catch { /* closed by the person */ }
      return;
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(file);
    a.download = file.name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
    setStoryMsg(t(lang as Lang, "story_saved"));
  };

  const cardW = hasStory ? Math.min(Dimensions.get("window").width - spacing.lg * 2, 240) : Math.min(Dimensions.get("window").width - spacing.lg * 2, 320);

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <Pressable style={styles.backdrop} onPress={onClose} testID={`${prefix}-backdrop`}>
        <Pressable onPress={(e) => e.stopPropagation?.()} style={{ alignItems: "center", gap: spacing.lg }}>
          <Image
            source={{ uri: cardUrl }}
            style={{ width: cardW, height: cardW * 1.25, borderRadius: 24, backgroundColor: NIGHT_CARD }}
            contentFit="cover"
            transition={250}
            testID={prefix}
          />
          {hasStory && (
            <View style={styles.storyBox}>
              <Pressable onPress={shareStory} disabled={storyState === "loading"} style={styles.storyBtn} testID={`${prefix}-story`}>
                {storyState === "loading" ? <ActivityIndicator color="#fff" /> : (
                  <>
                    <Ionicons name="logo-instagram" size={20} color="#fff" />
                    <Text style={styles.shareText}>{t(lang as Lang, "story_btn")}</Text>
                  </>
                )}
              </Pressable>
              <Text style={styles.storyHow}>{storyMsg || t(lang as Lang, "story_how")}</Text>
              {storyMsg && (
                <Text style={styles.storyLink} selectable testID={`${prefix}-story-link`}>{t(lang as Lang, "story_link")} {storyLink}</Text>
              )}
            </View>
          )}
          <View style={{ flexDirection: "row", gap: spacing.md }}>
            <Pressable onPress={onClose} style={styles.closeBtn} testID={`${prefix}-close`}>
              <Ionicons name="close" size={18} color={colors.onSurface} />
              <Text style={styles.closeText}>{t(lang as Lang, "close")}</Text>
            </Pressable>
            <Pressable onPress={doShare} disabled={sharing} style={[styles.shareBtn, sharing && { opacity: 0.6 }]} testID={`${prefix}-share`}>
              {sharing ? <ActivityIndicator color="#fff" /> : (
                <>
                  <Ionicons name="share-social" size={18} color="#fff" />
                  <Text style={styles.shareText}>{t(lang as Lang, "share")}</Text>
                </>
              )}
            </Pressable>
          </View>
        </Pressable>
      </Pressable>
    </Modal>
  );
}

type MesaLite = {
  id: string; restaurant_name: string;
  seats_taken: number; seats_total: number;
  datetime: string;
};

export default function MesaShareCard({ mesa, visible, onClose, lang }: {
  mesa: MesaLite | null; visible: boolean; onClose: () => void; lang: Lang | string;
}) {
  if (!mesa) return null;
  const link = `${API}/api/share/mesa/${mesa.id}`;
  return (
    <ShareCardModal
      visible={visible}
      onClose={onClose}
      lang={lang}
      cardUrl={`${API}/api/share/mesa/${mesa.id}/card.png`}
      link={link}
      message={`🍽️ ${mesa.restaurant_name} · Sa Mesa LUMI\n${link}`}
      title="Sa Mesa · LUMI"
      testPrefix="mesa-sharecard"
      storyUrl={`${API}/api/share/mesa/${mesa.id}/story.jpg`}
      storyLink={typeof window !== "undefined" && window.location ? `${window.location.origin}/mesa/${mesa.id}` : undefined}
    />
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: "rgba(28,28,26,0.6)", alignItems: "center", justifyContent: "center", padding: spacing.lg },
  storyBox: { width: "100%", maxWidth: 340, gap: spacing.sm, backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.md },
  storyBtn: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8, minHeight: 48, borderRadius: radius.pill, backgroundColor: TITLE },
  storyHow: { fontFamily: font(400), fontSize: 13.5, lineHeight: 19, color: colors.onSurface, textAlign: "center" },
  storyLink: { fontFamily: font(400), fontSize: 11.5, lineHeight: 16, color: colors.onSurfaceTertiary, textAlign: "center" },
  closeBtn: { flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: spacing.lg, paddingVertical: 12, borderRadius: radius.pill, backgroundColor: colors.surfaceSecondary },
  closeText: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  shareBtn: { flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: spacing.xl, paddingVertical: 12, borderRadius: radius.pill, backgroundColor: BRAND_GREEN },
  shareText: { fontFamily: font(600), fontSize: 14, color: "#fff" },
});
