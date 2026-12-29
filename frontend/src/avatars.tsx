import React from "react";
import { View, Text } from "react-native";
import { Image } from "expo-image";
import Ionicons from "@react-native-vector-icons/ionicons";

// Original Lumi avatars: a coloured badge with a symbol of the island, each one tied to a nickname theme.
export const AVATARS: { key: string; icon: string; bg: string; fg: string; name: string }[] = [
  { key: "luna", icon: "moon", bg: "#2E3A5C", fg: "#F3E3A1", name: "Lumiluna" },
  { key: "stella", icon: "star", bg: "#5B4B8A", fg: "#FFE08A", name: "Lumistella" },
  { key: "sole", icon: "sunny", bg: "#F2B33D", fg: "#7A2812", name: "Lusole" },
  { key: "mare", icon: "water", bg: "#2F7FA8", fg: "#E6F6FF", name: "Lumare" },
  { key: "onda", icon: "boat", bg: "#3A6B8C", fg: "#FFFFFF", name: "Lumonda" },
  { key: "pesce", icon: "fish", bg: "#4FA3A5", fg: "#FFFFFF", name: "Lumipesce" },
  { key: "mirto", icon: "leaf", bg: "#3F6B3A", fg: "#D8F0C8", name: "Lumirto" },
  { key: "fiore", icon: "flower", bg: "#C25B7A", fg: "#FFF0F5", name: "Lumifiore" },
  { key: "cuore", icon: "heart", bg: "#B33A3A", fg: "#FFE3E3", name: "Lumicuore" },
  { key: "vino", icon: "wine", bg: "#6B2340", fg: "#F7D7E3", name: "Luvinu" },
  { key: "musica", icon: "musical-notes", bg: "#24332C", fg: "#8CC7AA", name: "Lumimusica" },
  { key: "fuoco", icon: "bonfire", bg: "#7A2812", fg: "#FFC48A", name: "Lumifocu" },
  { key: "gatto", icon: "paw", bg: "#8A5A1F", fg: "#FBE7C6", name: "Lumigatto" },
  { key: "monte", icon: "triangle", bg: "#5E7D6B", fg: "#F1F5F2", name: "Lumimonte" },
  { key: "bussola", icon: "compass", bg: "#629983", fg: "#FFFFFF", name: "Lumiviaggio" },
  { key: "magia", icon: "sparkles", bg: "#C99A2E", fg: "#FFFFFF", name: "Lumiwow" },
];

export const INTERESTS: { key: string; it: string; en: string }[] = [
  { key: "live", it: "Musica dal vivo", en: "Live music" },
  { key: "sagre", it: "Sagre", en: "Food festivals" },
  { key: "tradizioni", it: "Tradizioni", en: "Traditions" },
  { key: "natura", it: "Natura e trekking", en: "Nature & hiking" },
  { key: "mare", it: "Mare", en: "Sea" },
  { key: "arte", it: "Arte e mostre", en: "Art & exhibitions" },
  { key: "cinema", it: "Cinema", en: "Cinema" },
  { key: "teatro", it: "Teatro", en: "Theatre" },
  { key: "food", it: "Buona cucina", en: "Good food" },
  { key: "vino", it: "Vino e birra", en: "Wine & beer" },
  { key: "night", it: "Serate e DJ set", en: "Nightlife" },
  { key: "kids", it: "Con i bambini", en: "With kids" },
  { key: "sport", it: "Sport", en: "Sport" },
  { key: "foto", it: "Fotografia", en: "Photography" },
  { key: "libri", it: "Libri", en: "Books" },
  { key: "artigianato", it: "Artigianato", en: "Crafts" },
  { key: "storia", it: "Storia e archeologia", en: "History" },
  { key: "viaggi", it: "Viaggi", en: "Travel" },
];

export const interestLabel = (key: string, lang: string) => {
  const it = INTERESTS.find((x) => x.key === key);
  return it ? (lang === "it" ? it.it : it.en) : key;
};

/** Profile photos are saved as an avatar key that starts with "foto-". */
export const isPhoto = (avatar?: string | null) => !!avatar && avatar.startsWith("foto-");
const photoUrl = (key: string) => `${process.env.EXPO_PUBLIC_BACKEND_URL}/api/files/lumi-sardegna/avatars/${key}.jpg`;

/** Round avatar: the person's photo, the chosen Lumi badge, or the first letter of the name when none was chosen. */
export function Avatar({ avatar, name, size = 40 }: { avatar?: string | null; name?: string; size?: number }) {
  if (avatar && isPhoto(avatar)) {
    return (
      <Image source={{ uri: photoUrl(avatar) }} style={{ width: size, height: size, borderRadius: size / 2, backgroundColor: "#DCE7DF" }} contentFit="cover" accessibilityLabel={name} />
    );
  }
  const a = AVATARS.find((x) => x.key === avatar);
  if (a) {
    return (
      <View style={{ width: size, height: size, borderRadius: size / 2, backgroundColor: a.bg, alignItems: "center", justifyContent: "center" }}>
        <Ionicons name={a.icon as any} size={size * 0.52} color={a.fg} />
      </View>
    );
  }
  return (
    <View style={{ width: size, height: size, borderRadius: size / 2, backgroundColor: "#629983", alignItems: "center", justifyContent: "center" }}>
      <Text style={{ color: "#fff", fontFamily: "SplineMono_700", fontSize: size * 0.42 }}>{(name || "?").charAt(0).toUpperCase()}</Text>
    </View>
  );
}
