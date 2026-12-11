"""Lane 278: every disagreement between the master and the per-page transcription.

The disputed rune of K-OPEN-06 cannot be located from an undefined "gpos", so this
lane compares the two in-tree lineages directly, page by page:

  master   data/sources/rtkd_master.txt, parsed into pages by its own delimiters
  relikd   data/sources/relikd_p<a>-<b>.txt, one file per page range

For each relikd file the master pages it covers are concatenated and a longest
common subsequence diff gives the disagreeing positions, printed with the rune
before and after, so a candidate list exists that an image read can settle.
"""
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402

LP = m277.LP


def main():
    pages = m277.parse_master()
    out = {"master_pages": len(pages), "master_runes": sum(len(p) for p in pages), "files": {}}

    files = sorted(f for f in os.listdir(os.path.join(LP, "data", "sources")) if f.startswith("relikd_p"))
    for f in files:
        m = re.match(r"relikd_p(\d+)(?:-(\d+))?\.txt", f)
        if not m:
            continue
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        seq = "".join(c for c in open(os.path.join(LP, "data", "sources", f), encoding="utf-8").read()
                      if c in m277.IDX)
        mseq = "".join(pages[a:b + 1]) if b < len(pages) else ""
        rec = {"pages": [a, b], "relikd_runes": len(seq), "master_runes": len(mseq)}
        if mseq:
            sm = difflib.SequenceMatcher(None, mseq, seq, autojunk=False)
            diffs = []
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == "equal":
                    continue
                diffs.append({"master_at": i1, "master": mseq[i1:i2], "relikd_at": j1, "relikd": seq[j1:j2],
                              "master_ctx": mseq[max(0, i1 - 6):i2 + 6], "relikd_ctx": seq[max(0, j1 - 6):j2 + 6]})
            rec["identical"] = not diffs
            rec["n_diff_blocks"] = len(diffs)
            rec["diff_blocks"] = diffs[:40]
        out["files"][f] = rec

    n_same = sum(1 for r in out["files"].values() if r.get("identical"))
    out["files_identical"] = n_same
    out["files_compared"] = len(out["files"])
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(LP, "analysis", "lane_278_transcription_diff.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
