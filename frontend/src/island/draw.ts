import { COAST } from "./coast";

// Map units: degrees of latitude from the centre of the island.
const K = Math.cos((40 * Math.PI) / 180);
export const mapX = (lon: number) => (lon - 8.98) * K;
export const mapY = (lat: number) => 40.07 - lat;

export function islandPath(f: (lon: number, lat: number) => [number, number]): Path2D {
  const p = new Path2D();
  for (const r of COAST) {
    r.forEach((v, i) => { const a = f(v[0], v[1]); if (i) p.lineTo(a[0], a[1]); else p.moveTo(a[0], a[1]); });
    p.closePath();
  }
  return p;
}

let halo: HTMLCanvasElement | null = null;
export function glow(): HTMLCanvasElement {
  if (halo) return halo;
  halo = document.createElement("canvas"); halo.width = halo.height = 128;
  const c = halo.getContext("2d")!, g = c.createRadialGradient(64, 64, 0, 64, 64, 64);
  g.addColorStop(0, "rgba(255,242,122,.75)"); g.addColorStop(0.25, "rgba(255,232,140,.28)"); g.addColorStop(1, "rgba(255,232,140,0)");
  c.fillStyle = g; c.fillRect(0, 0, 128, 128);
  return halo;
}
