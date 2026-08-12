import React from "react";
import { View, Text, StyleSheet, ScrollView, Pressable, Platform } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import * as SecureStore from "expo-secure-store";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, brandFont, serifFont, LOGO_URL, BRAND_GREEN } from "@/src/theme";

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
        <Image source={{ uri: LOGO_URL }} style={styles.logo} contentFit="contain" />
        <Text style={styles.brand}>Lumi</Text>
        <Text style={styles.what}>{WHAT}</Text>

        <View style={styles.divider} />

        <Text style={styles.missionTitle}>La Nostra Missione</Text>
        <Text style={styles.missionText}>{MISSION}</Text>
      </ScrollView>
      <View style={styles.footer}>
        <Pressable onPress={start} style={styles.cta} testID="intro-start">
          <Text style={styles.ctaText}>Inizia</Text>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#EAF3EE" },
  content: { paddingHorizontal: spacing.xl, paddingTop: spacing.lg, paddingBottom: spacing.xl, alignItems: "center" },
  logo: { width: 130, height: 130 },
  brand: { fontFamily: brandFont(), fontSize: 48, color: BRAND_GREEN, letterSpacing: 2, marginTop: spacing.xs },
  what: { fontFamily: serifFont(), fontStyle: "italic", fontSize: 16, lineHeight: 26, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: spacing.md },
  divider: { width: 60, height: 3, borderRadius: 2, backgroundColor: BRAND_GREEN, marginVertical: spacing.xl },
  missionTitle: { fontFamily: brandFont(), fontSize: 28, color: BRAND_GREEN, letterSpacing: 1, alignSelf: "flex-start", marginBottom: spacing.md },
  missionText: { fontFamily: font(400), fontSize: 15, lineHeight: 25, color: colors.onSurface },
  footer: { paddingHorizontal: spacing.xl, paddingTop: spacing.sm, paddingBottom: spacing.md },
  cta: { backgroundColor: BRAND_GREEN, borderRadius: radius.pill, paddingVertical: 15, alignItems: "center" },
  ctaText: { color: "#fff", fontFamily: font(600), fontSize: 16, letterSpacing: 0.5 },
});
