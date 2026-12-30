import React, { useEffect, useRef } from "react";
import { glow, islandPath, mapX, mapY } from "@/src/island/draw";
import type { TownTileProps } from "./TownTile";

/** A close-up of the island around a town or an area, with its lights. */
export default function TownTile({ name, lat, lon, scale = 215, lights }: TownTileProps) {
  const ref = useRef<HTMLCanvasElement | null>(null);
  useEffect(() => {
    const k = ref.current?.getContext("2d"); if (!k) return;
    const s = scale * 2, f = (lo: number, la: number): [number, number] => [156 + (mapX(lo) - mapX(lon)) * s, 150 + (mapY(la) - mapY(lat)) * s];
    k.fillStyle = "#7DC8C4"; k.fillRect(0, 0, 312, 392);
    const p = islandPath(f); k.lineJoin = "round";
    for (const [w, o] of [[92, "22"], [60, "33"], [30, "44"]] as const) { k.strokeStyle = "#143A68" + o; k.lineWidth = w; k.stroke(p); }
    k.fillStyle = "#1F5697"; k.fill(p);
    for (const l of lights) {
      const [x, y] = f(l.lon, l.lat), me = l.name === name, r = (me ? 7 : 3) + Math.sqrt(l.events.length) * (me ? 1.9 : 1.2), R = r * 5;
      if (x < -R || x > 312 + R || y < -R || y > 392 + R) continue;
      k.drawImage(glow(), x - R, y - R, R * 2, R * 2); k.fillStyle = "#FFF0A6"; k.beginPath(); k.arc(x, y, r, 0, 7); k.fill();
    }
    const u = k.createLinearGradient(0, 230, 0, 392); u.addColorStop(0, "#143A6800"); u.addColorStop(0.55, "#143A68"); k.fillStyle = u; k.fillRect(0, 230, 312, 162);
  }, [name, lat, lon, scale, lights]);
  return <canvas ref={ref} width={312} height={392} aria-hidden="true" style={{ position: "absolute", top: 0, left: 0, width: "100%", height: "100%" }} />;
}
