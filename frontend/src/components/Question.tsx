import React from "react";
import { Modal, ScrollView, StyleSheet, Text, View } from "react-native";
import { colors, font, INK, radius, spacing, titleFont } from "@/src/theme";

/** A question over the page: title, text, then whatever the caller puts in it. */
export default function Question({ visible, onClose, title, text, children, testID }: {
  visible: boolean; onClose: () => void; title: string; text?: string; children: React.ReactNode; testID?: string;
}) {
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.shade}>
        <View style={styles.card} testID={testID}>
          <ScrollView contentContainerStyle={{ gap: spacing.md }} keyboardShouldPersistTaps="handled">
            <Text style={styles.title}>{title}</Text>
            {!!text && <Text style={styles.text}>{text}</Text>}
            {children}
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

export const sheet = StyleSheet.create({
  main: { minHeight: 48, borderRadius: radius.pill, backgroundColor: colors.brandPrimary, alignItems: "center", justifyContent: "center", paddingHorizontal: spacing.lg },
  mainText: { fontFamily: font(600), fontSize: 15, color: colors.onBrandPrimary },
  other: { minHeight: 48, borderRadius: radius.pill, borderWidth: 1, borderColor: colors.borderStrong, alignItems: "center", justifyContent: "center", paddingHorizontal: spacing.lg },
  otherText: { fontFamily: font(500), fontSize: 15, color: colors.onSurface, textAlign: "center" },
  error: { fontFamily: font(500), fontSize: 14, color: colors.error },
});

const styles = StyleSheet.create({
  shade: { flex: 1, backgroundColor: "rgba(20,58,104,0.55)", alignItems: "center", justifyContent: "center", padding: spacing.lg },
  card: { width: "100%", maxWidth: 440, maxHeight: "90%", backgroundColor: colors.surface, borderRadius: radius.lg, padding: spacing.xl },
  title: { fontFamily: titleFont(700), fontSize: 24, lineHeight: 30, color: INK },
  text: { fontFamily: font(400), fontSize: 15, lineHeight: 22, color: colors.onSurface },
});
