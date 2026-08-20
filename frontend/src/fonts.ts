import * as Font from "expo-font";
import { useEffect, useState } from "react";

const FONT_URLS = {
  Poppins_400: "https://cdn.jsdelivr.net/fontsource/fonts/poppins@latest/latin-400-normal.ttf",
  Poppins_500: "https://cdn.jsdelivr.net/fontsource/fonts/poppins@latest/latin-500-normal.ttf",
  Poppins_600: "https://cdn.jsdelivr.net/fontsource/fonts/poppins@latest/latin-600-normal.ttf",
  Raleway_600: "https://cdn.jsdelivr.net/fontsource/fonts/raleway@latest/latin-600-normal.ttf",
  Raleway_700: "https://cdn.jsdelivr.net/fontsource/fonts/raleway@latest/latin-700-normal.ttf",
  Dosis_600: "https://cdn.jsdelivr.net/fontsource/fonts/dosis@latest/latin-600-normal.ttf",
  Dosis_800: "https://cdn.jsdelivr.net/fontsource/fonts/dosis@latest/latin-800-normal.ttf",
  Amiri_700_italic: "https://cdn.jsdelivr.net/fontsource/fonts/amiri@latest/latin-700-italic.ttf",
  Oswald_400: "https://cdn.jsdelivr.net/fontsource/fonts/oswald@latest/latin-400-normal.ttf",
  Oswald_500: "https://cdn.jsdelivr.net/fontsource/fonts/oswald@latest/latin-500-normal.ttf",
  Oswald_600: "https://cdn.jsdelivr.net/fontsource/fonts/oswald@latest/latin-600-normal.ttf",
  Oswald_700: "https://cdn.jsdelivr.net/fontsource/fonts/oswald@latest/latin-700-normal.ttf",
  Marcellus_400: "https://cdn.jsdelivr.net/fontsource/fonts/marcellus@latest/latin-400-normal.ttf",
};

export function useAppFonts() {
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  useEffect(() => {
    (async () => {
      try {
        await Font.loadAsync(FONT_URLS as any);
        setLoaded(true);
      } catch (e) {
        setError(e as Error);
        setLoaded(true); // fall through, use system font
      }
    })();
  }, []);
  return { loaded, error };
}
