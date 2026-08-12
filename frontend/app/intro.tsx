import React from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { Ionicons } from "@expo/vector-icons";
import * as SecureStore from "expo-secure-store";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, serifFont, oswald, LOGO, BRAND_GREEN } from "@/src/theme";

const INTRO_KEY = "lumi_intro_seen";

const WHAT =
  "Lumi è una Mappa turistica per una Sardegna sostenibile: scoprite la vera essenza della Sardegna attraverso un turismo responsabile che valorizzi il territorio e le comunità locali.";

const MISSION =
  "Lumineras significa Stelle luminose. È l'augurio che questo progetto trovi in voi la passione per gli stessi nostri valori, che insieme possiamo illuminare un nuovo cammino di consapevolezza ambientale, turistica, sociale. Crediamo in un turismo che arricchisce il viaggiatore e protegge la destinazione. Lumineras nasce per connetterti con l'anima autentica della Sardegna, promuovendo esperienze che rispettano la natura, valorizzano le tradizioni e sostengono le comunità locali.\n\nDalle spiagge incontaminate ai borghi nascosti, ti guidiamo alla scoperta di una bellezza fragile e preziosa, da vivere e preservare.";

async function setSeen() {
  try {
    if (Platform.OS === "web") { if (typeof localStorage !== "undefined") localStorage.setItem(INTRO_KEY, "1"); }
    else { await SecureStore.setItemAsync(INTRO_KEY, "1"); }
  } catch { /* ignore */ }
}

export default function IntroScreen() {
  const router = useRouter();
  const start = async () => { await setSeen(); router.replace("/(tabs)/discover"); };
  return (
    <SafeAreaView edges={["top", "bottom"]} style={styles.container} testID="intro-screen">
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <Image source={LOGO} style={styles.logo} contentFit="contain" />
        <Text style={styles.aboutTag}>ABOUT US</Text>

        <Text style={styles.what}>{WHAT}</Text>

        <View style={styles.divider} />

        <Text style={styles.missionTitle}>La Nostra Missione</Text>
        <Text style={styles.missionText}>{MISSION}</Text>

        <Pressable onPress={start} style={styles.cta} testID="intro-start">
          <Ionicons name="sparkles" size={18} color={colors.brandPrimary} />
          <Text style={styles.ctaText}>SCOPRI</Text>
          <Ionicons name="sparkles" size={18} color={colors.brandPrimary} />
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#EAF3EE" },
  content: { paddingHorizontal: spacing.xl, paddingTop: spacing.lg, paddingBottom: spacing.xxl, alignItems: "center", justifyContent: "center", flexGrow: 1 },
  logo: { width: 150, height: 150 },
  aboutTag: { fontFamily: oswald(700), fontSize: 22, letterSpacing: 4, color: BRAND_GREEN, textAlign: "center", marginTop: spacing.xs },
  what: { fontFamily: serifFont(), fontStyle: "italic", fontSize: 14, lineHeight: 22, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: spacing.md },
  divider: { width: 56, height: 3, borderRadius: 2, backgroundColor: BRAND_GREEN, marginVertical: spacing.lg },
  missionTitle: { fontFamily: oswald(600), fontSize: 20, letterSpacing: 1, color: BRAND_GREEN, textAlign: "center", marginBottom: spacing.sm, textTransform: "uppercase" },
  missionText: { fontFamily: font(400), fontSize: 13, lineHeight: 20, color: colors.onSurface, textAlign: "center" },
  cta: {
    flexDirection: "row", alignItems: "center", justifyContent: "center", gap: spacing.sm,
    backgroundColor: colors.surfaceSecondary, borderRadius: radius.pill,
    borderWidth: 2, borderColor: colors.brandPrimary,
    paddingVertical: 14, paddingHorizontal: spacing.xxl, marginTop: spacing.xl,
    boxShadow: "0px 4px 12px rgba(224,90,71,0.2)",
  },
  ctaText: { color: colors.brandPrimary, fontFamily: oswald(700), fontSize: 18, letterSpacing: 3 },
});
