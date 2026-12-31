// LUMI design tokens: bright colour blocks with the lights of the island ("rosa e acqua").
// The same palette is in backend/fluo.py for the Instagram pictures.
export const INK = "#143A68";     // dark blue: strong text, bottom bar
export const LUCE = "#FFF0A6";    // lamp yellow: lights, only on blue or as a background under INK
export const SEA = "#7DC8C4";     // aqua: sea
export const LIME = "#FCEFF2";    // very pale pink: every page header, under INK
export const WINE = "#1F5697";    // blue: main buttons, holidays (white or LUCE text)
export const VIOLET = "#0A6875";  // deep teal: links, icons
export const VERDE = "#0E7D6E";   // sea green: free, success, nature
export const HEAD_SOFT = "#143A68"; // small text on the pink headers
export const ON_DARK = "#FDF0F3"; // body text on INK

const PALETTE = {
  name: "Elegante", bg: "#FFFCFB", card: "#FFFFFF", raised: "#EEF3E9", text: INK, textSoft: "#3F5578",
  accent: WINE, accentSoft: LUCE, onAccentSoft: INK, border: "#EADFE2", muted: "#5A6C88",
};
export { PALETTE };

// Names kept from the earlier themes so the screens did not need rewriting:
// NIGHT = page background, NIGHT_CARD = cards, NIGHT_RAISED = raised areas,
// SAND = strong text, GOLD = the palette's second colour (accent).
export const NIGHT = PALETTE.bg;
export const NIGHT_CARD = PALETTE.card;
export const NIGHT_RAISED = PALETTE.raised;
export const GOLD = PALETTE.accent;
export const SAND = PALETTE.text;
export const TERRA_DEEP = WINE;
export const TITLE = INK;

export const colors = {
  surface: PALETTE.bg,
  onSurface: INK,
  surfaceSecondary: PALETTE.card,
  onSurfaceSecondary: PALETTE.textSoft,
  surfaceTertiary: PALETTE.raised,
  onSurfaceTertiary: PALETTE.textSoft,
  surfaceInverse: INK,
  onSurfaceInverse: ON_DARK,
  brand: SEA,
  brandPrimary: WINE,
  onBrandPrimary: "#FFFFFF",
  brandSecondary: VIOLET,
  brandTertiary: LUCE,
  onBrandTertiary: INK,
  success: VERDE,
  onSuccess: "#FFFFFF",
  warning: "#E0A93B",
  onWarning: INK,
  error: "#B3261E",
  onError: "#FFFFFF",
  info: PALETTE.textSoft,
  onInfo: "#FFFFFF",
  border: PALETTE.border,
  borderStrong: "#7E9CC0",
  divider: PALETTE.border,
  muted: PALETTE.muted,
  moodTradition: "#A63A5E",
  moodWild: VERDE,
  moodFood: WINE,
  moodNightlife: "#3E5FA8",
  moodNewYear: "#8C3F63",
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
  md: 8,
  lg: 12,
  pill: 999,
};

export const fonts = {
  regular: "LumiTesto_400",
  medium: "LumiTesto_400",
};

// Official LUMI logo (brand asset) — local file
export const LOGO_SMALL = require("../assets/images/lumi-logo-outline.webp");   // header of the home
export const LOGO = require("../assets/images/lumi-logo.png");

// New brand palette (RGB provided by the client)
export const BRAND_GREEN = WINE;         // links, icons, buttons with white text
export const BRAND_GREEN_MED = SEA;
export const BRAND_GREEN_LIGHT = PALETTE.raised;
// Bordeaux / red-wine accent (Sa Mesa)
export const BORDEAUX = WINE;

// ── Typography: "Lumi Elegante" (Playfair Display SemiBold) for titles,
// Libre Franklin for everything else ──
export const font = (weight: 400 | 500 | 600 = 400) =>
  weight >= 600 ? "LumiTesto_600" : "LumiTesto_400";
export const titleFont = (_weight: 600 | 700 = 600) => "LumiElegante_600";
// Playfair upright and italic, same rule everywhere: page titles upright; the headings inside a page,
// the line under a title and the closing words of the home titles in italics.
export const accentFont = () => "LumiCorsivo_600";
export const mottoFont = () => "LumiMotto_500";
export const monoFont = () => "LumiTesto_500";
export const oswald = (_weight: 400 | 500 | 600 | 700 = 500) => "LumiElegante_600";
export const displayFont = () => "LumiElegante_600";
export const heroFont = () => "LumiElegante_600";
export const brandFont = () => "LumiElegante_600";
export const serifFont = () => "LumiTesto_400";

// Fixed brand claim (kept for backward compat; UI now uses localized i18n key).
export const BRAND_CLAIM = "Light Up Your Island Days.";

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
    case "mood-newyear":
      return colors.moodNewYear;
    case "mood-culture":
      return "#0E7282";
    case "mood-kids":
      return "#2B6FA8";
    case "mood-cinema":
      return INK;
    default:
      return VIOLET;
  }
};
