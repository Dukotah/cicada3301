"""Do the master transcription's page delimiters fall on the book's own page boundaries?

Lane 349/350 flagged master page 2 as the one page whose monogram is non-uniform beyond a Bonferroni bar.  While
identifying that page this lane found the more interesting fact: master page 2 is 251 runes but image 03.jpg is 394,
and master page 3 is 264 where images 03.jpg's tail plus 04.jpg's 121 give 264.  The master's % delimiter therefore
does not sit on the image boundaries - which, if it is systematic, means every page-level statistic in this map has
been measured on an arbitrary 200-260-rune block rather than on a page of the book.  That is worth establishing
exactly: concatenate both transcriptions into one string each, align them, and report for every master boundary
which image page it lands inside and how far from that page's edge.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

RUNE = set(m277.IDX)


def scream_units():
    """the image group each section covers, and its rune string, in file order"""
    from lp import corpus  # noqa: E402
    import corpus_path  # noqa: F401  (only imported for its side effect of registering lp)


def main():
    pages = m277.parse_master()
    master = "".join(pages)
    bounds = []
    acc = 0
    for n, p in enumerate(pages, start=1):
        acc += len(p)
        bounds.append((n, acc))

    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    raw = open(os.path.join(m264.LP, "data", "scream314_lp.md"), encoding="utf-8").read()
    labels = re.findall(r"^## (.+)$", raw, re.M)
    units = []
    for lab in labels:
        p = corpus.page_by_label(lab)
        if not p:
            continue
        r = "".join(c for c in p["runes"] if c in RUNE)
        if not r:
            continue
        units.append((lab, r))
    scream = "".join(r for _, r in units)
    out = {"master_runes": len(master), "scream_runes": len(scream), "units": len(units)}

    # where each scream unit starts inside the master string
    starts, pos = [], 0
    for lab, r in units:
        s = master.find(r[:60], pos)
        starts.append((lab, pos_in_master := s))
        if s >= 0:
            pos = s
    out["unit_starts"] = [[lab, s] for lab, s in starts]

    # for every master boundary, which scream unit contains it, and how far from that unit's edges
    edges = []
    for lab, r in units:
        s = master.find(r[:60])
        edges.append((lab, s, s + len(r) if s >= 0 else -1, len(r)))
    on_edge, inside, unknown = [], [], []
    for n, b in bounds:
        hit = next((e for e in edges if e[1] >= 0 and e[1] <= b <= e[2]), None)
        if hit is None:
            unknown.append([n, b])
        elif hit[1] == b or hit[2] == b:
            on_edge.append([n, b, hit[0]])
        else:
            inside.append([n, b, hit[0], b - hit[1], hit[2] - b])
    out["boundaries"] = len(bounds)
    out["on_image_edge"] = len(on_edge)
    out["inside_an_image"] = len(inside)
    out["unmatched"] = len(unknown)
    out["sample_inside"] = inside[:14]
    print(json.dumps({k: v for k, v in out.items() if k not in ("unit_starts", "sample_inside")},
                     ensure_ascii=False, indent=1), flush=True)
    print("inside samples:", json.dumps(inside[:14], ensure_ascii=False), flush=True)
    print("first unit starts:", json.dumps(starts[:8], ensure_ascii=False), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_353_page_alignment.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
