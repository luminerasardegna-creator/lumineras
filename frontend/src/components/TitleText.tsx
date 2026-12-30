import React from "react";
import { Text, type TextProps } from "react-native";
import { accentFont } from "@/src/theme";

// Titles are in upright Playfair with their closing words in italics.
const ACCENTS = [
  "posto per posto", "in primo piano", "hai acceso", "attorno a te", "Capodanno", "per te", "Missione",
  "place by place", "events", "you lit up", "around you", "New Year", "for you", "Mission",
  "Ort für Ort", "im Fokus", "angezündet hast", "um dich gibt", "ins neue Jahr", "empfohlen",
  "lieu par lieu", "à la une", "avez allumé", "autour de toi", "Nouvel An", "pour vous",
  "lugar por lugar", "destacados", "encendido", "a tu alrededor", "Nochevieja", "para ti", "Misión",
];

export default function TitleText({ children, ...rest }: TextProps & { children: string }) {
  const accent = ACCENTS.find((a) => children.endsWith(a));
  if (!accent) return <Text {...rest}>{children}</Text>;
  return <Text {...rest}>{children.slice(0, -accent.length)}<Text style={{ fontFamily: accentFont() }}>{accent}</Text></Text>;
}
