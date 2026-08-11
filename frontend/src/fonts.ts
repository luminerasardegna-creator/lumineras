import * as Font from "expo-font";
import { useEffect, useState } from "react";

const FONT_URLS = {
  PlusJakarta_400:
    "https://fonts.gstatic.com/s/plusjakartasans/v9/LDIbaomQNQcsA88c7O9yZ4KMCoOg4IA6-91aHEjcWuA_qU79TA.ttf",
  PlusJakarta_500:
    "https://fonts.gstatic.com/s/plusjakartasans/v9/LDIbaomQNQcsA88c7O9yZ4KMCoOg4IA6-91aHEjcWuA_iE_9TA.ttf",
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
