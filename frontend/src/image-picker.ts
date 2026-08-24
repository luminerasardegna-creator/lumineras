import * as ImagePicker from "expo-image-picker";
import { Linking, Platform } from "react-native";

export type PickResult = { uri: string | null; blocked?: boolean; error?: string };

const API = process.env.EXPO_PUBLIC_BACKEND_URL;

export async function pickFromGallery(): Promise<PickResult> {
  const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
  if (!perm.granted) {
    return { uri: null, blocked: !perm.canAskAgain };
  }
  const res = await ImagePicker.launchImageLibraryAsync({
    mediaTypes: ["images"],
    allowsEditing: true,
    aspect: [16, 9],
    quality: 0.6,
  });
  if (res.canceled || !res.assets?.[0]) return { uri: null };
  return { uri: res.assets[0].uri };
}

export async function takePhoto(): Promise<PickResult> {
  const perm = await ImagePicker.requestCameraPermissionsAsync();
  if (!perm.granted) {
    return { uri: null, blocked: !perm.canAskAgain };
  }
  const res = await ImagePicker.launchCameraAsync({
    allowsEditing: true,
    aspect: [16, 9],
    quality: 0.6,
  });
  if (res.canceled || !res.assets?.[0]) return { uri: null };
  return { uri: res.assets[0].uri };
}

// Uploads a local image URI to object storage via the backend; returns a hosted absolute URL.
export async function uploadImage(uri: string, token: string | null): Promise<string | null> {
  try {
    const name = `photo_${Date.now()}.jpg`;
    const form = new FormData();
    if (Platform.OS === "web") {
      const blob = await (await fetch(uri)).blob();
      form.append("file", blob, name);
    } else {
      form.append("file", { uri, name, type: "image/jpeg" } as any);
    }
    const res = await fetch(`${API}/api/admin/upload-image`, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: form,
    });
    if (!res.ok) return null;
    const d = await res.json();
    return d.url ? `${API}${d.url}` : null;
  } catch {
    return null;
  }
}

export function openAppSettings() {
  Linking.openSettings();
}

export const cameraSupported = Platform.OS !== "web";
