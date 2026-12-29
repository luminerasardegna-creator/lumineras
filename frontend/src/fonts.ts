import * as Font from "expo-font";
import { useEffect, useState } from "react";

// Poppins for text, "Lumi Titoli" (Big Shoulders Black, the lettering of the website) for titles,
// Spline Sans Mono for small labels. All SIL Open Font License, texts in assets/fonts.
const FONTS = {
  Poppins_300: require("../assets/fonts/Poppins-Light.ttf"),
  Poppins_400: require("../assets/fonts/Poppins-Regular.ttf"),
  Poppins_700: require("../assets/fonts/Poppins-Bold.ttf"),
  LumiTitoli_900: require("../assets/fonts/LumiTitoli-Black.ttf"),
  SplineMono_500: require("../assets/fonts/SplineSansMono-Medium.ttf"),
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
