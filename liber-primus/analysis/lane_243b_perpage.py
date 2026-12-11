"""Lane 243b - per-page doublet rates: is the deficit content-specific?

A transcriber who merged doubled glyphs would do so content-blind, so a
mechanical merge would pull *every* page of the book down to the same rate,
including the pages whose plaintext is known.  This prints the per-page rate
for the canon transcription so the split between solved and unsolved pages can
be read off directly instead of quoted from a document.
"""
import os

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(LP, "data", "krisyotam_runes.txt")
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
RSET = set(RUNES)


def runes_only(t):
    return "".join(c for c in t if c in RSET)


def dbl(s):
    return sum(1 for i in range(len(s) - 1) if s[i] == s[i + 1])


def main():
    raw = open(SRC, encoding="utf-8").read()
    pages = [runes_only(p) for p in raw.split("%")]
    rows = []
    for i, p in enumerate(pages):
        n = len(p) - 1
        if n < 30:
            continue
        rows.append((dbl(p) / n, dbl(p), n, i, p))
    rows.sort()
    print("== per-page doublet rate, canon transcription (>=30 pairs) ==")
    print(f"{'seg':>4} {'pairs':>6} {'dbl':>4} {'rate%':>6}  first runes")
    for r, d, n, i, p in rows:
        print(f"{i:4d} {n:6d} {d:4d} {100*r:6.2f}  {p[:14]}")

    big = [x for x in rows if x[0] > 0.015]
    print(f"\npages with rate > 1.5 %: {len(big)} of {len(rows)}")
    tb = sum(x[1] for x in big)
    nb = sum(x[2] for x in big)
    ts = sum(x[1] for x in rows) - tb
    ns = sum(x[2] for x in rows) - nb
    print(f"  high-rate pages: {tb} doublets in {nb} pairs = {100*tb/nb:.2f} %")
    print(f"  remaining pages: {ts} doublets in {ns} pairs = {100*ts/ns:.2f} %")


if __name__ == "__main__":
    main()
