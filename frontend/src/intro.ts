import { Platform } from "react-native";
import * as SecureStore from "expo-secure-store";

// The welcome screen is shown only once per visitor (per browser or phone).
const INTRO_KEY = "lumi_intro_seen";

export async function getIntroSeen(): Promise<boolean> {
  try {
    if (Platform.OS === "web") return typeof localStorage !== "undefined" && !!localStorage.getItem(INTRO_KEY);
    return !!(await SecureStore.getItemAsync(INTRO_KEY));
  } catch {
    return false;
  }
}

export async function setIntroSeen() {
  try {
    if (Platform.OS === "web") { if (typeof localStorage !== "undefined") localStorage.setItem(INTRO_KEY, "1"); }
    else { await SecureStore.setItemAsync(INTRO_KEY, "1"); }
  } catch { /* ignore */ }
}
