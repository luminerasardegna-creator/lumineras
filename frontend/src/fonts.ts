import * as Font from "expo-font";
import { useEffect, useState } from "react";

// Global typography — Poppins only (local .ttf), as required by brand spec.
// Light (300), Regular (400) and Bold (700).
const FONTS = {
  Poppins_300: require("../assets/fonts/Poppins-Light.ttf"),
  Poppins_400: require("../assets/fonts/Poppins-Regular.ttf"),
  Poppins_700: require("../assets/fonts/Poppins-Bold.ttf"),
  // Gelasio SemiBold Italic (SIL Open Font License): only for the big title in the home banner
  Gelasio_600i: require("../assets/fonts/Gelasio-SemiBoldItalic.ttf"),
};

export function useAppFonts() {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  useEffect(() => {
    (async () => {
      try {
        await Font.loadAsync(FONTS as any);
        setLoaded(true);
      } catch (e) {
        setError(e as Error);
        setLoaded(true); // fall through, use system font
      }
    })();
  }, []);
  return { loaded, error };
}
