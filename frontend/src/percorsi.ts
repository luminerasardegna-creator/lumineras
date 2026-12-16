// Themes of the Itinerari page (same ids as backend/percorsi.py)
export const THEMES = [
  { id: "wild", icon: "leaf-outline", color: "#2E4D40" },
  { id: "letterari", icon: "book-outline", color: "#5B4B8A" },
  { id: "storia", icon: "hourglass-outline", color: "#7A2812" },
  { id: "arte", icon: "color-palette-outline", color: "#8A3B5B" },
  { id: "sapori", icon: "wine-outline", color: "#8A5A1F" },
  { id: "mare", icon: "boat-outline", color: "#2F5F80" },
] as const;

export type ThemeId = (typeof THEMES)[number]["id"];

export type Percorso = {
  id: ThemeId;
  routes: { title: string; url: string }[];
  places: { id: string; name: string; city: string; description: string; source_name: string; source_url: string }[];
  links: { title: string; url: string; source: string }[];
};
