// LUMI design tokens - Sardinia-inspired earthy palette
// "Notte di stelle" theme: night-blue surfaces, sage green and gold accents
export const NIGHT = "#1E2A3A";
export const NIGHT_CARD = "#26354A";
export const NIGHT_RAISED = "#2B3A4E";
export const GOLD = "#F2D27A";
export const SAND = "#F6EFE3";

export const colors = {
  surface: NIGHT,
  onSurface: "#8EBCA4",
  surfaceSecondary: NIGHT_CARD,
  onSurfaceSecondary: "#8EBCA4",
  surfaceTertiary: NIGHT_RAISED,
  onSurfaceTertiary: "#DCE4EC",
  surfaceInverse: SAND,
  onSurfaceInverse: NIGHT,
  brand: "#8EBCA4",
  brandPrimary: "#8EBCA4",
  onBrandPrimary: NIGHT,
  brandSecondary: "#7DAF96",
  brandTertiary: "#2F4A44",
  onBrandTertiary: "#BEDCCD",
  success: "#6FAF84",
  onSuccess: NIGHT,
  warning: GOLD,
  onWarning: NIGHT,
  error: "#E07A6E",
  onError: NIGHT,
  info: "#DCE4EC",
  onInfo: NIGHT,
  border: "#34465E",
  borderStrong: "#4A5E78",
  divider: "#34465E",
  muted: "#9FB3C8",
  moodTradition: "#D9785F",
  moodWild: "#6FAF84",
  moodFood: "#C9707A",
  moodNightlife: GOLD,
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
export const BORDEAUX = "#E3A3A9"; // Sa Mesa accent, lightened for the night background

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
