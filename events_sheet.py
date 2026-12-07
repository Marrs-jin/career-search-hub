"""Conference and event calendar for the Networking tab (standard library only).

Reads the public "Tech Policy Conferences" Google Sheet (one tab per year, e.g. "2026 Conferences") as CSV, fixes its date quirks,
and caches the result in data/events.json. The Hub calls load(); nothing else writes that file.
Tabs for the current year and later are read, so a "2027 Conferences" tab is picked up by itself when the sheet's owner adds it.
"""
import csv, io, json, os, re, time
from datetime import date, datetime

SHEET_ID = "1V19O7CI7lMKXRJuzz4oS26La0KM-wD3XtA1sHJa9HFs"
SHEET_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/htmlview"
FALLBACK_TABS = [("2026 Conferences", "1572850383")]
FIX_TAGS = {"philantrophy": "Philanthropy"}
STALE_HOURS = 24


def _tabs(get):
    """Return [(tab name, gid)] for tabs whose name starts with a year >= this year. Falls back to the known 2026 tab."""
    st, _f, body, _e = get(SHEET_URL)
    found = []
    if st == 200 and body:
        for m in re.finditer(r'items\.push\(\{name: "([^"]+)", pageUrl: "[^"]*", gid: "(\d+)"', body):
            y = re.match(r"(\d{4})\b", m.group(1))
            if y and int(y.group(1)) >= date.today().year:
                found.append((m.group(1), m.group(2)))
    return found or FALLBACK_TABS


def _d(s):
    try:
        return datetime.strptime((s or "").strip(), "%m/%d/%Y").date()
    except ValueError:
        return None


def _rows(text, tab):
    out = []
    for r in csv.reader(io.StringIO(text)):
        r = [(c or "").strip() for c in r] + [""] * 7
        if r[0].lower() == "start date" or not r[2]:
            continue
        a, b = _d(r[0]), _d(r[1])
        if a and (not b or b < a):  # the sheet's end dates sometimes carry last year's year
            try:
                b = b.replace(year=a.year) if b else a
            except ValueError:
                b = a
            if b < a:
                b = a
        tags = [FIX_TAGS.get(t.strip().lower(), t.strip()) for t in r[5].split(",") if t.strip()]
        out.append({"start": a.isoformat() if a else "", "end": b.isoformat() if b else "", "name": r[2], "organizer": r[3], "location": r[4], "tags": tags,
                    "url": r[6] if r[6].startswith("http") else "", "tab": tab})
    return out


def _fetch(get):
    events, names, errs = [], [], []
    for name, gid in _tabs(get):
        st, _f, body, err = get(f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}")
        if st != 200 or not body:
            errs.append(f"{name}: {err or 'HTTP ' + str(st)}")
            continue
        names.append(name)
        events += _rows(body, name)
    seen, uniq = set(), []
    for e in sorted(events, key=lambda e: (e["start"] or "9999", e["name"].lower())):
        k = (e["name"].lower(), e["start"])
        if k not in seen:
            seen.add(k)
            uniq.append(e)
    return {"fetched": time.time(), "source": SHEET_URL, "tabs": names, "events": uniq, "error": "; ".join(errs)}


def load(data_dir, get, force=False):
    """Cached events; re-read the sheet when forced, missing, or older than a day. A failed read keeps the older cache."""
    path = os.path.join(data_dir, "events.json")
    old = None
    try:
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        pass
    if old and not force and time.time() - old.get("fetched", 0) < STALE_HOURS * 3600:
        return old
    new = _fetch(get)
    if not new["events"] and old:
        old["error"] = new["error"] or "The sheet returned no events; showing the last saved list."
        return old
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    return new
