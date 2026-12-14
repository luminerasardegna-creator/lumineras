// LUMI design tokens - Sardinia-inspired earthy palette
// Three test palettes, all with sage green as the main colour.
// On the web the palette is chosen with ?tema=a|b|c in the address (remembered on this device);
// once Chiara picks one, DEFAULT_THEME becomes that letter and the switch can go.
type Palette = {
  name: string; bg: string; card: string; raised: string; text: string; textSoft: string;
  accent: string; accentSoft: string; onAccentSoft: string; border: string; muted: string; hero: any;
};
const PALETTES: Record<string, Palette> = {
  a: { name: "Macchia e terracotta", bg: "#F2EADB", card: "#FAF5EC", raised: "#E8DDC8", text: "#2E4D40", textSoft: "#4A4A46",
       accent: "#D98A5F", accentSoft: "#F1DCCB", onAccentSoft: "#8A4A2B", border: "#E0D4BD", muted: "#8A857A",
       hero: require("../assets/images/hero-a-nuraghe.png") },
  b: { name: "Salvia e mare", bg: "#E3EEF0", card: "#F1F7F8", raised: "#D6E6EA", text: "#1F4E63", textSoft: "#3F4F55",
       accent: "#2F6F8F", accentSoft: "#DCEBF2", onAccentSoft: "#1F4E63", border: "#D0E0E4", muted: "#7F8C88",
       hero: require("../assets/images/hero-b-mare.png") },
  c: { name: "Salvia e corallo", bg: "#E3EBE5", card: "#F1F5F2", raised: "#D6E0D9", text: "#24332C", textSoft: "#44514A",
       accent: "#C8694E", accentSoft: "#F4DCD2", onAccentSoft: "#8A3E27", border: "#CFDAD2", muted: "#7A867F",
       hero: require("../assets/images/hero-c-montagne.png") },
};
const DEFAULT_THEME = "c";
const pickTheme = (): string => {
  try {
    const w: any = typeof window !== "undefined" ? window : null;
    if (w && w.location) {
      const q = (new URLSearchParams(w.location.search).get("tema") || "").toLowerCase();
      if (PALETTES[q]) { try { w.localStorage?.setItem("lumi_tema", q); } catch {} return q; }
      const saved = w.localStorage?.getItem("lumi_tema");
      if (saved && PALETTES[saved]) return saved;
    }
  } catch {}
  return DEFAULT_THEME;
};
export const THEME_KEY = pickTheme();
export const PALETTE = PALETTES[THEME_KEY];
export const HERO_ART = PALETTE.hero;
export const THEME_CHOICES = Object.entries(PALETTES).map(([key, p]) => ({ key, name: p.name, bg: p.bg, accent: p.accent }));
// Test switch (web): remember the palette and reload the page with it.
export const switchTheme = (key: string) => {
  try {
    const w: any = typeof window !== "undefined" ? window : null;
    if (!w) return;
    try { w.localStorage?.setItem("lumi_tema", key); } catch {}
    w.location.href = `${w.location.pathname}?tema=${key}`;
  } catch {}
};

// Names kept from the earlier "night" theme so the screens did not need rewriting:
// NIGHT = page background, NIGHT_CARD = cards, NIGHT_RAISED = raised areas,
// SAND = strong text, GOLD = the palette's second colour (accent).
export const NIGHT = PALETTE.bg;
export const NIGHT_CARD = PALETTE.card;
export const NIGHT_RAISED = PALETTE.raised;
export const GOLD = PALETTE.accent;
export const SAND = PALETTE.text;
// Titles use the palette's warm colour (terracotta in C); sage stays the main colour for buttons and text.
export const TITLE = PALETTE.accent;

export const colors = {
  surface: PALETTE.bg,
  onSurface: "#629983",
  surfaceSecondary: PALETTE.card,
  onSurfaceSecondary: "#629983",
  surfaceTertiary: PALETTE.raised,
  onSurfaceTertiary: PALETTE.textSoft,
  surfaceInverse: "#1C1C1A",
  onSurfaceInverse: "#FAFAF7",
  brand: "#8EBCA4",
  brandPrimary: "#8EBCA4",
  onBrandPrimary: "#FFFFFF",
  brandSecondary: "#7DAF96",
  brandTertiary: "#BEDCCD",
  onBrandTertiary: "#2E4D40",
  success: "#4A7A59",
  onSuccess: "#FFFFFF",
  warning: "#DDA74F",
  onWarning: "#1C1C1A",
  error: "#B03A2E",
  onError: "#FFFFFF",
  info: "#4A4A46",
  onInfo: "#FFFFFF",
  border: PALETTE.border,
  borderStrong: "#CFCFC9",
  divider: PALETTE.border,
  muted: PALETTE.muted,
  moodTradition: "#C65A41",
  moodWild: "#3A6B4E",
  moodFood: "#8A3A40",
  moodNightlife: "#DDA74F",
};

export const spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  xxl: 32,
  xxxl: 48,
};

export const radius = {
  sm: 6,
  md: 12,
  lg: 20,
  pill: 999,
};

export const fonts = {
  regular: "Poppins_400",
  medium: "Poppins_400",
};

// Official LUMI logo (brand asset) — local file
export const LOGO = require("../assets/images/lumi-logo.png");

// New brand palette (RGB provided by the client)
export const BRAND_GREEN = "#629983";       // text / titles / menus
export const BRAND_GREEN_MED = "#8EBCA4";   // links / buttons
export const BRAND_GREEN_LIGHT = "#BEDCCD"; // light highlights
// Bordeaux / red-wine accent (Sa Mesa)
export const BORDEAUX = "#8A3A40";

// ── Global typography: Poppins ONLY (Light 300 / Regular 400 / Bold 700) ──
// Every helper below maps to Poppins so the whole app uses a single family.
// Body font.
export const font = (weight: 400 | 500 | 600 = 400) =>
  weight >= 600 ? "Poppins_700" : "Poppins_400";

// Small chips / condensed labels (previously Oswald).
export const oswald = (_weight: 400 | 500 | 600 | 700 = 500) => "Poppins_400";

// Display / branding font (previously Marcellus).
export const displayFont = () => "Poppins_300";

// Fixed brand claim (kept for backward compat; UI now uses localized i18n key).
export const BRAND_CLAIM = "Light Up Your Island Days.";

// Titles / headings (previously Raleway).
// Header tagline on the home ("Scopri gli eventi in Sardegna"): Gelasio italic.
export const heroFont = () => "Gelasio_600i";

export const titleFont = (_weight: 600 | 700 = 600) => "Poppins_700";

// Brand name "Lumi" (previously Dosis).
export const brandFont = () => "Poppins_700";

// Tagline / mission accents (previously Amiri).
export const serifFont = () => "Poppins_300";

export const moodColor = (moodId: string): string => {
  switch (moodId) {
    case "mood-tradition":
      return colors.moodTradition;
    case "mood-wild":
      return colors.moodWild;
    case "mood-food":
      return colors.moodFood;
    case "mood-nightlife":
      return colors.moodNightlife;
    default:
      return colors.brandPrimary;
  }
};
