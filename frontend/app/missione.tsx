import React from "react";
import { View, Text, StyleSheet, ScrollView, Pressable } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { Image } from "expo-image";
import { Ionicons } from "@expo/vector-icons";
import { useRouter } from "expo-router";
import { colors, spacing, radius, font, titleFont, brandFont, serifFont, LOGO_URL, BRAND_GREEN } from "@/src/theme";

const TAGLINE =
  "Mappa turistica per una Sardegna sostenibile: scoprite la vera essenza della Sardegna attraverso un turismo responsabile che valorizzi il territorio e le comunità locali.";

const MISSION =
  "Lumineras significa Stelle luminose. È l'augurio che questo progetto trovi in voi la passione per gli stessi nostri valori, che insieme possiamo illuminare un nuovo cammino di consapevolezza ambientale, turistica, sociale. Crediamo in un turismo che arricchisce il viaggiatore e protegge la destinazione. Lumineras nasce per connetterti con l'anima autentica della Sardegna, promuovendo esperienze che rispettano la natura, valorizzano le tradizioni e sostengono le comunità locali.\n\nDalle spiagge incontaminate ai borghi nascosti, ti guidiamo alla scoperta di una bellezza fragile e preziosa, da vivere e preservare.";

export default function MissioneScreen() {
  const router = useRouter();
  return (
    <SafeAreaView edges={["top"]} style={styles.container} testID="missione-screen">
      <View style={styles.header}>
        <Pressable onPress={() => router.back()} style={styles.backBtn} testID="missione-back">
          <Ionicons name="chevron-back" size={24} color={colors.onSurface} />
        </Pressable>
      </View>
      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <Image source={{ uri: LOGO_URL }} style={styles.logo} contentFit="contain" />
        <Text style={styles.brand}>Lumi</Text>
        <Text style={styles.tagline}>{TAGLINE}</Text>

        <View style={styles.divider} />

        <Text style={styles.missionTitle}>La Nostra Missione</Text>
        <Text style={styles.missionText}>{MISSION}</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#EAF3EE" },
  header: { flexDirection: "row", alignItems: "center", paddingHorizontal: spacing.md, paddingVertical: spacing.sm },
  backBtn: { width: 40, height: 40, alignItems: "center", justifyContent: "center", borderRadius: 20 },
  content: { paddingHorizontal: spacing.xl, paddingBottom: spacing.xxxl, alignItems: "center" },
  logo: { width: 120, height: 120, marginTop: spacing.sm },
  brand: { fontFamily: brandFont(), fontSize: 44, color: BRAND_GREEN, letterSpacing: 2, marginTop: spacing.sm },
  tagline: { fontFamily: serifFont(), fontStyle: "italic", fontSize: 16, lineHeight: 26, color: colors.onSurfaceTertiary, textAlign: "center", marginTop: spacing.md },
  divider: { width: 60, height: 3, borderRadius: 2, backgroundColor: BRAND_GREEN, marginVertical: spacing.xl },
  missionTitle: { fontFamily: brandFont(), fontSize: 28, color: BRAND_GREEN, letterSpacing: 1, alignSelf: "flex-start", marginBottom: spacing.md },
  missionText: { fontFamily: font(400), fontSize: 15, lineHeight: 25, color: colors.onSurface },
});
