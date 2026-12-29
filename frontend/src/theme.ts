// LUMI design tokens: bright colour blocks with the lights of the island ("lumi fluo").
// The same palette is in backend/fluo.py for the Instagram pictures.
export const INK = "#2A1850";     // night violet: island, bottom bar, strong text
export const LUCE = "#FFF27A";    // lamp yellow: only on INK, VIOLET or WINE, or as a background under INK
export const SEA = "#1CC4D8";     // cyan: sea, Map
export const LIME = "#B9E769";    // lime: page headers, under INK
export const WINE = "#D10F6E";    // fuchsia: main buttons, Sa Mesa, holidays (white or LUCE text)
export const VIOLET = "#5B3A93";  // violet: links, icons, Profile
export const VERDE = "#0E7D6E";   // sea green: free, success, nature
export const HEAD_SOFT = "#46306F"; // small text on LIME or SEA
export const ON_DARK = "#F1FAEF"; // body text on INK

const PALETTE = {
  name: "Lumi fluo", bg: "#F1FAEF", card: "#FFFFFF", raised: "#DDF1DC", text: INK, textSoft: "#51446F",
  accent: WINE, accentSoft: LUCE, onAccentSoft: INK, border: "#C6E3CC", muted: "#6D6189",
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
  borderStrong: "#9A86BE",
  divider: PALETTE.border,
  muted: PALETTE.muted,
  moodTradition: "#D9480F",
  moodWild: VERDE,
  moodFood: WINE,
  moodNightlife: "#7A3FC4",
  moodNewYear: "#B07700",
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
  regular: "SplineMono_400",
  medium: "SplineMono_400",
};

// Official LUMI logo (brand asset) — local file
export const LOGO = require("../assets/images/lumi-logo.png");

// New brand palette (RGB provided by the client)
export const BRAND_GREEN = VIOLET;       // links, icons, buttons with white text
export const BRAND_GREEN_MED = SEA;
export const BRAND_GREEN_LIGHT = PALETTE.raised;
// Bordeaux / red-wine accent (Sa Mesa)
export const BORDEAUX = WINE;

// ── Typography: "Lumi Titoli" (Big Shoulders Black, enlarged) for titles,
// Spline Sans Mono for everything else ──
export const font = (weight: 400 | 500 | 600 = 400) =>
  weight >= 600 ? "SplineMono_700" : "SplineMono_400";
export const titleFont = (_weight: 600 | 700 = 600) => "LumiTitoli_900";
export const monoFont = () => "SplineMono_500";
export const oswald = (_weight: 400 | 500 | 600 | 700 = 500) => "LumiTitoli_900";
export const displayFont = () => "LumiTitoli_900";
export const heroFont = () => "LumiTitoli_900";
export const brandFont = () => "LumiTitoli_900";
export const serifFont = () => "SplineMono_400";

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
      return "#0E7FA0";
    case "mood-kids":
      return "#D2620A";
    case "mood-cinema":
      return INK;
    default:
      return VIOLET;
  }
};
