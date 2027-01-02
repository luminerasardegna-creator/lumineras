import React from "react";
import { Image } from "expo-image";
import { WINE } from "@/src/mesaTheme";

// The small icons of Sa Mesa, as drawn by hand with a marker (made by scripts/mesa-art.py).
const SEGNI = {
  luogo: require("../../assets/images/mesa/segno-luogo.webp"),
  persona: require("../../assets/images/mesa/segno-persona.webp"),
  voci: require("../../assets/images/mesa/segno-voci.webp"),
  biglietto: require("../../assets/images/mesa/segno-biglietto.webp"),
  giorno: require("../../assets/images/mesa/segno-giorno.webp"),
  sedia: require("../../assets/images/mesa/segno-sedia.webp"),
  brindisi: require("../../assets/images/mesa/segno-brindisi.webp"),
  spesa: require("../../assets/images/mesa/segno-spesa.webp"),
  mappa: require("../../assets/images/mesa/segno-mappa.webp"),
  attesa: require("../../assets/images/mesa/segno-attesa.webp"),
};
export type SegnoName = keyof typeof SEGNI;

export default function Segno({ name, size = 20, color = WINE }: { name: SegnoName; size?: number; color?: string }) {
  return <Image source={SEGNI[name]} style={{ width: size, height: size }} contentFit="contain" tintColor={color} accessible={false} />;
}
