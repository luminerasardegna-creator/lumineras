// LUMI design tokens - Sardinia-inspired earthy palette
export const colors = {
  surface: "#FAFAF7",
  onSurface: "#629983",
  surfaceSecondary: "#FFFFFF",
  onSurfaceSecondary: "#629983",
  surfaceTertiary: "#F0F0EA",
  onSurfaceTertiary: "#4A4A46",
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
  border: "#E6E6E1",
  borderStrong: "#CFCFC9",
  divider: "#E6E6E1",
  muted: "#8A8A85",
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
export const LOGO_URL =
  "https://customer-assets-gfyr7b9c.emergentagent.net/job_mood-tourism-hub/artifacts/5nhme7l8_LUMI%20%285%29.png";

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
