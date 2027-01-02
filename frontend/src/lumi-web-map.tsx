import React, { useEffect, useRef } from "react";
// Web-only Leaflet embed via iframe.srcdoc. On native this file is not used.
// react-native-web will pass through the raw DOM element.

type Props = { html: string; onSelect: (id: string) => void };

/** The file is the one public/index.html already asked for. */
const semiBold = () => document.querySelector<HTMLLinkElement>('link[rel="preload"][href*="LumiTesto-SemiBold"]')?.href || "";

export default function LumiWebMap({ html, onSelect }: Props) {
  const ref = useRef<HTMLIFrameElement | null>(null);

  useEffect(() => {
    const handler = (ev: MessageEvent) => {
      try {
        const data = typeof ev.data === "string" ? JSON.parse(ev.data) : ev.data;
        if (data && data.type === "select" && data.id) onSelect(data.id);
      } catch { /* ignore */ }
    };
    window.addEventListener("message", handler);
    return () => window.removeEventListener("message", handler);
  }, [onSelect]);

  // Rewrite window.ReactNativeWebView.postMessage inside iframe to postMessage to parent
  const patched = html.split("window.ReactNativeWebView.postMessage").join("window.parent.postMessage")
    // the frame does not see the fonts of the app: it needs its own @font-face
    .replace("<style>", `<style>@font-face{font-family:LumiMono;src:url(${semiBold()});}`);

  // @ts-ignore - React Native Web renders unknown DOM tags
  return (
    // @ts-ignore
    <iframe
      ref={ref as any}
      srcDoc={patched}
      style={{ width: "100%", height: "100%", border: 0, background: "#E3ECDA" }}
    />
  );
}
