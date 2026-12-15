import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";
import type { Lang } from "./i18n";

const API = process.env.EXPO_PUBLIC_BACKEND_URL as string;
const TOKEN_KEY = "lumi_token";
const LANG_KEY = "lumi_lang";

// "Continue with Google": the app talks directly to Google with our own OAuth client.
// Web only for now: the store apps will need their own client IDs.
const GOOGLE_CLIENT_ID = process.env.EXPO_PUBLIC_GOOGLE_CLIENT_ID || "";
export const GOOGLE_LOGIN_ENABLED = Platform.OS === "web" && !!GOOGLE_CLIENT_ID;
const GOOGLE_PENDING_KEY = "lumi_google_pending";

// Google comes back with the token in the URL hash. Read it as soon as the app loads,
// before the router changes the address, and remove it from the address bar.
function takeGoogleReturn(): { idToken: string; state: string } | null {
  if (!GOOGLE_LOGIN_ENABLED || typeof window === "undefined" || !window.location?.hash) return null;
  const params = new URLSearchParams(window.location.hash.slice(1));
  const idToken = params.get("id_token");
  const state = params.get("state");
  if (!state || !(idToken || params.get("error"))) return null;
  window.history.replaceState(window.history.state, "", window.location.pathname + window.location.search);
  return idToken ? { idToken, state } : null;
}
let googleReturn = takeGoogleReturn();

function randomToken(): string {
  const bytes = window.crypto.getRandomValues(new Uint8Array(32));
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

export type User = {
  id: string;
  email: string;
  name: string;
  role: "tourist" | "promoter" | "admin";
  language: string;
};

type Ctx = {
  user: User | null;
  token: string | null;
  lang: Lang;
  setLang: (l: Lang) => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string, role: "tourist" | "promoter") => Promise<void>;
  loginWithGoogle: () => Promise<void>;
  logout: () => Promise<void>;
  loading: boolean;
  apiFetch: (path: string, init?: RequestInit) => Promise<Response>;
  favEventIds: string[];
  favMesaIds: string[];
  isFavorite: (type: "event" | "mesa", id: string) => boolean;
  toggleFavorite: (type: "event" | "mesa", id: string) => Promise<void>;
  refreshFavorites: () => Promise<void>;
  unreadCount: number;
  refreshNotifications: () => Promise<void>;
};

const AuthCtx = createContext<Ctx | null>(null);

