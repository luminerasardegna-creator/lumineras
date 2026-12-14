"""Find event data that websites already publish in a machine-readable form,
so the importer can skip the (paid) AI.

Channels, cheapest first:
  - "tribe":  WordPress "The Events Calendar" REST API  (/wp-json/tribe/events/v1/events)
  - "ics":    an iCal calendar linked from the page (.ics, webcal://, ?ical=1)
  - "jsonld": schema.org Event objects embedded in the page
  - "rss":    an RSS/Atom feed whose items are event pages (used only if those pages carry JSON-LD)
"""
import json
import re
from datetime import datetime, timezone
from html import unescape
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx

from core import log

_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; LUMI/1.0; +https://lumineras-frontend.vercel.app)"}


def _abs(base: str, href: str) -> str:
    href = unescape(href.strip())
    if href.startswith("webcal://"):
        href = "https://" + href[len("webcal://"):]
    return urljoin(base, href)


def all_jsonld_events(html: str) -> list:
    """Every schema.org Event object in the page (listing pages often contain many)."""
    out = []
    for b in re.findall(r'<script[^>]+application/ld\+json[^>]*>([\s\S]*?)</script>', html or "", re.I):
        try:
            data = json.loads(b.strip())
        except Exception:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            it = stack.pop(0)
            if isinstance(it, list):
                stack.extend(it)
                continue
            if not isinstance(it, dict):
                continue
            if isinstance(it.get("@graph"), list):
                stack.extend(it["@graph"])
            if isinstance(it.get("itemListElement"), list):
                for el in it["itemListElement"]:
                    stack.append(el.get("item", el) if isinstance(el, dict) else el)
            typ = it.get("@type")
            types = typ if isinstance(typ, list) else [typ]
            if any(isinstance(t, str) and t.endswith("Event") for t in types) and it.get("name") and it.get("startDate"):
                out.append(it)
    return out


def find_ics_links(html: str, base: str) -> list:
    links = set()
    for href in re.findall(r'href=["\']([^"\']+)["\']', html or "", re.I):
        h = href.lower()
        if h.endswith(".ics") or h.startswith("webcal:") or "ical=1" in h or "/ical" in h or "format=ical" in h:
            links.add(_abs(base, href))
    return sorted(links)[:3]


def find_feed_links(html: str, base: str) -> list:
    links = []
    for tag in re.findall(r'<link[^>]+>', html or "", re.I):
        if re.search(r'type=["\']application/(rss|atom)\+xml["\']', tag, re.I):
            m = re.search(r'href=["\']([^"\']+)["\']', tag, re.I)
            if m:
                links.append(_abs(base, m.group(1)))
    # prefer event-specific feeds
    links.sort(key=lambda u: 0 if re.search(r"event|eventi|agenda|calendar", u, re.I) else 1)
    return links[:2]


def looks_like_wordpress(html: str) -> bool:
    return "wp-content" in (html or "") or "wp-json" in (html or "")


async def fetch_tribe_events(page_url: str, html: str, limit: int = 50) -> Optional[list]:
    """WordPress 'The Events Calendar' API. Returns schema.org-like dicts, or None if absent."""
    if not looks_like_wordpress(html) and "tribe-events" not in (html or ""):
        return None
    p = urlparse(page_url)
    api = f"{p.scheme}://{p.netloc}/wp-json/tribe/events/v1/events"
    params = {"per_page": str(limit), "start_date": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers=_HEADERS) as h:
            r = await h.get(api, params=params)
        if r.status_code != 200 or "application/json" not in r.headers.get("content-type", ""):
            return None
        data = r.json()
    except Exception:
        return None
    events = data.get("events") if isinstance(data, dict) else None
    if not isinstance(events, list):
        return None
    out = []
    for e in events:
        venue = e.get("venue") if isinstance(e.get("venue"), dict) else {}
        img = e.get("image") if isinstance(e.get("image"), dict) else {}
        cost = str(e.get("cost") or "").strip()
        price = None
        m = re.search(r"(\d+(?:[.,]\d+)?)", cost)
        if m:
            price = m.group(1).replace(",", ".")
        ld = {
            "@type": "Event",
            "name": unescape(e.get("title") or ""),
            "description": re.sub(r"<[^>]+>", " ", unescape(e.get("description") or "")),
            "startDate": e.get("start_date"),
            "endDate": e.get("end_date"),
            "url": e.get("url"),
            "image": img.get("url"),
            "location": {
                "name": unescape(venue.get("venue") or ""),
                "geo": {"latitude": venue.get("geo_lat"), "longitude": venue.get("geo_lng")}
                if venue.get("geo_lat") else {},
                "address": {"streetAddress": venue.get("address") or "", "addressLocality": venue.get("city") or ""},
            },
        }
        if price:
            ld["offers"] = {"price": price}
        if ld["name"] and ld["startDate"]:
            out.append(ld)
    return out


async def fetch_text(url: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers=_HEADERS) as h:
            r = await h.get(url)
        return r.text if r.status_code == 200 else ""
    except Exception as e:
        log.warning(f"structured fetch {url}: {e}")
        return ""


def feed_item_links(xml: str, limit: int = 15) -> list:
    links = re.findall(r"<item[\s\S]*?<link>([^<]+)</link>", xml or "", re.I)
    if not links:  # Atom
        links = re.findall(r'<entry[\s\S]*?<link[^>]+href=["\']([^"\']+)["\']', xml or "", re.I)
    seen, out = set(), []
    for l in links:
        l = unescape(l.strip())
        if l and l not in seen:
            seen.add(l)
            out.append(l)
    return out[:limit]


# --------------------- text trimming for the AI ---------------------
_MONTHS = ("gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|"
           "gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|"
           "lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica|oggi|domani|stasera")
_DATE_RE = re.compile(
    rf"(\b\d{{1,2}}[/.\-]\d{{1,2}}([/.\-]\d{{2,4}})?\b)|(\b\d{{1,2}}\s+({_MONTHS})\b)|(\b({_MONTHS})\b)|(\bore\s*\d{{1,2}}[:.]?\d{{0,2}})|(\b\d{{1,2}}[:.]\d{{2}}\b)",
    re.I)


def trim_for_ai(text: str, max_chars: int = 5000, context_lines: int = 2) -> str:
    """Keep only the lines near a date/time (plus a little context): menus, cookie banners
    and footers are dropped, so each AI call is smaller and cheaper. Short texts are untouched."""
    text = text or ""
    if len(text) <= 2500:
        return text
    lines = [l.strip() for l in re.split(r"[\r\n]+|(?<=[.!?])\s{2,}", text) if l.strip()]
    if len(lines) < 5:  # one long blob: cut around the date matches instead
        keep_spans = []
        for m in _DATE_RE.finditer(text):
            keep_spans.append((max(0, m.start() - 300), min(len(text), m.end() + 300)))
        if not keep_spans:
            return text[:max_chars]
        merged = []
        for a, b in sorted(keep_spans):
            if merged and a <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        return " … ".join(text[a:b] for a, b in merged)[:max_chars]
    keep = set()
    for i, l in enumerate(lines):
        if _DATE_RE.search(l):
            keep.update(range(max(0, i - context_lines), min(len(lines), i + context_lines + 1)))
    if not keep:
        return text[:max_chars]
    out, prev = [], -2
    for i in sorted(keep):
        if i != prev + 1:
            out.append("…")
        out.append(lines[i])
        prev = i
    return "\n".join(out)[:max_chars]
