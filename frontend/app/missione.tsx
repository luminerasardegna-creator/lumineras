import React from "react";
import { View, Text, StyleSheet, ScrollView, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { useRouter } from "expo-router";
import { colors, spacing, font, displayFont, LOGO, BRAND_GREEN, INK, LUCE, LIME, mottoFont } from "@/src/theme";
import { useAuth } from "@/src/auth";
import TitleText from "@/src/components/TitleText";
import { t } from "@/src/i18n";

export default function MissioneScreen() {
  const router = useRouter();
  const { lang } = useAuth();
  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="missione-screen">
      <View style={styles.header}>
        <Pressable onPress={() => (router.canGoBack() ? router.back() : router.replace("/discover"))} style={styles.backBtn} testID="missione-back">
          <Ionicons name="chevron-back" size={24} color={INK} />
        </Pressable>
      </View>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <Image source={LOGO} style={styles.logo} contentFit="contain" />
        <Text style={styles.tagline}>{t(lang, "mission_tagline")}</Text>

        <View style={styles.divider} />

        <TitleText style={styles.missionTitle}>{t(lang, "mission_title")}</TitleText>
        <Text style={styles.missionText}>{t(lang, "mission_body")}</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: colors.surface },
  header: { flexDirection: "row", alignItems: "center", paddingHorizontal: spacing.md, paddingVertical: 14, backgroundColor: LIME, borderBottomWidth: 1, borderBottomColor: "#E691A8" },
  backBtn: { width: 44, height: 44, alignItems: "center", justifyContent: "center", borderRadius: 20 },
  content: { paddingHorizontal: spacing.xl, paddingBottom: spacing.xxxl, alignItems: "center", width: "100%", maxWidth: 760, alignSelf: "center" },
  logo: { width: 150, height: 150, marginTop: spacing.xs },
  aboutTag: { fontFamily: displayFont(), fontSize: 20, letterSpacing: 4, color: BRAND_GREEN, textAlign: "center", marginTop: spacing.xs },
  tagline: { fontFamily: mottoFont(), fontSize: 16, lineHeight: 23, color: INK, textAlign: "center", marginTop: spacing.md },
  divider: { width: 60, height: 3, borderRadius: 2, backgroundColor: INK, marginVertical: spacing.lg },
  missionTitle: { fontFamily: displayFont(), fontSize: 34, lineHeight: 40, color: INK, textAlign: "center", marginBottom: spacing.md },
  missionText: { fontFamily: font(400), fontSize: 15, lineHeight: 23, color: INK, textAlign: "center" },
});
