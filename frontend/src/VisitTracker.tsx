import { useEffect, useRef } from "react";
import { Platform } from "react-native";
import { usePathname } from "expo-router";
import { useAuth } from "@/src/auth";
import { googleReturn } from "@/src/google-login";

// The first screen opened tells where the visitor came from; read before the router changes the address.
const start = Platform.OS === "web" && typeof window !== "undefined"
  ? {
      // coming back from the Google login is not a new source of visits
      referrer: googleReturn || document.referrer.startsWith(window.location.origin) ? "" : document.referrer,
      utm: new URLSearchParams(window.location.search).get("utm_source") || "",
      medium: new URLSearchParams(window.location.search).get("utm_medium") || "",
    }
  : { referrer: "", utm: "", medium: "" };

/** Tells the server which screen was opened, for the admin visits page. Anonymous: see backend/analytics.py. */
export function VisitTracker() {
  const pathname = usePathname();
  const { apiFetch, loading } = useAuth();
  const last = useRef<string | null>(null);

  useEffect(() => {
    // wait for the login check, so that the admins' own visits are left out; "/" only redirects
    if (__DEV__ || loading || pathname === "/" || pathname === last.current) return;
    const entry = last.current === null;
    last.current = pathname;
    apiFetch("/api/visits", {
      method: "POST",
      body: JSON.stringify({
        path: pathname.slice(0, 300),
        entry,
        referrer: entry ? start.referrer.slice(0, 1000) : "",
        utm_source: entry ? start.utm.slice(0, 60) : "",
        utm_medium: entry ? start.medium.slice(0, 60) : "",
      }),
    }).catch(() => { /* counting must never disturb the visitor */ });
  }, [pathname, loading, apiFetch]);

  return null;
}
