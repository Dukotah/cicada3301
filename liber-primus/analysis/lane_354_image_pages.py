"""Read the images at the book's own page boundaries: does the flagged segment belong to a readable page?

Lane 353 showed the master's % delimiters do not sit on the book's page boundaries (52 of 73 fall inside an image
page), so the monogram anomaly lane 350 found on "page 2" describes the first 251 runes of image 03.jpg, not a page.
That reframes the anomaly: an arbitrary 251-rune slice of a continuous stream should be noise, so either the slice is
not noise or the slice coincides with a text boundary.  This prints each of the first images as words under the
identity and the atbash map, which is the convention every solved early page uses, so the pages can be compared as
pages rather than as blocks.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

STD = m277.STD
IDX = m277.IDX
NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
SEPS = "•⁘⁜.,-/\n\t "


def lat(runes, atbash=False):
    out = []
    for ch in runes:
        if ch not in IDX:
            continue
        i = IDX[ch]
        if atbash:
            i = 28 - i
        out.append(NAMES[i])
    return "".join(out)


def words(raw):
    got, cur = [], []
    for ch in raw:
        if ch in IDX:
            cur.append(ch)
        elif ch in SEPS and cur:
            got.append("".join(cur))
            cur = []
    if cur:
        got.append("".join(cur))
    return got


def main():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    for lab in ("01.jpg", "03.jpg", "04.jpg", "06.jpg", "09.jpg"):
        p = corpus.page_by_label(lab)
        if not p:
            print("no label", lab)
            continue
        ws = words(p["runes"])
        print("=====", lab, "words", len(ws), "runes", sum(len(w) for w in ws), flush=True)
        print("identity:", " ".join(lat(w) for w in ws)[:700], flush=True)
        print("atbash  :", " ".join(lat(w, True) for w in ws)[:700], flush=True)
        print(flush=True)


if __name__ == "__main__":
    main()
