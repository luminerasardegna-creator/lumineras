import React from "react";
import { Linking, Pressable, StyleSheet, Text, View } from "react-native";
import Ionicons from "@react-native-vector-icons/ionicons";
import { colors, font, radius, spacing } from "@/src/theme";

export type Sender = { name?: string; email?: string | null; whatsapp?: string | null };

/** Who sent an event and how to reach them. Only for the admin pages: these contacts are never public. */
export default function EventSender({ sender, title }: { sender?: Sender | null; title: string }) {
  if (!sender?.email && !sender?.whatsapp) return null;
  const hello = encodeURIComponent(`Ciao! Ti scrivo da LUMI per l'evento "${title}". `);
  return (
    <View style={styles.box} testID="event-sender">
      <Text style={styles.head}>Inserito da {sender.name || "un utente"}</Text>
      {sender.email ? (
        <Pressable onPress={() => Linking.openURL(`mailto:${sender.email}?subject=${encodeURIComponent(`LUMI: ${title}`)}&body=${hello}`)} style={styles.row} accessibilityRole="link" testID="sender-mail">
          <Ionicons name="mail-outline" size={18} color={colors.brandPrimary} />
          <Text style={styles.link}>{sender.email}</Text>
        </Pressable>
      ) : null}
      {sender.whatsapp ? (
        <Pressable onPress={() => Linking.openURL(`https://wa.me/${sender.whatsapp!.replace("+", "")}?text=${hello}`)} style={styles.row} accessibilityRole="link" testID="sender-whatsapp">
          <Ionicons name="logo-whatsapp" size={18} color={colors.brandPrimary} />
          <Text style={styles.link}>{sender.whatsapp}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  box: { backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border, borderRadius: radius.md, paddingHorizontal: spacing.md, paddingVertical: spacing.sm, marginTop: spacing.sm },
  head: { fontFamily: font(500), fontSize: 13, color: colors.onSurface },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.sm, minHeight: 40 },
  link: { flex: 1, fontFamily: font(500), fontSize: 14, color: colors.brandPrimary, textDecorationLine: "underline" },
});
