import { useCallback, useEffect, useRef } from "react";
import { Platform } from "react-native";
import { useRouter } from "expo-router";
import { useAuth } from "@/src/auth";
import { keepOn, onPush } from "@/src/push";

// LUMI opened by tapping a notification: read before the router changes the address
const openedFrom = Platform.OS === "web" && typeof window !== "undefined" ? new URLSearchParams(window.location.search).get("notifica") : null;

/** Joins the phone notifications to the app: the one that is tapped opens its screen and leaves the list. */
export function PushBridge() {
  const router = useRouter();
  const { token, user, apiFetch, refreshNotifications } = useAuth();
  const first = useRef(openedFrom);

  const opened = useCallback(async (id: string) => {
    await apiFetch(`/api/me/notifications/${encodeURIComponent(id)}`, { method: "DELETE" }).catch(() => { /* still in the list */ });
    refreshNotifications();
  }, [apiFetch, refreshNotifications]);

  useEffect(() => {
    if (!token || !user) return;
    keepOn(token).catch(() => { /* tried again at the next opening */ });
    if (first.current) { opened(first.current); first.current = null; }
  }, [token, user, opened]);

  useEffect(() => onPush((m) => {
    if (m.type !== "open") return;
    if (m.id) opened(m.id);
    if (window.location.pathname !== m.url) router.push(m.url as any);
  }), [opened, router]);

  return null;
}
