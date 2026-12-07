#!/usr/bin/env python3
"""Your own fit scores on passed listings -> data/fit_feedback.json and data/fit_feedback.md.

When you pass a job in the Daily Hub you can give the fit score you think it deserves (same scale as the Hub's number)
and say why. hub.py saves that on the mark (own_fit, why, snap = what the Hub thought at that moment) and calls
write_report() after every pass. Claude reads fit_feedback.md before retuning the search (keywords in ats_scan.py,
the web queries, the weights), so what you tell the Hub changes the next search.

Run by hand:  python3 fit_feedback.py            (reads data/hub.json, rewrites the two files, prints the summary)
"""
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
STOP = set("the and for with from of in at to a an & or senior sr lead manager associate analyst specialist".split())


def rows_from(hub, lookup=None):
    """One row per passed listing that carries something to learn from (an own score, an explanation or a quick reason)."""
    out = []
    for jid, m in (hub.get("marks") or {}).items():
        if m.get("state") != "declined":
            continue
        snap = m.get("snap") or {}
        if not snap and lookup:  # passes made before scores were recorded: fill in what the listing is, without a Hub score
            try:
                v = lookup(jid) or {}
                snap = {"employer": v.get("employer", ""), "title": v.get("title", ""), "loc": v.get("loc", ""), "group": v.get("group", ""), "mode": v.get("mode", "")}
            except Exception:
                snap = {}
        own, why, reason = m.get("own_fit"), (m.get("why") or "").strip(), (m.get("reason") or "").strip()
        if own is None and not why and not reason:
            continue
        hubfit = snap.get("hub_fit")
        out.append({"id": jid, "date": m.get("passed_on") or m.get("updated") or "", "employer": snap.get("employer", ""), "title": snap.get("title", ""),
                    "loc": snap.get("loc", ""), "group": snap.get("group", ""), "mode": snap.get("mode", ""), "flags": snap.get("flags", []),
                    "hub_fit": hubfit, "own_fit": own, "delta": (round(own - hubfit, 1) if own is not None and hubfit is not None else None),
                    "reason": reason, "why": why})
    out.sort(key=lambda r: r["date"], reverse=True)
    return out


def _tokens(title):
    return {w for w in re.findall(r"[a-z]{4,}", (title or "").lower()) if w not in STOP}


def summarize(rows):
    scored = [r for r in rows if r["delta"] is not None]
    S = {"updated": datetime.now().isoformat(timespec="seconds"), "passes_with_feedback": len(rows), "with_own_score": len(scored)}
    if scored:
        S["mean_delta"] = round(sum(r["delta"] for r in scored) / len(scored), 2)  # own minus Hub: negative = the Hub scored these too high
        S["hub_too_high"] = sum(1 for r in scored if r["delta"] <= -2)
        S["hub_too_low"] = sum(1 for r in scored if r["delta"] >= 2)
    reasons = defaultdict(int)
    for r in rows:
        if r["reason"]:
            reasons[r["reason"]] += 1
    S["reasons"] = dict(sorted(reasons.items(), key=lambda kv: -kv[1]))
    tok, emp = defaultdict(list), defaultdict(list)
    for r in scored:
        for t in _tokens(r["title"]):
            tok[t].append(r["delta"])
        if r["employer"]:
            emp[r["employer"]].append(r["delta"])
    pick = lambda d, n: sorted(((k, round(sum(v) / len(v), 1), len(v)) for k, v in d.items() if len(v) >= n), key=lambda x: x[1])
    S["title_words"] = [{"word": k, "mean_delta": m, "n": n} for k, m, n in pick(tok, 2)]   # needs 2+ passes before a word is shown
    S["employers"] = [{"employer": k, "mean_delta": m, "n": n} for k, m, n in pick(emp, 2)]
    return S


def markdown(rows, S):
    L = ["# Fit feedback from passed listings", "",
         f"Updated {S['updated']}. Own score = what you said the job deserved; delta = own minus the Hub's score at the time (negative: the Hub rated it too high).", "",
         f"- Passes with feedback: {S['passes_with_feedback']}, with an own score: {S['with_own_score']}"]
    if "mean_delta" in S:
        L.append(f"- Average delta {S['mean_delta']:+}; Hub too high (delta -2 or worse): {S['hub_too_high']}; Hub too low (+2 or better): {S['hub_too_low']}")
    if S["reasons"]:
        L += ["", "## Quick reasons", ""] + [f"- {k}: {v}" for k, v in S["reasons"].items()]
    if S["title_words"]:
        L += ["", "## Title words the Hub misjudges (2+ passes)", ""] + [f"- {x['word']}: {x['mean_delta']:+} over {x['n']}" for x in S["title_words"]]
    if S["employers"]:
        L += ["", "## Employers the Hub misjudges (2+ passes)", ""] + [f"- {x['employer']}: {x['mean_delta']:+} over {x['n']}" for x in S["employers"]]
    L += ["", "## Passes, newest first", ""]
    for r in rows[:60]:
        sc = "" if r["own_fit"] is None else f"Hub {r['hub_fit']} -> you {r['own_fit']} ({r['delta']:+})" if r["delta"] is not None else f"you {r['own_fit']}"
        L.append(f"- {r['date']} | {r['employer']} | {r['title']} | {sc} | {r['reason']}".rstrip(" |"))
        if r["why"]:
            L.append(f"  - why: {r['why']}")
    L += ["", "How Claude uses this: before the next search, read this file; raise or lower the matching weights/keywords in ats_scan.py (POS/NEG) and the web queries,",
          "and say in one line what changed. Do not change weights from fewer than ~10 passes with an own score."]
    return "\n".join(L) + "\n"


def write_report(hub, data_dir, lookup=None):
    rows = rows_from(hub, lookup)
    S = summarize(rows)
    tmp = os.path.join(data_dir, "fit_feedback.json.tmp")
    with open(tmp, "w") as f:
        json.dump({"summary": S, "rows": rows}, f, indent=1)
    os.replace(tmp, os.path.join(data_dir, "fit_feedback.json"))
    tmp = os.path.join(data_dir, "fit_feedback.md.tmp")
    with open(tmp, "w") as f:
        f.write(markdown(rows, S))
    os.replace(tmp, os.path.join(data_dir, "fit_feedback.md"))
    return S


if __name__ == "__main__":
    d = os.path.join(HERE, "data")
    hub = json.load(open(os.path.join(d, "hub.json")))
    write_report(hub, d)
    sys.stdout.write(open(os.path.join(d, "fit_feedback.md")).read())
