import * as Font from "expo-font";
import { useEffect, useState } from "react";

// Only two families: "Lumi Elegante" (Playfair Display SemiBold, and its italic, see theme.ts)
// for titles, Libre Franklin for everything else. Both SIL Open Font License, texts in assets/fonts.
const FONTS = {
  LumiElegante_600: require("../assets/fonts/LumiElegante-SemiBold.ttf"),
  LumiScritta_900: require("../assets/fonts/LumiScritta-Black.ttf"),   // Big Shoulders as on the site, only the letters of LUMI beside the island
  LumiCorsivo_600: require("../assets/fonts/LumiCorsivo-SemiBold.ttf"),
  LumiMotto_500: require("../assets/fonts/LumiMotto-Italic.ttf"),
  LumiTesto_400: require("../assets/fonts/LumiTesto-Regular.ttf"),
  LumiTesto_600: require("../assets/fonts/LumiTesto-SemiBold.ttf"),
  LumiTesto_500: require("../assets/fonts/LumiTesto-Medium.ttf"),
  LumiTitoli_900: require("../assets/fonts/LumiTitoli-Black.ttf"),   // Sa Mesa only (src/mesaTheme.ts): the letters of LUMI on the home, whole alphabet, and Nunito Sans
  LumiMesa_400: require("../assets/fonts/LumiMesa-Regular.ttf"),
  LumiMesa_700: require("../assets/fonts/LumiMesa-Bold.ttf"),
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
