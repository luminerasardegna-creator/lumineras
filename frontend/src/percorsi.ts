// Themes of the Itinerari page (same ids as backend/percorsi.py)
export const THEMES = [
  { id: "wild", icon: "leaf-outline", color: "#0E7D6E" },
  { id: "letterari", icon: "book-outline", color: "#0A6875" },
  { id: "storia", icon: "hourglass-outline", color: "#1F5697" },
  { id: "arte", icon: "color-palette-outline", color: "#A63A5E" },
  { id: "sapori", icon: "wine-outline", color: "#A63A5E" },
  { id: "mare", icon: "boat-outline", color: "#0E7282" },
] as const;

export type ThemeId = (typeof THEMES)[number]["id"];

export type Percorso = {
  id: ThemeId;
  routes: { title: string; url: string }[];
  places: { id: string; name: string; city: string; description: string; source_name: string; source_url: string }[];
  links: { title: string; url: string; source: string }[];
};
