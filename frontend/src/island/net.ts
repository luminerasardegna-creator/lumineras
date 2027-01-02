// The net of the home map: every business is a thin thread that joins its places; the ones with an idea or an event together are tied by the same thread.
// It must stay light, almost unseen: no outline, no glow.
// The site draws the same thing in sito/sito.js.
import { BUSINESSES, TIES, lineOf } from "@/src/aziende";

type P = [number, number];
type Dash = { id: string; name: string; pts: P[]; mid: P; shape: Path2D };
const MIN = 22;   // from far away a thread would be a speck: never shorter than this, in pixels

export function makeNet(at: (lon: number, lat: number) => P) {
  let dashes: Dash[] = [];
  function place() {
    dashes = BUSINESSES.map((b) => {
      const q = lineOf(b).map((p) => at(p.lon, p.lat)), xs = q.map((p) => p[0]), ys = q.map((p) => p[1]);
      const mid: P = [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
      const k = Math.max(1, (b.places.length > 1 ? MIN : MIN * 0.6) / (Math.hypot(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) || MIN));
      const pts = q.map(([x, y]): P => [mid[0] + (x - mid[0]) * k, mid[1] + (y - mid[1]) * k]), shape = new Path2D();
      pts.forEach((p, i) => { const n = pts[i + 1]; if (!i) shape.moveTo(p[0], p[1]); else if (n) shape.quadraticCurveTo(p[0], p[1], (p[0] + n[0]) / 2, (p[1] + n[1]) / 2); else shape.lineTo(p[0], p[1]); });
      return { id: b.id, name: b.name, pts, mid, shape };
    });
  }
  function draw(cx: CanvasRenderingContext2D) {
    cx.save(); cx.lineCap = cx.lineJoin = "round"; cx.strokeStyle = "#FFF6CF"; cx.lineWidth = 1;
    cx.globalAlpha = 0.42; cx.beginPath();
    for (const [i, j] of TIES) { const a = dashes[i]?.mid, b = dashes[j]?.mid; if (!a || !b) continue; cx.moveTo(a[0], a[1]); cx.quadraticCurveTo((a[0] + b[0]) / 2 + (b[1] - a[1]) * 0.2, (a[1] + b[1]) / 2 - (b[0] - a[0]) * 0.2, b[0], b[1]); }
    cx.stroke(); cx.globalAlpha = 0.6;
    dashes.forEach((d) => cx.stroke(d.shape));
    cx.restore();
  }
  /** The thread under a finger, with its distance. */
  function near(x: number, y: number, max: number) {
    let m = max, id: string | null = null;
    for (const d of dashes) for (let i = 0; i < d.pts.length - 1; i++) {
      const [a, b] = d.pts[i], u = d.pts[i + 1][0] - a, v = d.pts[i + 1][1] - b, k = Math.max(0, Math.min(1, ((x - a) * u + (y - b) * v) / (u * u + v * v || 1))), s = Math.hypot(x - a - k * u, y - b - k * v);
      if (s < m) { m = s; id = d.id; }
    }
    return id ? { id, d: m } : null;
  }
  return { place, draw, near, names: () => dashes.map((d) => ({ name: d.name, x: d.mid[0], y: d.mid[1] })) };
}
