// Themes of the Itinerari page (same ids as backend/percorsi.py)
export const THEMES = [
  { id: "wild", icon: "leaf-outline", color: "#0E7D6E" },
  { id: "letterari", icon: "book-outline", color: "#5B3A93" },
  { id: "storia", icon: "hourglass-outline", color: "#D10F6E" },
  { id: "arte", icon: "color-palette-outline", color: "#8E2A8C" },
  { id: "sapori", icon: "wine-outline", color: "#B0510A" },
  { id: "mare", icon: "boat-outline", color: "#0E7FA0" },
] as const;

export type ThemeId = (typeof THEMES)[number]["id"];

export type Percorso = {
  id: ThemeId;
  routes: { title: string; url: string }[];
  places: { id: string; name: string; city: string; description: string; source_name: string; source_url: string }[];
  links: { title: string; url: string; source: string }[];
};
