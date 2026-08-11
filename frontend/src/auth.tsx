import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";
import type { Lang } from "./i18n";

const API = process.env.EXPO_PUBLIC_BACKEND_URL as string;
const TOKEN_KEY = "lumi_token";
const LANG_KEY = "lumi_lang";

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

  useEffect(() => {
    (async () => {
      const [tok, l] = await Promise.all([storeGet(TOKEN_KEY), storeGet(LANG_KEY)]);
      if (l === "it" || l === "en" || l === "de" || l === "fr" || l === "es") setLangState(l);
      if (tok) {
        setToken(tok);
        await fetchMe(tok);
      }
      setLoading(false);
    })();
  }, [fetchMe]);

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
    <AuthCtx.Provider value={{ user, token, lang, setLang, login, register, logout, loading, apiFetch, favEventIds, favMesaIds, isFavorite, toggleFavorite, refreshFavorites, unreadCount, refreshNotifications }}>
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
