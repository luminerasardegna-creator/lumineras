/* Reads the text in a screenshot, on the phone itself: no AI service, nothing leaves the device.
   Two small models (see scripts/build-ocr-models.py): find.onnx finds the lines, read.onnx reads them.
   In:  {id, file}            Out: {id, width, height, lines: [{text, score, box:[x1,y1,x2,y2]}]} or {id, error}
   In:  {id, file, crop:[y1,y2]}  Out: {id, photo: Blob} (the poster alone, without the Instagram bars) */
importScripts("ort.wasm.min.js");
ort.env.wasm.numThreads = 1;
ort.env.wasm.wasmPaths = self.location.href.replace(/[^/]*$/, "");

const FIND_SIDE = 1280;
let ready = null;

function load() {
  if (!ready) {
    ready = (async () => {
      const opt = { executionProviders: ["wasm"], enableCpuMemArena: false, enableMemPattern: false };
      const letters = await (await fetch("letters.json")).json();
      const find = await ort.InferenceSession.create("find.onnx", opt);
      const read = await ort.InferenceSession.create("read.onnx", opt);
      return { letters, find, read };
    })();
    ready.catch(() => { ready = null; }); // no network: try again at the next picture
  }
  return ready;
}

function canvas(w, h) {
  const c = new OffscreenCanvas(w, h);
  return [c, c.getContext("2d", { willReadFrequently: true })];
}

// pixels -> numbers from -1 to 1, blue first, padded with 0 up to "full" columns
function toTensor(ctx, w, h, full = w) {
  const px = ctx.getImageData(0, 0, w, h).data;
  const out = new Float32Array(3 * h * full), plane = h * full;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4, o = y * full + x;
      out[o] = px[i + 2] / 127.5 - 1;
      out[plane + o] = px[i + 1] / 127.5 - 1;
      out[2 * plane + o] = px[i] / 127.5 - 1;
    }
  }
  return new ort.Tensor("float32", out, [1, 3, h, full]);
}

const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

function hull(pts) {
  pts.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const half = (list) => {
    const h = [];
    for (const p of list) {
      while (h.length > 1 && cross(h[h.length - 2], h[h.length - 1], p) <= 0) h.pop();
      h.push(p);
    }
    h.pop();
    return h;
  };
  return half(pts).concat(half(pts.slice().reverse()));
}

// smallest rectangle (also tilted) around the points: centre, size and angle
function rectAround(pts) {
  const h = hull(pts);
  let best = null;
  for (let i = 0; i < h.length; i++) {
    const a = h[i], b = h[(i + 1) % h.length];
    const ang = Math.atan2(b[1] - a[1], b[0] - a[0]), c = Math.cos(ang), s = Math.sin(ang);
    let u1 = Infinity, u2 = -Infinity, v1 = Infinity, v2 = -Infinity;
    for (const [x, y] of h) {
      const u = x * c + y * s, v = -x * s + y * c;
      if (u < u1) u1 = u; if (u > u2) u2 = u; if (v < v1) v1 = v; if (v > v2) v2 = v;
    }
    const w = u2 - u1, t = v2 - v1;
    if (!best || w * t < best.w * best.t) {
      const u = (u1 + u2) / 2, v = (v1 + v2) / 2;
      best = { w, t, ang, x: u * c - v * s, y: u * s + v * c };
    }
  }
  if (!best) return null;
  // angle between -45 and 45 degrees: the long side of a line of text is (almost) horizontal
  while (best.ang > Math.PI / 4) { best.ang -= Math.PI / 2; [best.w, best.t] = [best.t, best.w]; }
  while (best.ang <= -Math.PI / 4) { best.ang += Math.PI / 2; [best.w, best.t] = [best.t, best.w]; }
  return best;
}

// groups of touching "there is text here" points -> rectangles
function findLines(map, w, h) {
  const on = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (map[y * w + x] > 0.3) {
        on[y * w + x] = 1; // one point thicker, like the original program
        if (x + 1 < w) on[y * w + x + 1] = 1;
        if (y + 1 < h) { on[(y + 1) * w + x] = 1; if (x + 1 < w) on[(y + 1) * w + x + 1] = 1; }
      }
    }
  }
  const found = [], stack = [];
  for (let start = 0; start < on.length; start++) {
    if (on[start] !== 1) continue;
    let sum = 0, n = 0;
    const rows = new Map();
    stack.push(start); on[start] = 2;
    while (stack.length) {
      const p = stack.pop(), x = p % w, y = (p - x) / w;
      sum += map[p]; n++;
      const r = rows.get(y);
      if (!r) rows.set(y, [x, x]); else { if (x < r[0]) r[0] = x; if (x > r[1]) r[1] = x; }
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          const nx = x + dx, ny = y + dy;
          if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
          const q = ny * w + nx;
          if (on[q] === 1) { on[q] = 2; stack.push(q); }
        }
      }
    }
    if (n < 12 || sum / n < 0.5) continue;
    const pts = [];
    rows.forEach(([a, b], y) => { pts.push([a, y]); if (b > a) pts.push([b, y]); });
    const r = rectAround(pts);
    if (!r || Math.min(r.w, r.t) < 3) continue;
    const grow = (r.w * r.t * 1.6) / (r.w + r.t); // the map covers the middle of the letters only
    r.w += grow; r.t += grow;
    found.push(r);
    if (found.length >= 400) break;
  }
  return found;
}

