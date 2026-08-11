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
  brand: "#E05A47",
  brandPrimary: "#E05A47",
  onBrandPrimary: "#FFFFFF",
  brandSecondary: "#F29C8B",
  brandTertiary: "#F9DED9",
  onBrandTertiary: "#8A2E1F",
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
  regular: "PlusJakarta_400",
  medium: "PlusJakarta_500",
};

// Official LUMINERAS logo (brand asset from lumineras.it)
export const LOGO_URL =
  "https://horizons-cdn.hostinger.com/28bf48cf-fa8a-4f88-92b6-ed7efa28549d/683820b4e65c7d4eb18f39d0124340fa.png";

export const font = (weight: 400 | 500 = 400) =>
  weight === 500 ? "PlusJakarta_500" : "PlusJakarta_400";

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
