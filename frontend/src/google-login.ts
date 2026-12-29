import { Platform } from "react-native";
import { safePage } from "./after-login";

// Direct Google login for the web app: we send the person to Google, which comes back to /auth with a signed token.
const PENDING_KEY = "lumi_google_login";
const MAX_AGE_MS = 15 * 60 * 1000;

type GoogleReturn = { idToken: string; nonce: string; failed: boolean; next: string };

function randomId(): string {
  const b = crypto.getRandomValues(new Uint8Array(24));
  return Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
}

export function startGoogleLogin(clientId: string, next = "") {
  const state = randomId();
  const nonce = randomId();
  // localStorage, not sessionStorage: an installed app may come back in another window
  localStorage.setItem(PENDING_KEY, JSON.stringify({ state, nonce, next, at: Date.now() }));
  const q = new URLSearchParams({
    client_id: clientId,
    redirect_uri: `${window.location.origin}/auth`,
    response_type: "id_token",
    scope: "openid email profile",
    prompt: "select_account",
    state,
    nonce,
  });
  window.location.href = `https://accounts.google.com/o/oauth2/v2/auth?${q}`;
}

function readReturn(): GoogleReturn | null {
  if (Platform.OS !== "web" || typeof window === "undefined" || window.location.pathname !== "/auth") return null;
  const p = new URLSearchParams(window.location.hash.slice(1));
  const idToken = p.get("id_token") || "";
  const error = p.get("error") || "";
  if (!idToken && !error) return null;
  // the token must not stay in the address bar or in the history
  window.history.replaceState(window.history.state, "", "/auth");
  let next = "";
  try {
    const pending = JSON.parse(localStorage.getItem(PENDING_KEY) || "null");
    localStorage.removeItem(PENDING_KEY);
    if (pending && pending.state === p.get("state")) next = safePage(pending.next);
    if (idToken && pending && pending.state === p.get("state") && Date.now() - pending.at < MAX_AGE_MS) {
      return { idToken, nonce: pending.nonce, failed: false, next };
    }
  } catch { /* storage blocked: treated as a failed login */ }
  // whoever pressed "cancel" on Google needs no error message
  return { idToken: "", nonce: "", failed: error !== "access_denied", next };
}

/** What Google sent back, read once at start-up, before the router changes the address. */
export const googleReturn = readReturn();
