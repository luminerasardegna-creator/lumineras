import * as Font from "expo-font";
import { useEffect, useState } from "react";

// Only two families, as on the website: "Lumi Titoli" (Big Shoulders Black) for titles,
// Spline Sans Mono for everything else. Both SIL Open Font License, texts in assets/fonts.
const FONTS = {
  LumiTitoli_900: require("../assets/fonts/LumiTitoli-Black.ttf"),
  SplineMono_400: require("../assets/fonts/SplineSansMono-Regular.ttf"),
  SplineMono_700: require("../assets/fonts/SplineSansMono-Bold.ttf"),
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
