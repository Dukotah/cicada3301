"""Build challenges/c22/stream_map.json: unsolved-stream rune index -> physical location.

    python challenges/c22/build_stream_map.py          # writes stream_map.json and validates it

Coordinates. The stream is the 12,956-rune unsolved LP2 stream (segments 0-54 of
data/krisyotam_runes.txt, the same object as D-01 / T7). A CUT is a position between two runes:
cut c sits immediately BEFORE rune index c (so cut 0 is the stream start, and cut 12956 == cut 0 on
the circle the checker works on). Every boundary below is a cut. Book page = segment (< 50) or
segment + 1 (>= 50): liber-primus/data/PAGE-NUMBERING.md.

Sources (all committed, nothing fetched):
  PAGE, LINE, SENTENCE, LATTICE, SECTION, NUMERAL  <- the structural markers inside krisyotam_runes.txt
        '%' page, '/' line end, '.' sentence separator (the 4-dot diamond, njloof #16), '&' 13-dot
        lattice, '$' the section delimiter used by round44/P1-red-ink (A2: "10 `$`-delimited canon
        segments"; its glyph meaning is still unmapped), digits = the inline margin numerals 1-5, 7.
  RED, DROPCAP  <- liber-primus/analysis/round44/P1-red-ink/channel.json ('full' selection, 213 canon
        runes, from the R44-P1-RED-CENSUS pixel census of the relikd masters).
RED boundaries are the ink transitions: the first rune of every maximal red run and the first rune
after it. DROPCAP boundaries are the 13 red drop-cap initials (cut before the initial).
"""
import bisect
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import _common as C  # noqa: E402

N_STREAM = 12956
TYPES = ["PAGE", "LINE", "SENTENCE", "LATTICE", "SECTION", "NUMERAL", "RED", "DROPCAP"]
KRIS = os.path.join(C.LP, "data", "krisyotam_runes.txt")
REDF = os.path.join(C.LP, "analysis", "round44", "P1-red-ink", "channel.json")
OUT = os.path.join(HERE, "stream_map.json")

ANNOTATION_GAPS = [
    "LINE/SENTENCE/LATTICE/SECTION/NUMERAL come from ONE lineage (krisyotam, descended from the 2017 root); "
    "no line break has been re-read against the page image by two independent readers (C4-style).",
    "Line breaks are rune-line ends only; the physical line count per page (12-13 in the file) has not been "
    "checked against the printed page, and mid-line page furniture is not recorded.",
    "RED is the R44 census rule (R-(G+B)/2>40 & R>120 & G<80, components >= 20 px): sub-20-px red and any "
    "non-red second ink tone are invisible. Pages 56-57 (solved) are outside the stream.",
    "The '$' glyph is unmapped (njloof #16); it is used here only as the section delimiter round44 used.",
    "Not annotated at all: p15 grid cell boundaries, chapter-glyph / ornament positions other than '&' and '$', "
    "page-edge furniture (margins, folios), illustration extents, the image-level position of each rune.",
]


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def build():
    segs = open(KRIS, encoding="utf-8").read().split("%")
    red = json.load(open(REDF, encoding="utf-8"))
    red_pos = sorted(p for p in red["full"]["pos"] if p < N_STREAM)
    dropcaps = sorted(d["pos"] for d in red["full"]["dropcaps"] if d["pos"] < N_STREAM)
    red_set = set(red_pos)

    b = {t: set() for t in TYPES}
    pages, page_of, line_of = [], [], []
    count = 0
    for seg, s in enumerate(segs[:55]):
        start, line = count, 0
        b["PAGE"].add(count)
        b["LINE"].add(count)
        for ch in s:
            if ch in C.gp.RUNE_TO_IDX:
                page_of.append(seg)
                line_of.append(line)
                count += 1
            elif ch == "/":
                line += 1
                b["LINE"].add(count)
            elif ch == ".":
                b["SENTENCE"].add(count)
            elif ch == "&":
                b["LATTICE"].add(count)
            elif ch == "$":
                b["SECTION"].add(count)
            elif ch in "1234567":
                b["NUMERAL"].add(count)
        pages.append({"segment": seg, "book_page": seg if seg < 50 else seg + 1,
                      "start": start, "length": count - start, "lines": line})
    assert count == N_STREAM, count
    sec_cuts = sorted(b["SECTION"])
    sect_of = [bisect.bisect_right(sec_cuts, i) for i in range(N_STREAM)]
    for t in b:
        b[t] = {c % N_STREAM for c in b[t]}
    for p in red_pos:
        if p - 1 not in red_set:
            b["RED"].add(p)
        if p + 1 not in red_set:
            b["RED"].add((p + 1) % N_STREAM)
    for p in dropcaps:
        b["DROPCAP"].add(p)
    return {
        "meta": {
            "n_runes": N_STREAM,
            "coordinate": "boundary values are CUTS: cut c lies immediately before rune index c; cut 0 == cut 12956",
            "sources": {"krisyotam_runes.txt": sha(KRIS), "round44/P1-red-ink/channel.json": sha(REDF)},
            "book_page_rule": "book page = segment if segment < 50 else segment + 1 (PAGE-NUMBERING.md)",
            "annotation_gaps": ANNOTATION_GAPS,
        },
        "types": TYPES,
        "pages": pages,
        "boundaries": {t: sorted(b[t]) for t in TYPES},
        "red_runes": red_pos,
        "rune_table": {"page": page_of, "line": line_of, "section": sect_of,
                       "red": [1 if i in red_set else 0 for i in range(N_STREAM)]},
    }


