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

// Browser only: turns any photo the phone can show (iPhone HEIC included) into a light JPEG.
async function shrinkForWeb(uri: string): Promise<Blob> {
  const original = await (await fetch(uri)).blob();
  try {
    const img: any = new (window as any).Image();
    img.src = uri;
    await img.decode();
    const k = Math.min(1, 1600 / Math.max(img.naturalWidth, img.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(img.naturalWidth * k);
    canvas.height = Math.round(img.naturalHeight * k);
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
    const small: Blob | null = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.86));
    return small || original;
  } catch {
    return original;
  }
}

// Uploads a local image URI to object storage via the backend; returns a hosted absolute URL.
export async function uploadImage(uri: string, token: string | null): Promise<string | null> {
  try {
    const name = `photo_${Date.now()}.jpg`;
    const form = new FormData();
    if (Platform.OS === "web") {
      const blob = await shrinkForWeb(uri);
      form.append("file", blob, name);
    } else {
      form.append("file", { uri, name, type: "image/jpeg" } as any);
    }
    const res = await fetch(`${API}/api/upload-image`, {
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
