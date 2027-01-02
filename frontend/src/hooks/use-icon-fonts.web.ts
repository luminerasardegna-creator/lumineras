// On the web the icons are declared in public/index.html (see scripts/fonts-web.py): a small file with the
// icons of the app, and the whole set only when one is missing there. The icon component must not fetch the
// whole set by itself, as it does when expo-font is present.
import "expo-font";
import { setDynamicLoadingEnabled } from "@react-native-vector-icons/common";

setDynamicLoadingEnabled(false);

export const useIconFonts = (): readonly [boolean, Error | null] => [true, null];
