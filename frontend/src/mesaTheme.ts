// The look of Sa Mesa only ("telaio": the looms of Sardinia, chosen by Lumi on 2 January 2027): the same names as
// src/theme.ts with other values, so the other sections do not change.
import * as base from "@/src/theme";

export const INK = "#0B332B";        // very dark green: strong text, and every text on yellow
export const WINE = "#0E4B3D";       // myrtle green: buttons with white text
export const BORDEAUX = WINE;        // titles, links, headers
export const TITLE = WINE;
export const BRAND_GREEN = WINE;     // chat bubbles and tabs
export const LUCE = "#FFEDB0";       // soft yellow: notices
export const LEMON = "#FFD23F";      // yellow: the main button of a page (INK text)
export const SOFT = "#E8F0E0";       // pale green: soft areas
export const PINK = "#FFE3EA";       // pale pink: free chairs, questions
export const FUCHSIA = "#B8365C";    // how many seats are left
export const ON_GREEN = "#CFEBDD";   // small text on the green header
export const PAGE = "#FFF9EC";

export const colors = {
  ...base.colors,
  surface: PAGE,
  onSurface: INK,
  onSurfaceSecondary: "#4C665D",
  surfaceTertiary: SOFT,
  onSurfaceTertiary: "#4C665D",
  surfaceInverse: INK,
  onSurfaceInverse: "#FFFFFF",
  brandPrimary: WINE,
  brandTertiary: LUCE,
  onBrandTertiary: INK,
  border: "#DDE5CF",
  divider: "#DDE5CF",
  muted: "#5A7168",
  moodFood: WINE,
};

// Letters: for the titles the same as the big LUMI on the home (Big Shoulders Display Black), Nunito Sans for the rest (both SIL Open Font License, texts in assets/fonts).
export const titleFont = (_weight?: number) => "LumiTitoli_900";
export const oswald = titleFont;
export const accentFont = titleFont;
export const font = (weight: 400 | 500 | 600 = 400) => (weight >= 500 ? "LumiMesa_700" : "LumiMesa_400");
export const mottoFont = () => "LumiMesa_400";
export const monoFont = () => "LumiMesa_700";

/** For the drop-down menus (src/components/DropMenu.tsx). */
export const MESA_TONE = { main: WINE, ink: INK, soft: SOFT, line: "#B9CDBD", font, title: titleFont };
