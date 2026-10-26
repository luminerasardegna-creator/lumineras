// Icon font loader for @react-native-vector-icons packages.
// - Expo Go (StoreClient): Metro's asset resolver can return 0-byte .ttf files
//   on Android, so fonts are loaded from the jsDelivr CDN instead.
// - Web: fonts are registered through expo-font from the packages' local .ttf.
// - Native dev/prod builds: autolinking bundles the fonts, so an empty map is
//   passed and useFonts resolves to [true, null] immediately.
// Font family keys must match each package's postScriptName/fontFileName.
// Usage: const [loaded, error] = useIconFonts();

import Constants, { ExecutionEnvironment } from "expo-constants";
import { Platform } from "react-native";
import { useFonts } from "expo-font";

const ICON_VECTOR_VERSION = "14.0.0"; // must match @react-native-vector-icons/* in package.json

const cdnMap = (): Record<string, string> => ({
  Ionicons: `https://cdn.jsdelivr.net/npm/@react-native-vector-icons/ionicons@${ICON_VECTOR_VERSION}/fonts/Ionicons.ttf`,
  MaterialDesignIcons: `https://cdn.jsdelivr.net/npm/@react-native-vector-icons/material-design-icons@${ICON_VECTOR_VERSION}/fonts/MaterialDesignIcons.ttf`,
});

const localMap = (): Record<string, any> => ({
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  Ionicons: require("@react-native-vector-icons/ionicons/fonts/Ionicons.ttf"),
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  MaterialDesignIcons: require("@react-native-vector-icons/material-design-icons/fonts/MaterialDesignIcons.ttf"),
});

const fontMap = (): Record<string, any> => {
  if (Constants.executionEnvironment === ExecutionEnvironment.StoreClient) return cdnMap();
  if (Platform.OS === "web") return localMap();
  return {};
};

export const useIconFonts = (): readonly [boolean, Error | null] => useFonts(fontMap());
