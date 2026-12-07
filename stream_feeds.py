#!/usr/bin/env python3
"""Pull newsletter and podcast feeds into data/stream.json. Standard library only; no tokens.

  python3 stream_feeds.py --check   test every source and print a table, write nothing
  python3 stream_feeds.py           fetch and update data/stream.json
Reads data/feeds.json. Never touches hub.json.
"""
import argparse, gzip, html, json, os, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
FEEDS = os.path.join(HERE, "data", "feeds.json")
OUT = os.path.join(HERE, "data", "stream.json")
UA = "Mozilla/5.0 (DailyHub feed reader)"
KEEP_DAYS = 14
PER_FEED = 15
MAX_BYTES = 30_000_000


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("feed too large")
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def resolve(src):
    """Return the feed address, asking Apple's podcast directory when needed."""
    if src.get("feed"):
        return src["feed"]
    if src.get("apple_id"):
        q = "https://itunes.apple.com/lookup?" + urllib.parse.urlencode({"id": src["apple_id"]})
    else:
        q = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
            {"media": "podcast", "limit": 10, "term": src["podcast_search"]})
    results = json.loads(get(q)).get("results", [])
    if not src.get("apple_id"):
        want = norm(src["podcast_search"])
        exact = [r for r in results if norm(r.get("collectionName")) == want]
        if not exact:
            names = "; ".join(r.get("collectionName", "?") for r in results[:4]) or "nothing"
            raise LookupError(f"no exact name match (directory returned: {names})")
        results = exact
    for r in results:
        if r.get("feedUrl"):
            return r["feedUrl"]
    raise LookupError("directory has no feed address")


def text(el, *tags):
    for t in tags:
        found = el.find(t)
        if found is not None and (found.text or "").strip():
            return found.text.strip()
    return ""


def when(s):
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def plain(s, limit=280):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = " ".join(s.split())
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + "..."


def parse(data):
    if b"<!ENTITY" in data[:5000]:
        raise ValueError("feed declares XML entities; refused")
    root = ET.fromstring(data)
    A = "{http://www.w3.org/2005/Atom}"
    items = []
    for e in root.iter("item"):
        link = text(e, "link") or text(e, "guid")
        enc = e.find("enclosure")
        if not link.startswith("http") and enc is not None:
            link = enc.get("url", "")   # some podcast feeds give only the audio file
        items.append((text(e, "title"), link, text(e, "pubDate"),
                      text(e, "description"), text(e, "guid")))
    for e in root.iter(A + "entry"):
        ln = e.find(A + "link")
        items.append((text(e, A + "title"), ln.get("href", "") if ln is not None else "",
                      text(e, A + "published", A + "updated"), text(e, A + "summary", A + "content"),
                      text(e, A + "id")))
    out = []
    for title, link, date, summary, guid in items:
        d = when(date)
        if not link.startswith(("http://", "https://")):
            link = ""
        if title and d:
            out.append({"id": guid or link or title, "title": plain(title, 200), "link": link,
                        "date": d.astimezone(timezone.utc).isoformat(), "summary": plain(summary)})
    return sorted(out, key=lambda i: i["date"], reverse=True)


def fetch(src):
    try:
        url = resolve(src)
        items = parse(get(url))
        if not items:
            raise ValueError("no dated items found")
        return src, url, items, ""
    except Exception as e:
        return src, "", [], f"{type(e).__name__}: {e}"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="test sources, write nothing")
    args = ap.parse_args()
    if not os.path.exists(FEEDS):  # first run: write a small starter list you can edit
        os.makedirs(os.path.dirname(FEEDS), exist_ok=True)
        with open(FEEDS, "w", encoding="utf-8") as f:
            json.dump({"_help": "Each source needs one of: feed (RSS/Atom address), apple_id, podcast_search (exact show name). Set enabled to false to mute. Add your own newsletters and podcasts here.",
                       "sources": [{"name": "Import AI", "type": "newsletter", "topic": "AI research and policy", "feed": "https://importai.substack.com/feed", "enabled": True},
                                   {"name": "Tech Policy Press", "type": "newsletter", "topic": "Tech policy and society", "feed": "https://techpolicy.press/rss/feed.xml", "enabled": True}]}, f, indent=1)
    with open(FEEDS, encoding="utf-8") as f:
        sources = [s for s in json.load(f)["sources"] if s.get("enabled", True)]
    try:
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {"items": []}
    seen = {i["key"]: i["first_seen"] for i in old.get("items", [])}
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=KEEP_DAYS)).isoformat()
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(fetch, sources))
    rows, status, failed = [], [], 0
    print(f"{'SOURCE':30} {'RESULT':6} {'LAST 14D':>8}  NEWEST")
    for src, url, items, err in results:
        recent = [i for i in items if i["date"] >= cutoff][:PER_FEED]
        status.append({"source": src["name"], "feed": url, "ok": not err, "error": err,
                       "newest": items[0]["date"] if items else ""})
        if err:
            failed += 1
            print(f"{src['name'][:30]:30} {'FAIL':6} {'-':>8}  {err}")
            # keep what we already had for a source that failed today
            rows += [i for i in old.get("items", []) if i["source"] == src["name"] and i["date"] >= cutoff]
            continue
        print(f"{src['name'][:30]:30} {'OK':6} {len(recent):>8}  {items[0]['date'][:10]}  {items[0]['title'][:60]}")
        for i in recent:
            key = f"{src['name']}|{i.pop('id')}"
            rows.append({**i, "key": key, "source": src["name"], "type": src["type"],
                         "topic": src.get("topic", ""), "first_seen": seen.get(key, now.isoformat())})
    print(f"\n{len(results) - failed} of {len(results)} sources OK")
    if not args.check:
        rows.sort(key=lambda i: i["date"], reverse=True)
        tmp = OUT + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"fetched": now.isoformat(), "sources": status, "items": rows}, f, indent=1, ensure_ascii=False)
        os.replace(tmp, OUT)
        new = sum(1 for i in rows if i["key"] not in seen)
        print(f"Wrote {len(rows)} items ({new} new) to {OUT}")
    sys.exit(1 if failed == len(results) else 0)


if __name__ == "__main__":
    main()
