import * as ImagePicker from "expo-image-picker";
import { Linking, Platform } from "react-native";

export type PickResult = { uri: string | null; blocked?: boolean; error?: string };

// Returns a data URI (base64) so the image renders in Expo preview/mobile.
export async function pickFromGallery(): Promise<PickResult> {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) {
    return { uri: null, blocked: !perm.canAskAgain };
  }
  const res = await ImagePicker.launchImageLibraryAsync({
    mediaTypes: ["images"],
    allowsEditing: true,
    aspect: [16, 9],
    quality: 0.5,
    base64: true,
  });
  if (res.canceled || !res.assets?.[0]) return { uri: null };
  const a = res.assets[0];
  if (a.base64) return { uri: `data:image/jpeg;base64,${a.base64}` };
  return { uri: a.uri };
}

export async function takePhoto(): Promise<PickResult> {
  const perm = await ImagePicker.requestCameraPermissionsAsync();
  if (!perm.granted) {
    return { uri: null, blocked: !perm.canAskAgain };
  }
  const res = await ImagePicker.launchCameraAsync({
    allowsEditing: true,
    aspect: [16, 9],
    quality: 0.5,
    base64: true,
  });
  if (res.canceled || !res.assets?.[0]) return { uri: null };
  const a = res.assets[0];
  if (a.base64) return { uri: `data:image/jpeg;base64,${a.base64}` };
  return { uri: a.uri };
}

export function openAppSettings() {
  Linking.openSettings();
}

export const cameraSupported = Platform.OS !== "web";
