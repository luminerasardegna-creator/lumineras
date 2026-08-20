// LUMI design tokens - Sardinia-inspired earthy palette
export const colors = {
  surface: "#FAFAF7",
  onSurface: "#1C1C1A",
  surfaceSecondary: "#FFFFFF",
  onSurfaceSecondary: "#1C1C1A",
  surfaceTertiary: "#F0F0EA",
  onSurfaceTertiary: "#4A4A46",
  surfaceInverse: "#1C1C1A",
  onSurfaceInverse: "#FAFAF7",
  brand: "#4B7A69",
  brandPrimary: "#4B7A69",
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
  medium: "Poppins_500",
};

// Official LUMI logo (brand asset) — local file
export const LOGO = require("../assets/images/lumi-logo.png");
export const LOGO_URL =
  "https://customer-assets-gfyr7b9c.emergentagent.net/job_mood-tourism-hub/artifacts/5nhme7l8_LUMI%20%285%29.png";

// Brand greens sampled from the LUMI logo
export const BRAND_GREEN = "#4B7A69";       // dark green — "LUMI" text
export const BRAND_GREEN_MED = "#7DAF96";   // medium green — circle
export const BRAND_GREEN_LIGHT = "#BEDCCD"; // light green — highlights
// Bordeaux / red-wine accent (Sa Mesa)
export const BORDEAUX = "#8A3A40";

// Body font: Poppins. Titles use titleFont (Raleway).
export const font = (weight: 400 | 500 | 600 = 400) =>
  weight === 600 ? "Poppins_600" : weight === 500 ? "Poppins_500" : "Poppins_400";

// Condensed display font: Oswald (chips, when-pills, Sa Mesa headings)
export const oswald = (weight: 400 | 500 | 600 | 700 = 500) => `Oswald_${weight}`;

// Brand/display font for titles & branding. Temporary free stand-in (Marcellus)
// for "Kompot Display" — swap the family here once the licensed font file is added.
export const displayFont = () => "Marcellus_400";

// Fixed brand claim (English slogan, not translated)
export const BRAND_CLAIM = "Light Up Your Island Days.";

// Titles / headings: Raleway
export const titleFont = (weight: 600 | 700 = 600) =>
  weight === 700 ? "Raleway_700" : "Raleway_600";

// Brand name "Lumi": Dosis ExtraBold (800)
export const brandFont = () => "Dosis_800";

// Tagline / mission accents: Amiri Bold Italic
export const serifFont = () => "Amiri_700_italic";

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
