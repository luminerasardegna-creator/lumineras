// Notifications on the phone (Web Push): the browser receives them through public/sw.js, also with LUMI closed.
import { Platform } from "react-native";

const API = process.env.EXPO_PUBLIC_BACKEND_URL;
const OFF = "lumi_push_off";      // turned off by hand: never turned on again by itself
type Msg = { type: "arrived" } | { type: "open"; id?: string; url: string };
export type PushState = "none" | "ask" | "blocked" | "off" | "on";

export const canPush = () => Platform.OS === "web" && typeof window !== "undefined" && "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

const get = (k: string) => { try { return localStorage.getItem(k); } catch { return null; } };
const set = (k: string, v: string | null) => { try { if (v) localStorage.setItem(k, v); else localStorage.removeItem(k); } catch { /* private window */ } };

const send = (path: string, token: string, body?: unknown) => fetch(`${API}${path}`, {
  method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify(body ?? {}),
});

const registration = async () => (canPush() ? (await navigator.serviceWorker.getRegistration("/")) ?? null : null);
const subscription = async () => (await (await registration())?.pushManager.getSubscription()) ?? null;

function bytes(key: string) {
  const s = atob(key.replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(s, (c) => c.charCodeAt(0));
}

export async function pushState(): Promise<PushState> {
  if (!canPush()) return "none";
  if (Notification.permission === "denied") return "blocked";
  if (Notification.permission === "default") return "ask";
  return (await subscription()) ? "on" : "off";
}

async function connect(token: string) {
  await navigator.serviceWorker.register("/sw.js", { updateViaCache: "none" });
  const reg = await navigator.serviceWorker.ready;
  let sub = await reg.pushManager.getSubscription();
  if (!sub) {
    const r = await fetch(`${API}/api/push/key`);
    if (!r.ok) throw new Error("push key");
    sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes((await r.json()).key) });
  }
  const { endpoint, keys } = sub.toJSON();
  const r = await send("/api/me/push", token, { endpoint, keys });
  if (!r.ok) { await sub.unsubscribe(); throw new Error("push save"); }
}

/** From the button: the browser shows its question only after a tap. */
export async function turnOn(token: string): Promise<PushState> {
  if ((await Notification.requestPermission()) === "granted") { await connect(token); set(OFF, null); }
  return pushState();
}

export async function turnOff(token: string): Promise<PushState> {
  set(OFF, "1");
  await releasePhone(token);
  return pushState();
}

/** At every login: a phone that already said yes keeps receiving, for the person signed in now. */
export async function keepOn(token: string) {
  if (canPush() && Notification.permission === "granted" && !get(OFF)) await connect(token);
}

/** Logout: this phone must not show the notifications of who has left. */
export async function releasePhone(token: string | null) {
  try {
    const sub = await subscription();
    if (!sub) return;
    await sub.unsubscribe();
    if (token) await send("/api/me/push/off", token, { endpoint: sub.endpoint });
  } catch { /* the server forgets the phone at the first refused message */ }
}

export const testPush = async (token: string) => { const r = await send("/api/me/push/test", token); return r.ok && (await r.json()).sent > 0; };

/** The list has been opened: the same notifications leave the top of the phone too. */
export async function clearFromPhone() {
  try { (await (await registration())?.getNotifications())?.forEach((n) => n.close()); } catch { /* nothing to clear */ }
}

export function onPush(fn: (m: Msg) => void): () => void {
  if (!canPush()) return () => {};
  const listen = (e: MessageEvent) => { if (e.data?.type === "arrived" || e.data?.type === "open") fn(e.data); };
  navigator.serviceWorker.addEventListener("message", listen);
  return () => navigator.serviceWorker.removeEventListener("message", listen);
}
