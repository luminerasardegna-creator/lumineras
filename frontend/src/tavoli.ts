// Sa Mesa: what a table can say about itself. The keys are the same as in backend/server.py (MesaTheme, MesaLang).
import { t, type Lang } from "@/src/i18n";

export const THEMES = [
  { key: "sarda", icon: "restaurant-outline" },
  { key: "vino", icon: "wine-outline" },
  { key: "lingue", icon: "chatbubbles-outline" },
  { key: "cammini", icon: "leaf-outline" },
  { key: "musica", icon: "musical-notes-outline" },
  { key: "libri", icon: "book-outline" },
  { key: "giochi", icon: "dice-outline" },
  { key: "arrivi", icon: "sparkles-outline" },
] as const;

/** Every language is written in its own words. */
export const TABLE_LANGS: { key: string; label: string }[] = [
  { key: "it", label: "Italiano" }, { key: "sc", label: "Sardu" }, { key: "en", label: "English" },
  { key: "de", label: "Deutsch" }, { key: "fr", label: "Français" }, { key: "es", label: "Español" },
];

export const ICEBREAKERS = [1, 2, 3, 4, 5, 6, 7, 8].map((n) => `mesa_ice_${n}`);

export type TableWords = {
  restaurant_name: string; title?: string; theme?: string; languages?: string[];
  seats_total: number; seats_taken: number;
};

export const themeName = (lang: Lang, theme?: string) => (theme ? t(lang, `mesa_theme_${theme}`) : "");
export const themeIcon = (theme?: string) => THEMES.find((x) => x.key === theme)?.icon || "restaurant-outline";
/** What the table is called: its own name, or its theme, or the venue. */
export const tableName = (lang: Lang, m: TableWords) => m.title || themeName(lang, m.theme) || m.restaurant_name;
export const langNames = (keys?: string[]) => TABLE_LANGS.filter((l) => keys?.includes(l.key)).map((l) => l.label).join(", ");

export function seatsText(lang: Lang, m: TableWords): string {
  const left = m.seats_total - m.seats_taken;
  return left <= 0 ? t(lang, "mesa_full") : left === 1 ? t(lang, "mesa_left_one") : t(lang, "mesa_left").replace("{n}", String(left));
}

// The articles about Sa Mesa on the site (texts in sito/articoli), with the drawing that goes with each. Italian only for now.
const SITE = "https://luminerasardegna.it";
export const MESA_PAGE = `${SITE}/sa-mesa`;
export const ARTICLES = [
  { art: "sarda", url: `${SITE}/articoli/social-eating-sardegna`, title: "Social eating in Sardegna: come si cena con persone nuove" },
  { art: "lingue", url: `${SITE}/articoli/conoscere-persone-sardegna`, title: "Conoscere persone nuove in Sardegna: da dove cominciare" },
  { art: "arrivi", url: `${SITE}/articoli/viaggiare-da-soli-sardegna`, title: "Viaggiare da soli in Sardegna senza cenare sempre da soli" },
  { art: "vino", url: `${SITE}/articoli/feste-sardegna-mangiare-insieme`, title: "Feste in Sardegna dove si mangia tutti insieme" },
];
