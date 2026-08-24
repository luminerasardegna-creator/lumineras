import React, { useState } from "react";
import { View, Text, StyleSheet, Modal, Pressable, Platform, Share, ActivityIndicator, Linking, Dimensions } from "react-native";
import * as FileSystem from "expo-file-system/legacy";
import * as Sharing from "expo-sharing";
import { Image } from "expo-image";
import { Ionicons } from "@expo/vector-icons";
import { font, spacing, radius, colors, BRAND_GREEN } from "@/src/theme";
import { t, Lang } from "@/src/i18n";

const API = process.env.EXPO_PUBLIC_BACKEND_URL;

type MesaLite = {
  id: string; restaurant_name: string;
  seats_taken: number; seats_total: number;
  datetime: string;
};

export default function MesaShareCard({ mesa, visible, onClose, lang }: {
  mesa: MesaLite | null; visible: boolean; onClose: () => void; lang: Lang | string;
}) {
  const [sharing, setSharing] = useState(false);

  if (!mesa) return null;
  const link = `${API}/api/share/mesa/${mesa.id}`;
  const cardUrl = `${API}/api/share/mesa/${mesa.id}/card.png`;

  const doShare = async () => {
    setSharing(true);
    const message = `🍽️ ${mesa.restaurant_name} · Sa Mesa LUMI\n${link}`;
    try {
      if (Platform.OS !== "web") {
        // download the rendered card and open the native share sheet (Instagram Stories, WhatsApp, ...)
        const dest = `${FileSystem.cacheDirectory}mesa-card-${mesa.id}.png`;
        const dl = await FileSystem.downloadAsync(cardUrl, dest);
        if (await Sharing.isAvailableAsync()) {
          await Sharing.shareAsync(dl.uri, { mimeType: "image/png", dialogTitle: "Sa Mesa · LUMI" });
        } else {
          await Share.share({ message, url: link, title: "Sa Mesa · LUMI" });
        }
      } else {
        const navAny: any = typeof navigator !== "undefined" ? navigator : null;
        try {
          const blob = await (await fetch(cardUrl)).blob();
          const file = new File([blob], "sa-mesa-lumi.png", { type: "image/png" });
          if (navAny?.canShare && navAny.canShare({ files: [file] })) {
            await navAny.share({ files: [file], title: "Sa Mesa · LUMI", text: message });
            return;
          }
        } catch { /* fall through */ }
        if (navAny?.share) await navAny.share({ title: "Sa Mesa · LUMI", text: message, url: link });
        else await Linking.openURL(`https://wa.me/?text=${encodeURIComponent(message)}`);
      }
    } catch { /* user cancelled */ }
    finally { setSharing(false); }
  };

  const cardW = Math.min(Dimensions.get("window").width - spacing.lg * 2, 320);

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <Pressable style={styles.backdrop} onPress={onClose} testID="mesa-sharecard-backdrop">
        <Pressable onPress={(e) => e.stopPropagation?.()} style={{ alignItems: "center", gap: spacing.lg }}>
          <Image
            source={{ uri: cardUrl }}
            style={{ width: cardW, height: cardW * 1.25, borderRadius: 24, backgroundColor: "#fff" }}
            contentFit="cover"
            transition={250}
            testID="mesa-sharecard"
          />
          <View style={{ flexDirection: "row", gap: spacing.md }}>
            <Pressable onPress={onClose} style={styles.closeBtn} testID="mesa-sharecard-close">
              <Ionicons name="close" size={18} color={colors.onSurface} />
              <Text style={styles.closeText}>{t(lang as Lang, "close")}</Text>
            </Pressable>
            <Pressable onPress={doShare} disabled={sharing} style={[styles.shareBtn, sharing && { opacity: 0.6 }]} testID="mesa-sharecard-share">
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

const styles = StyleSheet.create({
  backdrop: { flex: 1, backgroundColor: "rgba(28,28,26,0.6)", alignItems: "center", justifyContent: "center", padding: spacing.lg },
  closeBtn: { flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: spacing.lg, paddingVertical: 12, borderRadius: radius.pill, backgroundColor: colors.surfaceSecondary },
  closeText: { fontFamily: font(500), fontSize: 14, color: colors.onSurface },
  shareBtn: { flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: spacing.xl, paddingVertical: 12, borderRadius: radius.pill, backgroundColor: BRAND_GREEN },
  shareText: { fontFamily: font(600), fontSize: 14, color: "#fff" },
});
