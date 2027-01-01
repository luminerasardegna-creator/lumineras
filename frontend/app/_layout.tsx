import { LOGO_SMALL, NIGHT } from "@/src/theme";
import { Stack, usePathname } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { useEffect } from "react";
import { Image, LogBox, Platform } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { useIconFonts } from "@/src/hooks/use-icon-fonts";
import { useAppFonts } from "@/src/fonts";
import { AuthProvider } from "@/src/auth";
import { VisitTracker } from "@/src/VisitTracker";
import { PushBridge } from "@/src/PushBridge";
import RulesGate from "@/src/components/RulesGate";
import CrashGuard from "@/src/components/CrashGuard";
import { splashDone } from "@/src/splash";
import { rememberPage } from "@/src/after-login";

LogBox.ignoreAllLogs(true);

SplashScreen.preventAutoHideAsync();

export default function RootLayout() {
  const [iconLoaded, iconErr] = useIconFonts();
  const { loaded: appLoaded } = useAppFonts();
  const pathname = usePathname();

  useEffect(() => rememberPage(pathname), [pathname]);

  useEffect(() => {
    if ((iconLoaded || iconErr) && appLoaded) {
      SplashScreen.hideAsync();
    }
  }, [iconLoaded, iconErr, appLoaded]);

  // the opening picture leaves when the first page is drawn and its logo is ready
  const drawn = (iconLoaded || !!iconErr) && appLoaded && pathname !== "/";
  useEffect(() => {
    if (!drawn || Platform.OS !== "web") return;
    const wait = setTimeout(splashDone, 2500), uri = Image.resolveAssetSource?.(LOGO_SMALL)?.uri ?? LOGO_SMALL?.uri ?? LOGO_SMALL;
    Image.prefetch(uri).catch(() => {}).then(() => requestAnimationFrame(() => requestAnimationFrame(splashDone)));
    return () => clearTimeout(wait);
  }, [drawn]);

  if ((!iconLoaded && !iconErr) || !appLoaded) return null;

  return (
    <CrashGuard>
    <GestureHandlerRootView style={{ flex: 1 }}>
      <SafeAreaProvider>
        <AuthProvider>
          <VisitTracker />
          <PushBridge />
          <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: NIGHT } }}>
            <Stack.Screen name="(tabs)" />
            <Stack.Screen name="event/[id]" options={{ presentation: "card", animation: "slide_from_right" }} />
            <Stack.Screen name="auth" options={{ presentation: "modal", animation: "slide_from_bottom" }} />
            <Stack.Screen name="feste" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="itinerari" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="cultura" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="reset-password" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="admin" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="edit-event/[id]" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="create-event" options={{ presentation: "modal", animation: "slide_from_bottom" }} />
            <Stack.Screen name="create-mesa" options={{ presentation: "modal", animation: "slide_from_bottom" }} />
            <Stack.Screen name="mesa/[id]" options={{ presentation: "card", animation: "slide_from_right" }} />
            <Stack.Screen name="profilo-modifica" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="community" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="utente/[id]" options={{ presentation: "card", animation: "slide_from_right" }} />
            <Stack.Screen name="oggi/[zona]" options={{ presentation: "card", animation: "slide_from_right" }} />
            <Stack.Screen name="settimana/[zona]" options={{ presentation: "card", animation: "slide_from_right" }} />
            <Stack.Screen name="itinerario/[id]" options={{ presentation: "card", animation: "slide_from_right" }} />
            <Stack.Screen name="favorites" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="my-tables" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="museums" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="poi/[id]" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="admin-places" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="admin-screenshots" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="admin-leads" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="admin-visits" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="notifications" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="classifica" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="aziende" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="azienda/[id]" options={{ presentation: "card", animation: "slide_from_right" }} />
            <Stack.Screen name="missione" options={{ animation: "slide_from_right" }} />
            <Stack.Screen name="intro" options={{ animation: "fade", gestureEnabled: false }} />
            <Stack.Screen name="admin-reports" options={{ animation: "slide_from_right" }} />
          </Stack>
          <RulesGate />
        </AuthProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
    </CrashGuard>
  );
}
