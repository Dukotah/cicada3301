"""Lane 277: the master's own numbering, and the disputed rune at gpos 9877.

data/sources/rtkd_master.txt is the only in-tree transcription that carries the
book's structure as delimiters (word -, clause ., paragraph &, segment $,
chapter §, line /, page %).  That makes it the place to define a global rune
position instead of inheriting an undefined one: parse it into pages, lines and
words, number every rune, and then report what actually sits at gpos 9877 and on
which page, next to the same page as the per-page relikd transcription reads it.

K-OPEN-06 records a D-vs-M disagreement at that position with a 5.3:1 prior for D
and asks for the master image to be re-read; this lane finds the position first.
"""
import json
import os
import sys

STD = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
IDX = {r: i for i, r in enumerate(STD)}
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_master():
    raw = open(os.path.join(LP, "data", "sources", "rtkd_master.txt"), encoding="utf-8").read()
    body = raw.split("Page     : %", 1)[1] if "Page     : %" in raw else raw
    pages, page, line, word = [], [], [], []
    for ch in body:
        if ch in IDX:
            page.append(ch)
            word.append(ch)
        elif ch == "-":
            pass
        elif ch == ".":
            pass
        elif ch == "/":
            line.append("".join(word))
            word = []
        elif ch in "&$§":
            pass
        elif ch == "%":
            pages.append("".join(page))
            page, line, word = [], [], []
    if page:
        pages.append("".join(page))
    return pages


def main():
    pages = parse_master()
    total = sum(len(p) for p in pages)
    gpos = []
    for pi, p in enumerate(pages, 1):
        for i, ch in enumerate(p):
            gpos.append((len(gpos) + 1, pi, i + 1, ch))
    out = {"pages": len(pages), "runes": total,
           "per_page": [len(p) for p in pages],
           "nonempty_pages": sum(1 for p in pages if p)}

    for target in (9877, 9876, 9878):
        row = next((r for r in gpos if r[0] == target), None)
        if row:
            n, pi, idx, ch = row
            ctx = pages[pi - 1][max(0, idx - 8):idx + 7]
            out[f"gpos_{target}"] = {"page": pi, "index_in_page": idx, "rune": ch,
                                     "rune_index": IDX.get(ch), "context": ctx}

    # compare with the relikd transcription of the same page
    relikd = {}
    for f in os.listdir(os.path.join(LP, "data", "sources")):
        if not f.startswith("relikd_p"):
            continue
        seq = "".join(c for c in open(os.path.join(LP, "data", "sources", f), encoding="utf-8").read() if c in IDX)
        relikd[f] = seq
    out["relikd_files"] = {k: len(v) for k, v in sorted(relikd.items())}
    print(json.dumps({k: v for k, v in out.items() if k != "per_page"}, ensure_ascii=False, indent=1))
    print("per_page:", out["per_page"])
    with open(os.path.join(LP, "analysis", "lane_277_master_gpos.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