function decode(t, letters) {
  const [, steps, n] = t.dims, d = t.data;
  let text = "", sum = 0, count = 0, last = 0;
  for (let i = 0; i < steps; i++) {
    let k = 0, p = -1;
    for (let j = 0; j < n; j++) { const v = d[i * n + j]; if (v > p) { p = v; k = j; } }
    if (k && k !== last) { text += letters[k]; sum += p; count++; }
    last = k;
  }
  return { text: text.trim(), score: count ? sum / count : 0 };
}

async function readText(img) {
  const { letters, find, read } = await load();
  const k = Math.min(1, FIND_SIDE / Math.max(img.width, img.height));
  const w = Math.max(32, Math.round((img.width * k) / 32) * 32), h = Math.max(32, Math.round((img.height * k) / 32) * 32);
  const [, ctx] = canvas(w, h);
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(img, 0, 0, w, h);
  const input = toTensor(ctx, w, h);
  const res = Object.values(await find.run({ x: input }))[0];
  const rects = findLines(res.data, w, h);
  res.dispose(); input.dispose();
  const sx = img.width / w, sy = img.height / h, lines = [];
  for (const r of rects) {
    let bw = r.w * sx, bh = r.t * sy, ang = r.ang;
    const cx = (r.x + 0.5) * sx, cy = (r.y + 0.5) * sy;
    if (bw < 6 || bh < 6) continue;
    if (bh / bw >= 1.5) { [bw, bh] = [bh, bw]; ang -= Math.PI / 2; } // written vertically
    const tw = Math.min(2400, Math.max(8, Math.ceil((48 * bw) / bh)));
    const [, c] = canvas(tw, 48);
    c.imageSmoothingQuality = "high";
    c.setTransform(tw / bw, 0, 0, 48 / bh, 0, 0);
    c.translate(bw / 2, bh / 2); c.rotate(-ang); c.translate(-cx, -cy);
    c.drawImage(img, 0, 0);
    const x = toTensor(c, tw, 48, Math.max(320, tw));
    const out = Object.values(await read.run({ x }))[0];
    const got = decode(out, letters);
    out.dispose(); x.dispose();
    if (!got.text || got.score < 0.5) continue;
    const c1 = Math.abs(Math.cos(r.ang)), s1 = Math.abs(Math.sin(r.ang));
    const ow = (r.w * c1 + r.t * s1) * sx, oh = (r.w * s1 + r.t * c1) * sy;
    lines.push({
      text: got.text, score: Math.round(got.score * 100) / 100,
      box: [cx - ow / 2, cy - oh / 2, cx + ow / 2, cy + oh / 2].map((v) => Math.max(0, Math.round(v))),
    });
  }
  return { width: img.width, height: img.height, lines };
}

let queue = Promise.resolve();
self.onmessage = (e) => {
  const { id, file, crop } = e.data;
  queue = queue.then(async () => {
    let img = null;
    try {
      img = await createImageBitmap(file);
      if (crop) self.postMessage({ id, photo: await cutPoster(img, crop) });
      else self.postMessage({ id, ...(await readText(img)) });
    } catch (err) {
      self.postMessage({ id, error: String((err && err.message) || err) });
    } finally {
      if (img) img.close();
    }
  });
};

// The poster is the part of the screen between y1 and y2 (found from the text around it).
// Rows of the plain page colour at the two ends are trimmed.
async function cutPoster(img, [y1, y2]) {
  const top = Math.max(0, Math.round(y1)), h = Math.min(img.height, Math.round(y2)) - top;
  const [, probe] = canvas(img.width, h);
  probe.drawImage(img, 0, -top);
  const px = probe.getImageData(0, 0, img.width, h).data;
  const plain = (y) => {
    const o = y * img.width * 4;
    for (let x = 0; x < img.width; x += 7) {
      for (let c = 0; c < 3; c++) if (Math.abs(px[o + x * 4 + c] - px[o + c]) > 10) return false;
    }
    return true;
  };
  let a = 0, b = h - 1;
  while (a < b && plain(a)) a++;
  while (b > a && plain(b)) b--;
  if (b - a < h * 0.4) { a = 0; b = h - 1; }
  const k = Math.min(1, 1600 / Math.max(img.width, b - a + 1));
  const [c, ctx] = canvas(Math.round(img.width * k), Math.round((b - a + 1) * k));
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(img, 0, top + a, img.width, b - a + 1, 0, 0, c.width, c.height);
  return c.convertToBlob({ type: "image/jpeg", quality: 0.86 });
}
