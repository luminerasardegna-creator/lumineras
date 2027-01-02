// The colours of Sa Mesa only: the same names as src/theme.ts with warm values, so the other sections do not change.
import * as base from "@/src/theme";

export const INK = "#43101F";        // dark wine: strong text
export const WINE = "#C43722";       // coral red: main buttons (white text)
export const BORDEAUX = "#7B1E3A";   // wine: titles, links, headers
export const TITLE = BORDEAUX;
export const BRAND_GREEN = BORDEAUX; // chat bubbles and tabs
export const LUCE = "#FFE1A3";       // saffron, light
export const SAFFRON = "#F9B934";    // saffron: the button on the wine header (INK text)
export const ROSE = "#FFE3D6";       // light coral: soft areas
export const CORAL = "#E4523C";      // the wall of the drawings
export const PAGE = "#FFF7EE";

export const colors = {
  ...base.colors,
  surface: PAGE,
  onSurface: INK,
  onSurfaceSecondary: "#6B4049",
  surfaceTertiary: "#FBE9DA",
  onSurfaceTertiary: "#6B4049",
  surfaceInverse: INK,
  onSurfaceInverse: "#FFFFFF",
  brandPrimary: WINE,
  brandTertiary: LUCE,
  onBrandTertiary: INK,
  border: "#F1D9C6",
  divider: "#F1D9C6",
  muted: "#805961",
  moodFood: BORDEAUX,
};

/** For the drop-down menus (src/components/DropMenu.tsx). */
export const MESA_TONE = { main: BORDEAUX, ink: INK, soft: ROSE, line: "#DDB49F" };
