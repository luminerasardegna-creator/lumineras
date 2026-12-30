import React from "react";
import { Modal, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, spacing, titleFont, INK } from "@/src/theme";

/** A panel that comes up from the bottom, with a title and a close button. */
export default function Sheet({ open, title, onClose, children, testID }: { open: boolean; title: string; onClose: () => void; children: React.ReactNode; testID?: string }) {
  const { height } = useWindowDimensions();
  return (
    <Modal visible={open} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.fill}>
        <Pressable style={[StyleSheet.absoluteFill, styles.back]} onPress={onClose} accessibilityLabel="×" testID={testID ? `${testID}-backdrop` : undefined} />
        <View style={[styles.sheet, { maxHeight: height * 0.8 }]} testID={testID}>
          <View style={styles.head}>
            <Text style={styles.title} accessibilityRole="header">{title}</Text>
            <Pressable onPress={onClose} style={styles.x} accessibilityLabel="Chiudi" testID={testID ? `${testID}-close` : undefined}><Ionicons name="close" size={26} color={INK} /></Pressable>
          </View>
          <ScrollView contentContainerStyle={styles.body} keyboardShouldPersistTaps="handled">{children}</ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, justifyContent: "flex-end", alignItems: "center" },
  back: { backgroundColor: "rgba(11,37,71,0.6)" },
  sheet: { width: "100%", maxWidth: 640, backgroundColor: colors.surfaceSecondary, borderTopLeftRadius: 22, borderTopRightRadius: 22, overflow: "hidden" },
  head: { flexDirection: "row", alignItems: "center", paddingLeft: spacing.lg, paddingRight: 6, paddingTop: 12, paddingBottom: 6 },
  title: { flex: 1, fontFamily: titleFont(), fontSize: 26, lineHeight: 30, color: INK },
  x: { width: 46, height: 46, alignItems: "center", justifyContent: "center" },
  body: { paddingHorizontal: spacing.lg, paddingBottom: spacing.xl },
});
