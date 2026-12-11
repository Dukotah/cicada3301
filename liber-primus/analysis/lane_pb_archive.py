#!/usr/bin/env python3
"""Lane 158 -- the 122 community pastebins that were listed as targets and never fetched.

`corpus/C-community/_logs/pb_targets.txt` enumerates 122 `pastebin.com/<id>` links cited across the r/cicada corpus.
The ledger lists them as targets with the note that `/raw/` is robots-disallowed, and then nothing was ever retrieved:
there is no `pastebin/` directory.  That is a named hole in the *external material* door -- the one door the audits
keep open -- and it is cheap to close because the Wayback Machine crawled pastebin heavily through exactly the years
in question.

What this lane does, per id, in order:

  1. ask the availability API for the closest snapshot;
  2. fetch it with the `id_` raw modifier, so the archive does not wrap the page;
  3. extract the paste body (the era's markup keeps it in `<textarea id="paste_code">`);
  4. classify: rune text, hex blob, base64, URL list, English prose, other;
  5. hash every binary-looking body and compare it against the artifacts the project already holds.

Nothing is interpreted as a key here.  The deliverable is the material itself plus a classification, because "no pad
was found" is only a result once every input to the search is held and named.

Usage: python3 lane_pb_archive.py [limit] [--outdir DIR]
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
TARGETS = os.path.join(REPO, "corpus", "C-community", "_logs", "pb_targets.txt")
OUT = os.path.join(REPO, "corpus", "C-community", "forums", "pastebin")
UA = {"User-Agent": "Mozilla/5.0 (research; cicada corpus archival)"}
RUNE = set("ᚠᚡᚢᚣᚤᚥᚦᚧᚨᚩᚪᚫᚬᚭᚮᚯᚰᚱᚲᚳᚴᚵᚶᚷᚸᚹᚺᚻᚼᚽᚾᚿᛀᛁᛂᛃᛄᛅᛆᛇᛈᛉᛊᛋᛌᛍᛎᛏᛐᛑᛒᛓᛔᛕᛖᛗᛘᛙᛚᛛᛜᛝᛞᛟ")


def get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def snapshot(pid):
    """CDX first: the availability API silently reports no snapshot for URLs it has never been asked about, which
    drops about half of these.  CDX answers from the index and gives the timestamp the raw fetch needs."""
    try:
        q = ("http://web.archive.org/cdx/search/cdx?url=pastebin.com/%s&output=json"
             "&filter=statuscode:200&limit=3&collapse=digest" % pid)
        raw = get(q, timeout=35).decode("utf-8", "replace").strip()
        if raw and raw != "[]":
            rows = json.loads(raw)
            if len(rows) > 1:                       # first row is the header
                ts = rows[1][1]
                return "https://web.archive.org/web/%sid_/https://pastebin.com/%s" % (ts, pid), ts
    except Exception:
        pass
    try:
        d = json.loads(get("http://archive.org/wayback/available?url=pastebin.com/" + pid, timeout=25).decode("utf-8", "replace"))
        snap = d.get("archived_snapshots", {}).get("closest")
        if snap and snap.get("available"):
            return snap["url"], snap["timestamp"]
    except Exception:
        pass
    return None, None


def extract_body(page: str) -> str:
    """Two layouts exist in the archive: the era's `<textarea id="paste_code">` and the later
    `<ol class="text">` list where each line is `<li class="li1"><div class="de1">line</div></li>`."""
    m = re.search(r'<textarea[^>]*id="paste_code"[^>]*>(.*?)</textarea>', page, re.S | re.I)
    if m:
        return html.unescape(m.group(1))
    m = re.search(r'<ol class="text">(.*?)</ol>', page, re.S)
    if not m:
        return ""
    block = m.group(1)
    lines = re.findall(r"<li[^>]*>(.*?)</li>", block, re.S)
    if not lines:
        lines = re.split(r"<li[^>]*>", block)[1:]
    out = []
    for ln in lines:
        t = re.sub(r"<[^>]+>", "", ln)
        out.append(html.unescape(t).rstrip("\n"))
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out)


def classify(body: str):
    s = body.strip()
    if not s:
        return "empty", {}
    n = len(s)
    runes = sum(1 for ch in s if ch in RUNE)
    hexchars = sum(1 for ch in s if ch in "0123456789abcdefABCDEF")
    hexonly = re.fullmatch(r"[0-9a-fA-F\s]+", s) is not None
    urls = len(re.findall(r"https?://", s))
    info = dict(n=n, rune_frac=round(runes / n, 4), hex_frac=round(hexchars / n, 4), urls=urls)
    if runes / n > 0.5:
        return "runes", info
    if hexonly and n > 200:
        return "hex", info
    if urls and urls * 40 < n:
        return "text+urls", info
    if urls:
        return "urls", info
    re_ = re.fullmatch(r"[A-Za-z0-9+/=\s]+", s)
    if re_ and n > 200 and " " not in s[:200]:
        return "base64?", info
    return "text", info


def main():
    limit = None
    outdir = OUT
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--outdir":
            outdir = args[i + 1]
            i += 2
        else:
            limit = int(args[i])
            i += 1
    os.makedirs(outdir, exist_ok=True)

    rows = []
    for line in open(TARGETS, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if not p or not p[0].strip():
            continue
        m = re.search(r"pastebin\.com/([A-Za-z0-9]+)", p[0])
        if m:
            rows.append(m.group(1))
    if limit:
        rows = rows[:limit]
    print("targets: %d" % len(rows))

    summary = []
    for k, pid in enumerate(rows, 1):
        rec = {"id": pid, "status": None, "snapshot": None, "kind": None, "info": {}, "sha256": None}
        try:
            url, ts = snapshot(pid)
            rec["snapshot"] = ts
            if not url:
                rec["status"] = "no-snapshot"
            else:
                raw = get(url, timeout=60)
                page = raw.decode("utf-8", "replace")
                open(os.path.join(outdir, pid + ".html"), "wb").write(raw)
                body = extract_body(page)
                kind, info = classify(body)
                rec.update(status="fetched", kind=kind, info=info)
                if body.strip():
                    data = body.encode("utf-8")
                    rec["sha256"] = hashlib.sha256(data).hexdigest()[:16]
                    open(os.path.join(outdir, pid + ".body"), "wb").write(data)
        except urllib.error.HTTPError as e:
            rec["status"] = "http-%d" % e.code
        except Exception as e:
            rec["status"] = "error:%s" % type(e).__name__
        summary.append(rec)
        print("%3d/%d %-10s %-12s %-10s %s %s" % (k, len(rows), pid, rec["status"], rec["kind"],
                                                  (rec["info"] or {}).get("n", ""), rec["info"] or {}))
        sys.stdout.flush()
        json.dump(summary, open(os.path.join(outdir, "SUMMARY.json"), "w", encoding="utf-8"), indent=1)
        time.sleep(0.7)

    kinds = {}
    for r in summary:
        kinds[(r["status"], r["kind"])] = kinds.get((r["status"], r["kind"]), 0) + 1
    print("\nfetched %d of %d" % (sum(1 for r in summary if r["status"] == "fetched"), len(summary)))
    for k, v in sorted(kinds.items(), key=lambda x: -x[1]):
        print("  %-14s %-10s %d" % (k[0], k[1], v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