def validate(m):
    red = json.load(open(REDF, encoding="utf-8"))
    errs = []
    x, page = C.unsolved_stream()
    per = np.bincount(page, minlength=55).tolist()
    mine = [p["length"] for p in m["pages"]]
    if per != mine:
        errs.append("per-page counts differ from _common.unsolved_stream")
    if mine != red["page_lens"][:55]:
        errs.append("per-page counts differ from round44 channel.json page_lens")
    starts = [p["start"] for p in m["pages"]]
    if starts != red["page_starts"][:55]:
        errs.append("page starts differ from round44 channel.json page_starts")
    if m["boundaries"]["PAGE"] != sorted(set(starts)):
        errs.append("PAGE boundaries != page starts")
    rt = m["rune_table"]
    if np.bincount(rt["page"], minlength=55).tolist() != per:
        errs.append("rune_table page counts")
    if [p["book_page"] for p in m["pages"]][49:52] != [49, 51, 52]:
        errs.append("book-page numbering around the p50 gap")
    if sum(rt["red"]) != len(m["red_runes"]):
        errs.append("red flag count")
    if not (3603 in m["red_runes"] and 12644 in m["red_runes"]):
        errs.append("red title 3603 / URPN 12644 not flagged red")
    raw = "".join(open(KRIS, encoding="utf-8").read().split("%")[:55])
    if raw.count("$") != len(m["boundaries"]["SECTION"]):
        errs.append("SECTION count %d vs %d" % (raw.count("$"), len(m["boundaries"]["SECTION"])))
    if raw.count("&") != len(m["boundaries"]["LATTICE"]):
        errs.append("LATTICE count")
    return errs


if __name__ == "__main__":
    m = build()
    errs = validate(m)
    if errs:
        print("VALIDATION FAILED:", errs)
        sys.exit(1)
    json.dump(m, open(OUT, "w", encoding="utf-8"), separators=(",", ":"))
    print("wrote", OUT, os.path.getsize(OUT), "bytes")
    print({t: len(m["boundaries"][t]) for t in TYPES})
    print("validation OK: 55 page counts match _common.unsolved_stream and round44 channel.json; "
          "red title 3603 / URPN 12644 flagged red; marker counts match the raw file")
