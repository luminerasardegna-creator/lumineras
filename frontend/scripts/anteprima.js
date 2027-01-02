// Draws public/anteprima-app.jpg, the picture of the link in WhatsApp (1200x630), with the real island of the home page.
// The site has its own green one (sito/img/anteprima.jpg): this one keeps the pink and blue of the app, so the two links look different.
// Needs esbuild and playwright: npx -p esbuild -p playwright node scripts/anteprima.js
// After a change give the file a new ?v= in public/index.html: WhatsApp keeps the old picture otherwise.
const fs = require("fs"), path = require("path");
const esbuild = require("esbuild"), { chromium } = require("playwright");
const root = path.join(__dirname, ".."), W = 1200, H = 630;
const b64 = (f, type) => `data:${type};base64,${fs.readFileSync(path.join(root, f)).toString("base64")}`;
const font = (start) => b64(`public/assets/w/${fs.readdirSync(path.join(root, "public/assets/w")).find((f) => f.startsWith(start))}`, "font/woff2");
const face = (name, start) => `@font-face{font-family:${name};src:url(${font(start)})}`;
const TABS = [["f58c", "Scopri"], ["f443", "Mappa"], ["f5ea", "Itinerari"], ["f536", "Sa Mesa"], ["f4ac", "Profilo"]];

const code = esbuild.buildSync({
  stdin: { contents: `import { mountIsland } from "@/src/island/engine"; import { toLights } from "@/src/island/lights"; window.Lumi = { mountIsland, toLights };`, resolveDir: root, loader: "ts" },
  bundle: true, write: false, format: "iife", alias: { "@": root },
}).outputFiles[0].text;
const events = JSON.parse(fs.readFileSync(path.join(root, "../sito/data/eventi.json"), "utf8")).map((e) => ({ latitude: e.la, longitude: e.lo, location_name: e.p, address_complete: e.c }));

const html = `<!DOCTYPE html><meta charset="utf-8"><style>
${face("LumiScritta_900", "LumiScritta-Black")}${face("LumiTesto_500", "LumiTesto-Medium")}${face("LumiTesto_600", "LumiTesto-SemiBold")}${face("LumiCorsivo_600", "LumiCorsivo")}${face("Ionicons", "Ionicons-8")}
body{margin:0;width:${W}px;height:${H}px;position:relative;overflow:hidden;background:#FCEFF2;color:#143A68}
#isola{position:absolute;inset:0 0 104px}
#logo{position:absolute;left:28px;top:20px;display:flex;align-items:center;gap:16px;background:#fff;border-radius:22px;padding:8px 24px 8px 12px;font:600 25px/1.2 LumiCorsivo_600}
#logo img{height:72px}
#barra{position:absolute;inset:auto 0 0;height:104px;background:#FCEFF2;border-top:2px solid #E59BB0;display:flex;align-items:center;justify-content:space-around;padding:0 40px;box-sizing:border-box;font:24px LumiTesto_600}
#barra span{display:flex;align-items:center;gap:10px;padding:14px 22px;border-radius:99px}
#barra i{font:normal 34px/1 Ionicons}
#barra span:first-child{background:#1F5697;color:#FFF0A6}
</style><div id="isola"></div>
<div id="logo"><img src="${b64("assets/images/lumi-logo-transparent.png", "image/png")}"><div>Mappa digitale degli<br>eventi in Sardegna</div></div>
<div id="barra">${TABS.map(([c, t]) => `<span><i>&#x${c};</i>${t}</span>`).join("")}</div>
<script>${code.replace(/<\/script/g, "<\\/script")}</script>`;

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: W, height: H }, reducedMotion: "reduce" });
  page.on("console", (m) => console.log(m.text())); page.on("pageerror", (e) => console.log(String(e)));
  await page.setContent(html);
  await page.evaluate(async (list) => {
    await Promise.all([...document.fonts].map((f) => f.load()));
    window.Lumi.mountIsland(document.getElementById("isola"), { select() {}, zoomed() {} }).setLights(window.Lumi.toLights(list));
  }, events);
  await page.waitForTimeout(2500);
  await page.screenshot({ path: path.join(root, "public/anteprima-app.jpg"), type: "jpeg", quality: 88 });
  await browser.close();
})();
