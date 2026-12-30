// The island of the home page: sea lines, coast and one light for each town with events.
// Web only (canvas + WebGL). It opens at night, the lights come on from south to north, then it is day.
import { COAST } from "./coast";
import { FS, VS } from "./sea";
import { glow, islandPath, mapX as X, mapY as Y } from "./draw";
import type { Light } from "./lights";

type Lamp = { key: string; name: string; lat: number; lon: number; n: number; x: number; y: number; r: number; rm: number; level: number; goal: number; from: number; phase: number; w?: number };

const TITLE_FONT = "LumiElegante_600", LABEL_FONT = "LumiTesto_500";
const NIGHT_INK = "#1F5697", LUCE = "#FFF0A6";

export type Island = { setLights: (l: Light[]) => void; focus: (p: { lat: number; lon: number } | null) => void; replay: () => void; resetView: () => void; destroy: () => void };

export function mountIsland(root: HTMLElement, on: { select: (key: string) => void; zoomed: (z: boolean) => void }): Island {
  const mk = <T extends keyof HTMLElementTagNameMap>(tag: T, css: string) => { const e = document.createElement(tag); e.style.cssText = css; root.append(e); return e; };
  const FULL = "position:absolute;inset:0;width:100%;height:100%;display:block;";
  root.style.background = "linear-gradient(150deg,#A6D8D5,#CFE8E4 50%,#F9E9ED)";
  const sea = mk("canvas", FULL), dark = mk("div", FULL + "background:#0B2547;opacity:.86;"), map = mk("canvas", FULL + "touch-action:pan-y;");
  // LU on the left of the island, MI on the right
  const word = mk("div", FULL + `overflow:hidden;font-family:${TITLE_FONT},Georgia,serif;color:${LUCE};pointer-events:none;user-select:none;-webkit-user-select:none;`);
  word.setAttribute("aria-hidden", "true");
  const [lu, mi] = ["LU", "MI"].map((text) => { const e = document.createElement("span"); e.textContent = text; e.style.cssText = "position:absolute;white-space:nowrap;line-height:1;"; word.append(e); return e; });
  const cx = map.getContext("2d")!, still = window.matchMedia("(prefers-reduced-motion: reduce)");

  let W = 0, H = 0, S = 1, CX = 0, CY = 0, DPR = 1, Z = 1, DX = 0, DY = 0, path: Path2D = new Path2D(), base = { S: 1, CX: 0, CY: 0 };
  let visible = true, queued = 0, flying = 0, dead = false, opened = false, wasZoomed = false, lastOn = 0, night = true;
  const lamps = new Map<string, Lamp>();
  const at = (lon: number, lat: number): [number, number] => [CX + X(lon) * S, CY + Y(lat) * S];

  function measure() {
    W = root.clientWidth; H = root.clientHeight; if (!W || !H) return;
    DPR = Math.min(window.devicePixelRatio || 1, 2); map.width = W * DPR; map.height = H * DPR;
    cx.setTransform(1, 0, 0, 1, 0, 0); cx.font = `100px ${TITLE_FONT}`;
    const a = cx.measureText("LU"), b = cx.measureText("MI");
    const wa = (a.actualBoundingBoxLeft + a.actualBoundingBoxRight) / 100, wb = (b.actualBoundingBoxLeft + b.actualBoundingBoxRight) / 100;
    const cap = b.actualBoundingBoxAscent / 100, mid = 0.5 + (b.fontBoundingBoxAscent - b.fontBoundingBoxDescent) / 200;
    const wide = W > 760, top = wide ? 24 : 94, room = H - top - 12, edge = wide ? W * 0.06 : 10, air = wide ? 34 : 9;
    const s = Math.min(room / 2.44, (W * 0.5) / 1.35), cy = top + room / 2, line = cy + s * (wide ? 0.16 : 0.1);
    // the letters are as large as the space between the coast, at their height, and the sides
    let x = W / 2, fs = 60, west = 0, east = 0;
    const coast = () => {
      west = 1e9; east = -1e9;
      for (const [lon, lat] of COAST[0]) { const py = cy + Y(lat) * s; if (py > line - fs * cap - 6 && py < line + 6) { const px = x + X(lon) * s; west = Math.min(west, px); east = Math.max(east, px); } }
    };
    for (let i = 0; i < 6; i++) {
      coast(); const free = W - (east - west) - 2 * (edge + air); fs = Math.min(free / (wa + wb), (H * (wide ? 0.32 : 0.4)) / cap);
      x += edge + wa * fs + air - west + (free - fs * (wa + wb)) / 2;
    }
    coast(); word.style.fontSize = `${fs}px`; lu.style.top = mi.style.top = `${line - mid * fs}px`;
    lu.style.left = `${west - air - wa * fs + (a.actualBoundingBoxLeft / 100) * fs}px`; mi.style.left = `${east + air + (b.actualBoundingBoxLeft / 100) * fs}px`;
    base = { S: s, CX: x, CY: cy };
    frame();
  }
  function frame() {
    const lx = 0.8 * base.S * (Z - 1) + (Z > 1 ? W * 0.2 : 0), ly = 1.35 * base.S * (Z - 1) + (Z > 1 ? H * 0.2 : 0);
    DX = Math.max(-lx, Math.min(lx, DX)); DY = Math.max(-ly, Math.min(ly, DY));
    S = base.S * Z; CX = base.CX + DX; CY = base.CY + DY; path = islandPath(at);
    for (const l of lamps.values()) [l.x, l.y] = at(l.lon, l.lat);
    const z = Z > 1.02;
    if (z !== wasZoomed) { wasZoomed = z; word.style.transition = "opacity .25s, color 1.8s ease-in 1.1s"; word.style.opacity = z ? "0" : "1"; map.style.touchAction = z ? "none" : "pan-y"; on.zoomed(z); }
  }

  function toDay() { dark.style.transition = "opacity 2.6s ease-in .5s"; word.style.transition = "opacity .25s, color 1.8s ease-in 1.1s"; dark.style.opacity = "0"; word.style.color = NIGHT_INK; night = false; }
  function toNight() { dark.style.transition = "none"; word.style.transition = "none"; dark.style.opacity = ".86"; word.style.color = LUCE; night = true; }

  let current: Light[] = [];
  function setLights(list: Light[], all = false) {
    current = list; const now = performance.now(), first = all || (!opened && list.length > 0), want = new Set(list.map((l) => l.key));
    if (all) for (const l of lamps.values()) l.level = 0;
    for (const l of lamps.values()) if (!want.has(l.key)) { l.goal = 0; l.from = now; }
    const fresh = list.filter((l) => all || !lamps.get(l.key)?.goal).sort((a, b) => a.lat - b.lat);
    const step = Math.min(first ? 26 : 14, 2400 / Math.max(1, fresh.length)), wait = first ? 500 : 60;
    for (const v of list) {
      const rm = 2 + Math.min(5, Math.sqrt(v.events.length)) * 1.15, old = lamps.get(v.key);
      const l: Lamp = old || { key: v.key, name: v.name, lat: 0, lon: 0, n: 0, x: 0, y: 0, r: rm, rm, level: 0, goal: 0, from: now, phase: lamps.size * 2.4 };
      l.lat = v.lat; l.lon = v.lon; l.n = v.events.length; l.rm = rm; l.goal = 1; [l.x, l.y] = at(l.lon, l.lat); lamps.set(v.key, l);
    }
    fresh.forEach((v, i) => { lamps.get(v.key)!.from = now + wait + i * step + ((i * 7919) % 13) * (first ? 22 : 8); });
    lastOn = now + wait + fresh.length * step;
    if (first) { opened = true; requestAnimationFrame(() => requestAnimationFrame(() => !dead && toDay())); }
    go();
  }

  function draw(ms: number) {
    const t = ms / 1000, halo = glow(), names: Lamp[] = [];
    cx.setTransform(DPR, 0, 0, DPR, 0, 0); cx.clearRect(0, 0, W, H); cx.fillStyle = NIGHT_INK; cx.fill(path);
    if (night || ms < lastOn + 2500) { cx.strokeStyle = "#7DC8C488"; cx.lineWidth = 1; cx.stroke(path); }
    for (const l of lamps.values()) {
      if (still.matches) l.level = l.goal; else if (ms > l.from) l.level += (l.goal - l.level) * (l.goal ? 0.09 : 0.16);
      l.r += (l.rm - l.r) * 0.1;
      if (l.level < 0.01) { if (!l.goal) lamps.delete(l.key); continue; }
      if (l.x < -60 || l.x > W + 60 || l.y < -60 || l.y > H + 60) continue;
      const age = (ms - l.from) / 1000, flare = l.goal && !still.matches && age < 1.1 ? Math.exp(-age * 4) * 1.5 * Math.min(1, l.level * 3) : 0;
      const v = still.matches ? 1 : 0.85 + 0.15 * Math.sin(t * 1.3 + l.phase), r = l.r * (1 + (Z - 1) * 0.14) * Math.min(1, l.level * 1.1), R = r * 6.5 * (v + flare);
      cx.globalAlpha = Math.min(1, l.level); cx.drawImage(halo, l.x - R, l.y - R, R * 2, R * 2);
      cx.fillStyle = flare > 0.4 ? "#fff" : LUCE; cx.beginPath(); cx.arc(l.x, l.y, r * (1 + flare * 0.45), 0, 7); cx.fill();
      if (l.level > 0.5 && l.goal) names.push(l);
    }
    cx.globalAlpha = 1;
    if (Z < 2) return;
    // from close up the towns show their names, without overlapping
    const taken: number[][] = []; cx.font = `13px ${LABEL_FONT}, monospace`; cx.lineJoin = "round"; cx.lineWidth = 4; cx.strokeStyle = NIGHT_INK; cx.fillStyle = "#FDF0F3";
    for (const l of names.sort((a, b) => b.n - a.n)) {
      const w = l.w || (l.w = cx.measureText(l.name).width), x = l.x + l.r * 1.5 + 7, y = l.y;
      if (x + w > W - 4 || taken.some((o) => x < o[1] && x + w > o[0] && Math.abs(y - o[2]) < 18)) continue;
      taken.push([x - 14, x + w + 6, y]); cx.strokeText(l.name, x, y + 4); cx.fillText(l.name, x, y + 4);
    }
  }

  /* sea lines */
  let gl: WebGL2RenderingContext | null = null, U: Record<string, WebGLUniformLocation | null> = {};
  function prepareSea() {
    gl = sea.getContext("webgl2", { antialias: false, alpha: false }); if (!gl) { sea.style.display = "none"; return; }
    const g = gl, shader = (type: number, src: string) => { const s = g.createShader(type)!; g.shaderSource(s, src); g.compileShader(s); if (!g.getShaderParameter(s, g.COMPILE_STATUS)) throw new Error(g.getShaderInfoLog(s) || "shader"); return s; };
    try {
      const p = g.createProgram()!; g.attachShader(p, shader(g.VERTEX_SHADER, VS)); g.attachShader(p, shader(g.FRAGMENT_SHADER, FS)); g.linkProgram(p); g.useProgram(p);
      U = Object.fromEntries(["res", "c", "m", "t", "s", "dpr", "sd", "caso"].map((n) => [n, g.getUniformLocation(p, n)]));
      g.bindBuffer(g.ARRAY_BUFFER, g.createBuffer()); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW);
      const a = g.getAttribLocation(p, "p"); g.enableVertexAttribArray(a); g.vertexAttribPointer(a, 2, g.FLOAT, false, 0, 0);
      const w = 256, h = 160, dist = new Float32Array(w * h), seg: number[][] = [];   // distance from the coast on an 8x5 grid
      for (const r of COAST) for (let i = 0; i < r.length; i++) { const A = r[i], B = r[(i + 1) % r.length], x = X(A[0]), y = Y(A[1]), dx = X(B[0]) - x, dy = Y(B[1]) - y; seg.push([x, y, dx, dy, dx * dx + dy * dy || 1e-9]); }
      for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
        const x = ((i + 0.5) / w - 0.5) * 8, y = ((j + 0.5) / h - 0.5) * 5; let m = 99;
        for (const s of seg) { const u = x - s[0], v = y - s[1], k = Math.max(0, Math.min(1, (u * s[2] + v * s[3]) / s[4])), q = (u - k * s[2]) ** 2 + (v - k * s[3]) ** 2; if (q < m) m = q; }
        dist[j * w + i] = Math.sqrt(m);
      }
      const texture = (unit: number, filter: number) => { g.activeTexture(unit); g.bindTexture(g.TEXTURE_2D, g.createTexture()); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, filter); };
      texture(g.TEXTURE0, g.LINEAR); g.texImage2D(g.TEXTURE_2D, 0, g.R16F, w, h, 0, g.RED, g.FLOAT, dist);
      for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE);
      let seed = 20261229; const rnd = new Uint8Array(65536).map(() => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed >>> 24; });
      texture(g.TEXTURE1, g.NEAREST); g.texImage2D(g.TEXTURE_2D, 0, g.R8, 256, 256, 0, g.RED, g.UNSIGNED_BYTE, rnd);
      g.uniform1i(U.sd, 0); g.uniform1i(U.caso, 1);
    } catch (e) { console.warn("sea", e); gl = null; sea.style.display = "none"; }
  }
  function waves(t: number) {
    if (!gl) return; const d = Math.min(DPR, 1.5), w = Math.round(W * d), h = Math.round(H * d);
    if (sea.width !== w || sea.height !== h) { sea.width = w; sea.height = h; gl.viewport(0, 0, w, h); }
    gl.uniform2f(U.res, w, h); gl.uniform2f(U.c, CX, CY); gl.uniform2f(U.m, -999, -999); gl.uniform1f(U.t, t); gl.uniform1f(U.s, S); gl.uniform1f(U.dpr, d);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  const tick = (ms: number) => { queued = 0; if (dead || !W) return; waves(still.matches ? 8 : ms / 1000 + 8); draw(ms); if (visible && !still.matches) go(); };
  function go() { if (!queued && !dead) queued = requestAnimationFrame(tick); }

  /* zoom: two fingers, or by choosing a town */
  function fly(z: number, lon = 0, lat = 0) {
    cancelAnimationFrame(flying); const a = [Z, DX, DY], b = z === 1 ? [1, 0, 0] : [z, W / 2 - base.CX - X(lon) * base.S * z, H * 0.5 - base.CY - Y(lat) * base.S * z];
    if (still.matches) { [Z, DX, DY] = b; frame(); go(); return; }
    const t0 = performance.now(), f = (t: number) => { if (dead) return; const k = Math.max(0, Math.min(1, (t - t0) / 650)), e = 1 - (1 - k) ** 3; [Z, DX, DY] = a.map((v, i) => v + (b[i] - v) * e); frame(); go(); if (k < 1) flying = requestAnimationFrame(f); };
    flying = requestAnimationFrame(f);
  }
  type Pinch = { x: number; y: number; d: number } | null; let hand: Pinch = null;
  const read = (e: TouchEvent): Pinch => { const b = map.getBoundingClientRect(), p = [...e.touches].slice(0, 2).map((t) => [t.clientX - b.left, t.clientY - b.top]); return p.length > 1 ? { x: (p[0][0] + p[1][0]) / 2, y: (p[0][1] + p[1][1]) / 2, d: Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]) } : p.length ? { x: p[0][0], y: p[0][1], d: 0 } : null; };
  map.addEventListener("touchstart", (e) => { cancelAnimationFrame(flying); hand = read(e); if (e.touches.length > 1 && e.cancelable) e.preventDefault(); }, { passive: false });
  map.addEventListener("touchmove", (e) => {
    const n = read(e); if (!hand || !n || (!n.d && Z === 1) || !e.cancelable) return; e.preventDefault();
    if (!n.d === !hand.d) {
      DX += n.x - hand.x; DY += n.y - hand.y; frame();
      if (n.d) { const z = Math.max(1, Math.min(6, (Z * n.d) / hand.d)), k = z / Z; DX = n.x - (n.x - CX) * k - base.CX; DY = n.y - (n.y - CY) * k - base.CY; Z = z; if (Z < 1.02) { Z = 1; DX = DY = 0; } frame(); }
      go();
    }
    hand = n;
  }, { passive: false });
  for (const n of ["touchend", "touchcancel"] as const) map.addEventListener(n, (e) => { hand = read(e); });
  const near = (e: MouseEvent, max: number) => { const b = map.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; let m = max, k: Lamp | null = null; for (const l of lamps.values()) { if (!l.goal) continue; const d = Math.hypot(l.x - x, l.y - y); if (d < m) { m = d; k = l; } } return k; };
  map.addEventListener("click", (e) => { const l = near(e, 32); if (l) on.select(l.key); });
  map.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") map.style.cursor = near(e, 22) ? "pointer" : ""; });

  const size = new ResizeObserver(() => { measure(); go(); }); size.observe(root);
  const seen = new IntersectionObserver(([x]) => { visible = x.isIntersecting; if (visible) go(); }); seen.observe(root);
  measure(); go(); const start = setTimeout(() => { if (!dead) { prepareSea(); go(); } }, 30);
  // if the events are slow to arrive the page does not stay dark
  const slow = setTimeout(() => { if (night && !opened) toDay(); }, 5000);

  return {
    setLights: (l) => setLights(l),
    focus: (p) => (p ? fly(3.2, p.lon, p.lat) : fly(1)),
    resetView: () => fly(1),
    replay: () => { toNight(); void root.offsetWidth; setLights(current, true); },
    destroy: () => { dead = true; cancelAnimationFrame(queued); cancelAnimationFrame(flying); clearTimeout(start); clearTimeout(slow); size.disconnect(); seen.disconnect(); gl?.getExtension("WEBGL_lose_context")?.loseContext(); root.replaceChildren(); },
  };
}
