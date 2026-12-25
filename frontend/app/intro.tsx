import React, { useEffect, useState } from "react";
import { View, Text, StyleSheet, ScrollView, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";
import { Redirect, useRouter } from "expo-router";
import { colors, spacing, radius, font, oswald, displayFont, titleFont, LOGO, BRAND_GREEN } from "@/src/theme";

const GREEN = "#238659"; // same green as the logo
const INK = "#1E4D3A";
import { useAuth } from "@/src/auth";
import { getIntroSeen, setIntroSeen } from "@/src/intro";
import { t } from "@/src/i18n";

export default function IntroScreen() {
  const router = useRouter();
  const { lang } = useAuth();
  const [seen, setSeen] = useState<boolean | null>(null);
  // Marked as soon as it opens, so it does not come back for those who leave without tapping the button,
  // nor for those who reopen this address (saved page, tab left open).
  useEffect(() => {
    getIntroSeen().then((already) => {
      setSeen(already);
      if (!already) setIntroSeen();
    });
  }, []);
  const start = () => router.replace("/(tabs)/discover");

  if (seen === null) return <View style={styles.container} />;
  if (seen) return <Redirect href="/(tabs)/discover" />;
  return (
    <SafeAreaView edges={["top", "bottom"]} style={styles.container} testID="intro-screen">
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <Image source={LOGO} style={styles.logo} contentFit="contain" />
        <Text style={styles.sub}>{t(lang, "header_tagline")}</Text>

        <Text style={styles.what}>{t(lang, "mission_tagline")}</Text>

        <View style={styles.divider} />

        <Text style={styles.missionTitle}>{t(lang, "mission_title")}</Text>
        <Text style={styles.missionText}>{t(lang, "mission_body")}</Text>

        <Pressable onPress={start} style={styles.cta} testID="intro-start">
          <Ionicons name="sparkles" size={18} color="#FFFFFF" />
          <Text style={styles.ctaText}>SCOPRI</Text>
          <Ionicons name="sparkles" size={18} color="#FFFFFF" />
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#EAF3EE" },
  content: { paddingHorizontal: spacing.xl, paddingTop: spacing.lg, paddingBottom: spacing.xxl, alignItems: "center", justifyContent: "center", flexGrow: 1 },
  logo: { width: 150, height: 150 },
  sub: { fontFamily: titleFont(700), fontSize: 15, lineHeight: 21, letterSpacing: 2.5, color: GREEN, textAlign: "center", textTransform: "uppercase", marginTop: spacing.sm, maxWidth: 300 },
  aboutTag: { fontFamily: displayFont(), fontSize: 24, letterSpacing: 4, color: BRAND_GREEN, textAlign: "center", marginTop: spacing.xs },
  what: { fontFamily: font(400), fontSize: 14, lineHeight: 22, color: INK, textAlign: "center", marginTop: spacing.md },
  divider: { width: 56, height: 3, borderRadius: 2, backgroundColor: GREEN, marginVertical: spacing.lg },
  missionTitle: { fontFamily: displayFont(), fontSize: 22, letterSpacing: 1, color: GREEN, textAlign: "center", marginBottom: spacing.sm, textTransform: "uppercase" },
  missionText: { fontFamily: font(400), fontSize: 13, lineHeight: 20, color: INK, textAlign: "center" },
  cta: {
    flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm,
    backgroundColor: GREEN, borderRadius: radius.pill,
    borderWidth: 2, borderColor: GREEN,
    paddingVertical: 14, paddingHorizontal: spacing.xxl, marginTop: spacing.xl,
    boxShadow: "0px 4px 14px rgba(35,134,89,0.30)",
  },
  ctaText: { color: "#FFFFFF", fontFamily: oswald(700), fontSize: 18, letterSpacing: 3 },
});
