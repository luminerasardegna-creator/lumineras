// The net of the home map: every business is a lit dash that joins its places; the ones with an idea or an event together are tied by dots.
// The site draws the same thing in sito/sito.js.
import { BUSINESSES, TIES, lineOf } from "@/src/aziende";

type P = [number, number];
type Dash = { id: string; name: string; pts: P[]; mid: P; shape: Path2D };
const MIN = 30;   // from far away a dash would be a speck: never shorter than this, in pixels

export function makeNet(at: (lon: number, lat: number) => P, halo: () => HTMLCanvasElement, ink: string) {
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
  /** The point at a part (0-1) of the dash. */
  function along(q: P[], part: number): P {
    const d = q.slice(1).map((p, i) => Math.hypot(p[0] - q[i][0], p[1] - q[i][1])); let r = part * d.reduce((a, b) => a + b, 0);
    for (let i = 0; i < d.length; i++) { if (r <= d[i] || i === d.length - 1) { const f = d[i] ? r / d[i] : 0; return [q[i][0] + (q[i + 1][0] - q[i][0]) * f, q[i][1] + (q[i + 1][1] - q[i][1]) * f]; } r -= d[i]; }
    return q[0];
  }
  function draw(cx: CanvasRenderingContext2D, t: number, still: boolean) {
    cx.save(); cx.lineCap = cx.lineJoin = "round";
    cx.strokeStyle = "#FFF0A6"; cx.lineWidth = 1.8; cx.globalAlpha = 0.8; cx.setLineDash([0.1, 5]); cx.lineDashOffset = still ? 0 : -t * 5;
    for (const [i, j] of TIES) { const a = dashes[i]?.mid, b = dashes[j]?.mid; if (!a || !b) continue; cx.beginPath(); cx.moveTo(a[0], a[1]); cx.quadraticCurveTo((a[0] + b[0]) / 2 + (b[1] - a[1]) * 0.25, (a[1] + b[1]) / 2 - (b[0] - a[0]) * 0.25, b[0], b[1]); cx.stroke(); }
    cx.setLineDash([]);
    dashes.forEach((d, i) => {
      const v = still ? 1 : 0.8 + 0.2 * Math.sin(t * 1.6 + i * 2), line = (c: string, w: number, a: number) => { cx.strokeStyle = c; cx.lineWidth = w; cx.globalAlpha = a; cx.stroke(d.shape); };
      line("#FFE88C", 19, 0.18 * v); line("#FFE88C", 11, 0.32 * v); line(ink, 7, 1); line("#FFFBE6", 4, 1);
      if (!still) { const [x, y] = along(d.pts, (Math.sin(t * 0.9 + i * 2) + 1) / 2); cx.drawImage(halo(), x - 15, y - 15, 30, 30); cx.fillStyle = "#fff"; cx.beginPath(); cx.arc(x, y, 3.4, 0, 7); cx.fill(); }
    });
    cx.restore();
  }
  /** The dash under a finger, with its distance. */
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
