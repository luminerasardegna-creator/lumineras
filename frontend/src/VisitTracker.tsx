import { useEffect, useRef } from "react";
import { Platform } from "react-native";
import { usePathname } from "expo-router";
import { API_URL, useAuth } from "@/src/auth";
import { onLinkTouched } from "@/src/link-touched";
import { googleReturn } from "@/src/google-login";

const WEB = Platform.OS === "web" && typeof window !== "undefined";

// The first screen opened tells where the visitor came from; read before the router changes the address.
const query = new URLSearchParams(WEB ? window.location.search : "");
const start = {
  // coming back from the Google login is not a new source of visits
  referrer: !WEB || googleReturn || document.referrer.startsWith(window.location.origin) ? "" : document.referrer,
  utm: query.get("utm_source") || "",
  campaign: query.get("utm_campaign") || "",
};

/** The screen being looked at: time really on the display and errors met. Kept in memory only. */
const page = { path: "", ms: 0, since: 0, errors: 0, load: undefined as number | undefined };

function pause() {
  if (page.since) page.ms += performance.now() - page.since;
  page.since = 0;
}

function signal(extra?: { action: "link" | "share" | "download" | "phone" | "mail"; target?: string }) {
  if (!page.path) return;
  const ms = page.ms + (page.since ? performance.now() - page.since : 0);
  // plain text: a page that is closing can send only this kind of request to another domain
  fetch(`${API_URL}/api/visits/signal`, {
    method: "POST", keepalive: true, credentials: "omit",
    body: JSON.stringify({ path: page.path, seconds: Math.round(ms / 1000), errors: Math.min(page.errors, 1000), load_ms: page.load, ...extra }),
  }).catch(() => { /* counting must never disturb the visitor */ });
}

/** Only the name of the site is sent, never the full address. */
function linkTouched(address: string) {
  try {
    const url = new URL(address, window.location.href);
    if (url.protocol === "tel:") signal({ action: "phone" });
    else if (url.protocol === "mailto:") signal({ action: "mail" });
    else if (url.protocol.startsWith("http") && url.host !== window.location.host) signal({ action: "link", target: url.hostname.slice(0, 100) });
  } catch { /* not an address */ }
}

let listening = false;
function listen() {
  if (listening) return;
  listening = true;
  onLinkTouched(linkTouched);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { pause(); signal(); } else if (page.path) page.since = performance.now();
  });
  window.addEventListener("pagehide", () => { if (page.since) { pause(); signal(); } });
  window.addEventListener("error", () => { page.errors++; });
  window.addEventListener("unhandledrejection", () => { page.errors++; });
  document.addEventListener("click", (e) => {
    const a = (e.target as Element | null)?.closest?.("a[href]") as HTMLAnchorElement | null;
    if (a?.hasAttribute("download")) signal({ action: "download" });
    else if (a) linkTouched(a.href);
  }, true);
  // every button of the app that leads outside goes through these two browser functions
  const open = window.open;
  window.open = function (this: unknown, ...args: Parameters<typeof window.open>) {
    if (args[0]) linkTouched(String(args[0]));
    return open.apply(window, args);
  };
  if (typeof navigator.share === "function") {
    const share = navigator.share.bind(navigator);
    navigator.share = (data?: ShareData) => { signal({ action: "share" }); return share(data); };
  }
}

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
    if (WEB) {
      listen();
      if (!entry) { pause(); signal(); }        // closes the screen just left
      const visible = !document.hidden;
      Object.assign(page, {
        path: pathname.slice(0, 300), ms: 0, errors: 0, since: visible ? performance.now() : 0,
        // from the tap on the link to the first screen: meaningless if the page was opened in the background
        load: entry && visible ? Math.min(120000, Math.round(performance.now())) : undefined,
      });
    }
    apiFetch("/api/visits", {
      method: "POST",
      body: JSON.stringify({
        path: pathname.slice(0, 300),
        entry,
        referrer: entry ? start.referrer.slice(0, 1000) : "",
        utm_source: entry ? start.utm.slice(0, 60) : "",
        utm_campaign: entry ? start.campaign.slice(0, 60) : "",
      }),
    }).catch(() => { /* counting must never disturb the visitor */ });
  }, [pathname, loading, apiFetch]);

  return null;
}
