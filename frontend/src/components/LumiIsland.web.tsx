import React, { useEffect, useRef } from "react";
import { mountIsland, Island } from "@/src/island/engine";
import type { LumiIslandProps } from "./LumiIsland";

/** The island with the lights (web). The drawing lives in src/island/engine.ts. */
export default function LumiIsland({ lights, focus, replay, reset, label, onSelect, onZoomed }: LumiIslandProps) {
  const box = useRef<HTMLDivElement | null>(null);
  const island = useRef<Island | null>(null);
  const cb = useRef({ onSelect, onZoomed });
  cb.current = { onSelect, onZoomed };

  useEffect(() => {
    if (!box.current) return;
    const i = mountIsland(box.current, { select: (k) => cb.current.onSelect(k), zoomed: (z) => cb.current.onZoomed(z) });
    island.current = i;
    return () => { island.current = null; i.destroy(); };
  }, []);
  useEffect(() => { if (lights) island.current?.setLights(lights); }, [lights]);

  const lat = focus?.lat, lon = focus?.lon, moved = useRef(false);
  useEffect(() => {
    if (lat != null && lon != null) { moved.current = true; island.current?.focus({ lat, lon }); }
    else if (moved.current) { moved.current = false; island.current?.focus(null); }
  }, [lat, lon]);
  useEffect(() => { if (replay) island.current?.replay(); }, [replay]);
  useEffect(() => { if (reset) island.current?.resetView(); }, [reset]);

  return <div ref={box} role="img" aria-label={label} style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0, overflow: "hidden" }} />;
}
