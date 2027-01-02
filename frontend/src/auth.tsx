import { onPush, releasePhone } from "@/src/push";
import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import * as SecureStore from "expo-secure-store";
import * as WebBrowser from "expo-web-browser";
import * as Linking from "expo-linking";
import { Platform } from "react-native";
import type { Lang } from "./i18n";
import { googleReturn, startGoogleLogin } from "./google-login";

WebBrowser.maybeCompleteAuthSession();

const API = process.env.EXPO_PUBLIC_BACKEND_URL as string;
const TOKEN_KEY = "lumi_token";
const LANG_KEY = "lumi_lang";

// guard so the same one-time session_id is never exchanged twice
const processedSessions = new Set<string>();
function extractSessionId(url: string | null | undefined): string | null {
  if (!url) return null;
  const m = url.match(/[?#&]session_id=([^&#]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

export type User = {
  id: string;
  email: string;
  name: string;
  role: "tourist" | "promoter" | "admin";
  language: string;
  rules_ok?: boolean;   // accepted the rules in force
  adult_ok?: boolean;   // said to be at least 18: the assistant asks for it
};

type Ctx = {
  user: User | null;
  token: string | null;
  lang: Lang;
  setLang: (l: Lang) => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string, role: "tourist" | "promoter", acceptRules: boolean) => Promise<void>;
  consent: (what: { rules?: boolean; adult?: boolean }) => Promise<boolean>;
  loginWithGoogle: (next?: string) => Promise<void>;
  googleFailed: boolean;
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

/** A refused login or registration: `key` is the sentence to show (src/i18n.ts). */
export class AuthError extends Error {
  key: string;
  constructor(key: string, detail?: unknown) {
    super(typeof detail === "string" ? detail : "");
    this.key = key;
  }
}

const isLang = (v: string | null): v is Lang => v === "it" || v === "en" || v === "de" || v === "fr" || v === "es";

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
  const [googleFailed, setGoogleFailed] = useState(false);
  const [favEventIds, setFavEventIds] = useState<string[]>([]);
  const [favMesaIds, setFavMesaIds] = useState<string[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const apiFetch = useCallback(async (path: string, init: RequestInit = {}) => {
    const headers: Record<string, string> = {
      // only with a body: on a plain reading it makes the browser ask permission first, one more trip for every call
      ...(init.body ? { "Content-Type": "application/json" } : {}),
      ...(init.headers as Record<string, string> || {}),
    };
    if (token) headers["Authorization"] = `Bearer ${token}`;
    // the events of the home, already asked by public/index.html while the code was arriving
    const early = Platform.OS === "web" && !init.method ? (window as any).lumiEarly : null;
    if (early && early.url === `${API}${path}`) {
      (window as any).lumiEarly = null;
      const r: Response | null = await early.answer;
      if (r?.ok) return r;
    }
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

  const exchangeSession = useCallback(async (sid: string) => {
    const r = await fetch(`${API}/api/auth/session`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sid }),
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

  const exchangeGoogle = useCallback(async (idToken: string, nonce: string) => {
    const r = await fetch(`${API}/api/auth/google`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: idToken, nonce }),
    });
    if (!r.ok) throw new Error("Google sign-in failed");
    const data = await r.json();
    await storeSet(TOKEN_KEY, data.token);
    setToken(data.token);
    setUser(data.user);
  }, []);

  useEffect(() => {
    let sub: { remove: () => void } | undefined;
    (async () => {
      const [tok, l] = await Promise.all([storeGet(TOKEN_KEY), storeGet(LANG_KEY)]);
      // links from the website carry the visitor's language (?lang=de): it becomes the app's language
      const asked = Platform.OS === "web" && typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("lang") : null;
      if (isLang(asked)) { setLangState(asked); await storeSet(LANG_KEY, asked); }
      else if (isLang(l)) setLangState(l);
      else if (Platform.OS === "web" && typeof navigator !== "undefined") {
        // first visit: the language of the phone, like on the website (Sardinian reads Italian, any other language English)
        const codes = (navigator.languages?.length ? navigator.languages : [navigator.language || "it"]).map((x) => x.slice(0, 2).toLowerCase());
        const own = codes.map((c) => (c === "sc" ? "it" : c)).find(isLang);
        setLangState(own || "en");
      }

      // 0) Web: just back from Google
      if (googleReturn?.idToken) {
        try {
          await exchangeGoogle(googleReturn.idToken, googleReturn.nonce);
          setLoading(false);
          return;
        } catch { setGoogleFailed(true); /* fall through to stored token */ }
      } else if (googleReturn?.failed) setGoogleFailed(true);

      // 1) Web (Emergent, until GOOGLE_CLIENT_ID is set on the server): session_id returned in the URL hash/query — process FIRST
      if (Platform.OS === "web" && typeof window !== "undefined") {
        const sid = extractSessionId(window.location.href);
        if (sid && !processedSessions.has(sid)) {
          processedSessions.add(sid);
          try {
            await exchangeSession(sid);
            const clean = window.location.href.replace(/([?#&])session_id=[^&#]+/, "$1").replace(/[?#&]$/, "");
            window.history.replaceState(window.history.state, "", clean);
            setLoading(false);
            return;
          } catch { /* fall through to stored token */ }
        }
      }

      // 2) Mobile cold start: app opened via deep link with session_id
      if (Platform.OS !== "web") {
        const initial = await Linking.getInitialURL();
        const sid = extractSessionId(initial);
        if (sid && !processedSessions.has(sid)) {
          processedSessions.add(sid);
          try { await exchangeSession(sid); setLoading(false); return; } catch { /* ignore */ }
        }
      }

      if (tok) {
        setToken(tok);
        await fetchMe(tok);
      }
      setLoading(false);
    })();

    // 3) Mobile hot link listener
    if (Platform.OS !== "web") {
      sub = Linking.addEventListener("url", async ({ url }) => {
        const sid = extractSessionId(url);
        if (sid && !processedSessions.has(sid)) {
          processedSessions.add(sid);
          try { await exchangeSession(sid); } catch { /* ignore */ }
        }
      });
    }
    return () => { if (sub) sub.remove(); };
  }, [fetchMe, exchangeSession, exchangeGoogle]);

  const login = async (email: string, password: string) => {
    const r = await fetch(`${API}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      throw new AuthError(r.status === 401 ? "auth_bad_login" : r.status === 422 ? "auth_bad_data" : "", err.detail);
    }
    const data = await r.json();
    await storeSet(TOKEN_KEY, data.token);
    setToken(data.token);
    setUser(data.user);
  };

  const register = async (email: string, password: string, name: string, role: "tourist" | "promoter", acceptRules: boolean) => {
    const r = await fetch(`${API}/api/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password, name, role, accept_rules: acceptRules }),
    });
    if (!r.ok) {
      const err = await r.json().catch(() => ({}));
      throw new AuthError(err.detail === "Email already registered" ? "auth_taken" : r.status === 422 ? "auth_bad_data" : "", err.detail);
    }
    const data = await r.json();
    await storeSet(TOKEN_KEY, data.token);
    setToken(data.token);
    setUser(data.user);
  };

  const consent = async (what: { rules?: boolean; adult?: boolean }) => {
    try {
      const r = await apiFetch("/api/auth/me/consent", { method: "POST", body: JSON.stringify(what) });
      if (!r.ok) return false;
      const { rules_ok, adult_ok } = await r.json();
      setUser((u) => u && { ...u, rules_ok, adult_ok });
      return true;
    } catch { return false; }
  };

  const logout = async () => {
    await releasePhone(token);
    await storeDel(TOKEN_KEY);
    setToken(null);
    setUser(null);
  };

  const loginWithGoogle = useCallback(async (next?: string) => {
    setGoogleFailed(false);
    const o = await fetch(`${API}/api/auth/options`);
    if (!o.ok) throw new Error("Google sign-in failed");
    const clientId = (await o.json()).google_client_id;
    if (clientId && Platform.OS === "web") { startGoogleLogin(clientId, next); return; }
    if (Platform.OS === "web" && typeof window !== "undefined") {
      const redirect = window.location.origin + "/";
      window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirect)}`;
      return;
    }
    const redirect = Linking.createURL("");
    const authUrl = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirect)}`;
    const result = await WebBrowser.openAuthSessionAsync(authUrl, redirect);
    let url: string | null = (result as any)?.url || null;
    if (!url) url = await Linking.getInitialURL();
    const sid = extractSessionId(url);
    if (sid && !processedSessions.has(sid)) {
      processedSessions.add(sid);
      await exchangeSession(sid);
    }
  }, [exchangeSession]);

  const setLang = async (l: Lang) => {
    setLangState(l);
    await storeSet(LANG_KEY, l);
  };

  // keep the page language in step with the app, so browsers don't machine-translate it
  useEffect(() => {
    if (typeof document !== "undefined" && document.documentElement) {
      document.documentElement.lang = lang;
      document.documentElement.setAttribute("translate", "no");
    }
  }, [lang]);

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

  // Web app left open in the background: look for new notifications when the person comes back to it
  useEffect(() => {
    if (Platform.OS !== "web" || typeof document === "undefined") return;
    const onVisible = () => { if (document.visibilityState === "visible") refreshNotifications(); };
    document.addEventListener("visibilitychange", onVisible);
    const stop = onPush((m) => { if (m.type === "arrived") refreshNotifications(); });
    return () => { document.removeEventListener("visibilitychange", onVisible); stop(); };
  }, [refreshNotifications]);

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
    <AuthCtx.Provider value={{ user, token, lang, setLang, login, register, consent, loginWithGoogle, googleFailed, logout, loading, apiFetch, favEventIds, favMesaIds, isFavorite, toggleFavorite, refreshFavorites, unreadCount, refreshNotifications }}>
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
