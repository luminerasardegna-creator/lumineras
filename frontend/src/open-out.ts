import { Linking, Platform } from "react-native";
import { linkTouched } from "@/src/link-touched";

// These open their own app on the phone, which needs the tap itself.
const APPS = /(^|\.)(instagram|facebook|fb|whatsapp|wa|tiktok|youtube|youtu|spotify|t|google|goo|maps)\.(com|me|be|gl|it)$/;
const NAMES: Record<string, string> = { "sardegnaturismo.it": "Sardegna Turismo", "sardegnacultura.it": "Sardegna Cultura", "sardegnasentieri.it": "Sardegna Sentieri", "luminerasardegna.it": "il sito di Lumi" };

/** Opens another site. On the web a page of LUMI (public/vai.html) stays on the screen until that site answers. */
export function openOut(url: string) {
  if (Platform.OS === "web") {
    try {
      const u = new URL(url), host = u.hostname.replace(/^www\./, "");
      if (/^https?:$/.test(u.protocol) && !APPS.test(host) && !/\.pdf$/i.test(u.pathname)) {
        localStorage.setItem("lumi_vai", JSON.stringify({ url: u.href, name: NAMES[host] || host, at: Date.now() }));
        linkTouched(u.href);
        window.open("/vai.html", "_blank", "noopener");
        return;
      }
    } catch { /* no storage: straight to the site */ }
  }
  Linking.openURL(url);
}

/** Gets the connection ready before the tap. */
export function warmUp(origin: string) {
  if (Platform.OS !== "web" || document.querySelector(`link[rel=preconnect][href="${origin}"]`)) return;
  const l = document.createElement("link"); l.rel = "preconnect"; l.href = origin; document.head.append(l);
}
