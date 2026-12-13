"""Lane 527: which pages are actually in the transcription this campaign reads, and where the code pages went.

The map lists the code pages - page 66 with its 256 two-digit codes, page 67 with 104 - as an untested modality because
rune-stream instruments cannot see numbers.  Before treating that as an open computational door, check whether those pages
are in the data at all.  This lane prints, for every page, how many runes the transcription yields and which runes they
are, plus the pages whose content is not runes.

If the code pages are absent here, then they are an image door and not a ciphertext door: no instrument in this repository
can be pointed at them without a transcription first, and any claim that they were "unattempted compute" is wrong.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402

PATH = os.path.join(HERE, "lane_527_inventory.json")
IDX = l384.IDX


def main():
    pages = l384.m277.parse_master()
    rows = {}
    for i, txt in enumerate(pages, start=1):
        txt = txt or ""
        runes = [c for c in txt if c in IDX]
        other = [c for c in txt if c not in IDX and not c.isspace()]
        rows[str(i)] = dict(len=len(txt), runes=len(runes), foreign=len(other),
                            sample_foreign="".join(other[:24]),
                            distinct=len(set(runes)))
    out = dict(pages=len(pages), rows=rows)
    empty = [int(k) for k, v in rows.items() if v["runes"] == 0]
    foreign = [int(k) for k, v in rows.items() if v["foreign"] > 0]
    out["empty_pages"] = empty
    out["pages_with_non_rune_content"] = foreign
    out["total_runes"] = sum(v["runes"] for v in rows.values())
    print("pages %d, runes %d" % (len(pages), out["total_runes"]))
    print("pages with no runes at all: %s" % empty)
    print("pages with non-rune characters: %s" % foreign)
    for k in foreign:
        print("  page %s: %d foreign chars, sample %r" % (k, rows[str(k)]["foreign"], rows[str(k)]["sample_foreign"]))
    # how a numeric page would look if one existed: any page whose tokens are mostly digits
    numeric = []
    for k, txt in enumerate(pages, start=1):
        txt = txt or ""
        digits = sum(1 for c in txt if c.isdigit())
        if txt and digits > 0.5 * max(1, len(txt.replace(" ", ""))):
            numeric.append(k)
    out["numeric_pages"] = numeric
    print("pages that are mostly digits: %s" % numeric)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
