"""The letters and icons of the web app, made small for the browser. Run it from frontend/ after changing a font or adding many icons:
    pip install fonttools brotli && python3 scripts/fonts-web.py
It writes public/assets/w/*.woff2 and the block between the FONTS marks of public/index.html.
Icons: the browser takes only the small file with the icons found in the code; for an icon that is not there
it fetches the whole set by itself, so a new icon always shows, even before this is run again."""
import glob
import hashlib
import io
import json
import os
import re

from fontTools import subset
from fontTools.ttLib import TTFont

OUT, PAGE = "public/assets/w", "public/index.html"
ICONS = "node_modules/@react-native-vector-icons/ionicons"
TEXT = {"LumiTesto_400": "LumiTesto-Regular", "LumiTesto_600": "LumiTesto-SemiBold", "LumiTesto_500": "LumiTesto-Medium", "LumiElegante_600": "LumiElegante-SemiBold",
        "LumiScritta_900": "LumiScritta-Black", "LumiCorsivo_600": "LumiCorsivo-SemiBold", "LumiMotto_500": "LumiMotto-Italic",
        "LumiTelaio_800": "LumiTelaio-ExtraBold", "LumiMesa_400": "LumiMesa-Regular", "LumiMesa_700": "LumiMesa-Bold"}
FIRST = ["LumiTesto_400", "LumiTesto_600", "LumiElegante_600", "LumiScritta_900"]   # on every first screen: asked before the code


def save(font, name):
    font.flavor, b = "woff2", io.BytesIO()
    font.recalcTimestamp = False
    font.save(b)
    path = f"{OUT}/{name}-{hashlib.md5(b.getvalue()).hexdigest()[:8]}.woff2"
    open(path, "wb").write(b.getvalue())
    return path.removeprefix("public")


os.makedirs(OUT, exist_ok=True)
for old in glob.glob(f"{OUT}/*.woff2"):
    os.remove(old)
rule = "@font-face{{font-family:{0};src:url({1}) format('woff2');font-display:{2}{3}}}".format
css, ahead = [], []
for family, file in TEXT.items():
    url = save(TTFont(f"assets/fonts/{file}.ttf", recalcTimestamp=False), file)
    css.append(rule(family, url, "swap", ""))
    if family in FIRST:
        ahead.append(url)

glyphs = json.load(open(f"{ICONS}/glyphmaps/Ionicons.json"))
code = "".join(open(f, encoding="utf8").read() for d in ("app", "src") for f in sorted(glob.glob(f"{d}/**/*.ts*", recursive=True)))
code += "".join(open(f, encoding="utf8").read() for f in sorted(glob.glob("../backend/*.py")))
words = set(re.findall(r"""["'`]([a-z0-9-]+)["'`]""", code)) & set(glyphs)
used = sorted({glyphs[n] for w in words for n in (w, f"{w}-outline") if n in glyphs})
whole = f"{ICONS}/fonts/Ionicons.ttf"
css.append(rule("Ionicons", save(TTFont(whole, recalcTimestamp=False), "Ionicons"), "block", ""))
small, opts = TTFont(whole, recalcTimestamp=False), subset.Options()
opts.hinting = False
s = subset.Subsetter(opts)
s.populate(unicodes=used)
s.subset(small)
url = save(small, "Ionicons-usate")
# the last rule wins for the letters it names
css.append(rule("Ionicons", url, "block", ";unicode-range:" + ",".join(f"U+{u:X}" for u in used)))
ahead.append(url)

block = "".join(f'    <link rel="preload" href="{u}" as="font" type="font/woff2" crossorigin />\n' for u in ahead) + "    <style>\n" + "".join(f"      {c}\n" for c in css) + "    </style>\n"
page = open(PAGE, encoding="utf8").read()
page, n = re.subn(r"(<!-- FONTS:[^\n]*\n).*?(    <!-- /FONTS -->)", lambda m: m[1] + block + m[2], page, flags=re.S)
assert n == 1, "marks not found"
open(PAGE, "w", encoding="utf8").write(page)
print(len(words), "icon names;", {os.path.basename(f): os.path.getsize(f) for f in glob.glob(f"{OUT}/*")})