async function storeGet(key: string): Promise<string | null> {
  if (Platform.OS === "web") return typeof localStorage !== "undefined" ? localStorage.getItem(key) : null;
  return await SecureStore.getItemAsync(key);
}
async function storeSet(key: string, val: string) {
  if (Platform.OS === "web") { if (typeof localStorage !== "undefined") localStorage.setItem(key, val); return; }
  await SecureStore.setItemAsync(key, val);
}
async function storeDel(key: string) {
  if (Platform.OS === "web") { if (typeof localStorage !== "undefined") localStorage.removeItem(key); return; }
  await SecureStore.deleteItemAsync(key);
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [lang, setLangState] = useState<Lang>("it");
  const [loading, setLoading] = useState(true);
  const [favEventIds, setFavEventIds] = useState<string[]>([]);
  const [favMesaIds, setFavMesaIds] = useState<string[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const apiFetch = useCallback(async (path: string, init: RequestInit = {}) => {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(init.headers as Record<string, string> || {}),
    };
    if (token) headers["Authorization"] = `Bearer ${token}`;
    return fetch(`${API}${path}`, { ...init, headers });
  }, [token]);

  const fetchMe = useCallback(async (tok: string) => {
    try {
      const r = await fetch(`${API}/api/auth/me`, { headers: { Authorization: `Bearer ${tok}` } });
      if (r.ok) {
        const u = await r.json();
        setUser(u);
      } else {
        await storeDel(TOKEN_KEY);
        setToken(null);
      }
    } catch { /* ignore */ }
  }, []);

  const finishGoogleLogin = useCallback(async (idToken: string, state: string) => {
    const saved = JSON.parse((await storeGet(GOOGLE_PENDING_KEY)) || "null");
    await storeDel(GOOGLE_PENDING_KEY);
    if (!saved || saved.state !== state) throw new Error("Google sign-in failed");
    const r = await fetch(`${API}/api/auth/google`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: idToken, nonce: saved.nonce }),
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      throw new Error(err.detail || "Google sign-in failed");
    }
    const data = await r.json();
    await storeSet(TOKEN_KEY, data.token);
    setToken(data.token);
    setUser(data.user);
  }, []);

  useEffect(() => {
    (async () => {
      const [tok, l] = await Promise.all([storeGet(TOKEN_KEY), storeGet(LANG_KEY)]);
      if (l === "it" || l === "en" || l === "de" || l === "fr" || l === "es") setLangState(l);

      // Coming back from Google: finish that login first
      if (googleReturn) {
        const { idToken, state } = googleReturn;
        googleReturn = null;
        try {
          await finishGoogleLogin(idToken, state);
          setLoading(false);
          return;
        } catch (e) { console.warn("Google sign-in failed", e); /* fall through to stored token */ }
      }

      if (tok) {
        setToken(tok);
        await fetchMe(tok);
      }
      setLoading(false);
    })();
  }, [fetchMe, finishGoogleLogin]);

  const login = async (email: string, password: string) => {
    const r = await fetch(`${API}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      throw new Error(err.detail || "Login failed");
    }
    const data = await r.json();
    await storeSet(TOKEN_KEY, data.token);
    setToken(data.token);
    setUser(data.user);
  };

  const register = async (email: string, password: string, name: string, role: "tourist" | "promoter") => {
    const r = await fetch(`${API}/api/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password, name, role }),
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      throw new Error(err.detail || "Register failed");
    }
    const data = await r.json();
    await storeSet(TOKEN_KEY, data.token);
    setToken(data.token);
    setUser(data.user);
  };

  const logout = async () => {
    await storeDel(TOKEN_KEY);
    setToken(null);
    setUser(null);
  };

  const loginWithGoogle = useCallback(async () => {
    if (!GOOGLE_LOGIN_ENABLED) throw new Error("Google sign-in not available");
    const state = randomToken();
    const nonce = randomToken();
    await storeSet(GOOGLE_PENDING_KEY, JSON.stringify({ state, nonce }));
    const params = new URLSearchParams({
      client_id: GOOGLE_CLIENT_ID,
      redirect_uri: window.location.origin + "/",
      response_type: "id_token",
      scope: "openid email profile",
      prompt: "select_account",
      state,
      nonce,
    });
    window.location.assign(`https://accounts.google.com/o/oauth2/v2/auth?${params}`);
  }, []);

  const setLang = async (l: Lang) => {
    setLangState(l);
    await storeSet(LANG_KEY, l);
  };

  const refreshFavorites = useCallback(async () => {
    if (!token) { setFavEventIds([]); setFavMesaIds([]); return; }
    try {
      const r = await fetch(`${API}/api/me/favorites`, { headers: { Authorization: `Bearer ${token}` } });
      if (r.ok) {
        const d = await r.json();
        setFavEventIds(d.event_ids || []);
        setFavMesaIds(d.mesa_ids || []);
      }
    } catch { /* ignore */ }
  }, [token]);

  useEffect(() => { refreshFavorites(); }, [refreshFavorites]);

  const refreshNotifications = useCallback(async () => {
    if (!token) { setUnreadCount(0); return; }
    try {
      const r = await fetch(`${API}/api/me/notifications`, { headers: { Authorization: `Bearer ${token}` } });
      if (r.ok) { const d = await r.json(); setUnreadCount(d.unread || 0); }
    } catch { /* ignore */ }
  }, [token]);

  useEffect(() => { refreshNotifications(); }, [refreshNotifications]);

  const isFavorite = (type: "event" | "mesa", id: string) =>
    type === "event" ? favEventIds.includes(id) : favMesaIds.includes(id);

  const toggleFavorite = async (type: "event" | "mesa", id: string) => {
    if (!token) return;
    const currently = isFavorite(type, id);
    // optimistic update
    if (type === "event") {
      setFavEventIds((p) => currently ? p.filter((x) => x !== id) : [...p, id]);
    } else {
      setFavMesaIds((p) => currently ? p.filter((x) => x !== id) : [...p, id]);
    }
    try {
      if (currently) {
        await fetch(`${API}/api/me/favorites/${type}/${id}`, { method: "DELETE", headers: { Authorization: `Bearer ${token}` } });
      } else {
        await fetch(`${API}/api/me/favorites`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify({ item_type: type, item_id: id }) });
      }
    } catch { /* ignore, will resync on refresh */ }
  };

  return (
    <AuthCtx.Provider value={{ user, token, lang, setLang, login, register, loginWithGoogle, logout, loading, apiFetch, favEventIds, favMesaIds, isFavorite, toggleFavorite, refreshFavorites, unreadCount, refreshNotifications }}>
      {children}
    </AuthCtx.Provider>
  );
};

export const useAuth = () => {
  const c = useContext(AuthCtx);
  if (!c) throw new Error("useAuth must be used inside AuthProvider");
  return c;
};

export const API_URL = API;
