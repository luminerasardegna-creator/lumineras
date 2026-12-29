// LUMI design tokens: the look of luminerasardegna.it ("lumi accesi").
// Sea green and light green for the pages, night green for bars and buttons,
// lamp yellow for what is lit (selected, numbers, titles on dark), wine for Sa Mesa and the holidays.
export const INK = "#0D2A1F";     // night green: bars, buttons, strong text
export const LUCE = "#FFF0A6";    // lamp yellow: only on INK or WINE, or as a background under INK
export const SEA = "#5FA884";     // sea green
export const WINE = "#6F1F33";    // Sa Mesa, holidays
export const ON_DARK = "#E6F2E4"; // body text on INK

const PALETTE = {
  name: "Lumi accesi", bg: "#E6F2E4", card: "#F7FBF4", raised: "#CFE3D3", text: INK, textSoft: "#34503F",
  accent: WINE, accentSoft: LUCE, onAccentSoft: INK, border: "#B5CFBE", muted: "#55705F",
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
  brandPrimary: INK,
  onBrandPrimary: LUCE,
  brandSecondary: "#1F5C42",
  brandTertiary: LUCE,
  onBrandTertiary: INK,
  success: "#2F6B49",
  onSuccess: "#FFFFFF",
  warning: "#E0A93B",
  onWarning: INK,
  error: "#A32A24",
  onError: "#FFFFFF",
  info: PALETTE.textSoft,
  onInfo: "#FFFFFF",
  border: PALETTE.border,
  borderStrong: "#8FB39C",
  divider: PALETTE.border,
  muted: PALETTE.muted,
  moodTradition: "#C65A41",
  moodWild: "#3A6B4E",
  moodFood: "#8A3A40",
  moodNightlife: "#DDA74F",
  moodNewYear: "#C99A2E",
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
export const BRAND_GREEN = "#1F5C42";       // links, icons, buttons with white text
export const BRAND_GREEN_MED = SEA;
export const BRAND_GREEN_LIGHT = PALETTE.raised;
// Bordeaux / red-wine accent (Sa Mesa)
export const BORDEAUX = WINE;

// ── Typography: "Lumi Titoli" (Big Shoulders Black, enlarged) for titles, Poppins for text,
// Spline Sans Mono for small labels ──
export const font = (weight: 400 | 500 | 600 = 400) =>
  weight >= 600 ? "Poppins_700" : "Poppins_400";
export const titleFont = (_weight: 600 | 700 = 600) => "LumiTitoli_900";
export const monoFont = () => "SplineMono_500";
export const oswald = (_weight: 400 | 500 | 600 | 700 = 500) => "LumiTitoli_900";
export const displayFont = () => "LumiTitoli_900";
export const heroFont = () => "LumiTitoli_900";
export const brandFont = () => "LumiTitoli_900";
export const serifFont = () => "Poppins_300";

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
      return "#3A6B8C";
    case "mood-kids":
      return "#E0913A";
    default:
      return colors.brandPrimary;
  }
};
