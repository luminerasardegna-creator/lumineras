// LUMI design tokens - Sardinia-inspired earthy palette
// Palette "Salvia e corallo" (C), chosen by Chiara: sage green is the main colour,
// terracotta is the warm accent (titles, pills), backgrounds are a light grey-green.
const PALETTE = {
  name: "Salvia e corallo", bg: "#E3EBE5", card: "#F1F5F2", raised: "#D6E0D9", text: "#24332C", textSoft: "#44514A",
  accent: "#C8694E", accentSoft: "#F4DCD2", onAccentSoft: "#8A3E27", border: "#CFDAD2", muted: "#7A867F",
};
export { PALETTE };
export const HERO_ART = require("../assets/images/hero-c-montagne.png");

// Names kept from the earlier "night" theme so the screens did not need rewriting:
// NIGHT = page background, NIGHT_CARD = cards, NIGHT_RAISED = raised areas,
// SAND = strong text, GOLD = the palette's second colour (accent).
export const NIGHT = PALETTE.bg;
export const NIGHT_CARD = PALETTE.card;
export const NIGHT_RAISED = PALETTE.raised;
export const GOLD = PALETTE.accent;
export const SAND = PALETTE.text;
// Titles use the palette's warm colour (terracotta in C); sage stays the main colour for buttons and text.
// deep terracotta of the home header band: titles and section lines use it too
export const TERRA_DEEP = "#7A2812";
export const TITLE = TERRA_DEEP;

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
// Big title in the home banner ("Eventi in Sardegna"): Gelasio italic.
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
