"""Read the key's own signature off 03.jpg: the shift sequence that maps each ciphertext rune to the recorded text.

The page's head is exact for 48 runes and then the key stops predicting, and the recorded plaintext contains no F at
all - "THEENDOALLTHNGS", "BUTORTHOSEWHOINDTHEIRWAY" - so the record drops every F of the English.  That means the
shift implied by (ciphertext, plaintext) pairs is only defined where the plaintext is present, and a run of F-shifts
marks each dropped position.  Printing the implied shift against a chosen alignment shows whether the sequence stays
the eight-value DIVINITY cycle, where it breaks, and what the break is made of - which is the whole rule in one view.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

IDX = m277.IDX
NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
L2I = {n: i for i, n in enumerate(NAMES)}


def to_idx(text):
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(L2I, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(L2I[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def main():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    ct = [IDX[ch] for ch in corpus.page_by_label("03.jpg")["runes"] if ch in IDX]
    solved = json.load(open(os.path.join(m264.LP, "SOLVED-PAGES.json"), encoding="utf-8"))
    rec = next(p for p in solved["pages"] if p["page_label"] == "03.jpg")
    pt = to_idx(rec["plaintext_transliteration"])
    kv = [L2I[ch] for ch in "DIUINITY"]
    out = {"key": kv}

    # walk: pair a ciphertext rune with the next recorded plaintext rune, except where the pairing would break the
    # cycle and the ciphertext rune is an F - that F is an interrupter and consumes no plaintext rune.
    pairs, i, j, skips = [], 0, 0, []
    while i < len(ct) and j < len(pt):
        s = (ct[i] - pt[j]) % 29
        if s == kv[j % 8]:
            pairs.append((i, j, s))
            i += 1
            j += 1
        elif ct[i] == 0:
            skips.append(i)
            pairs.append((i, None, None))
            i += 1
        else:
            pairs.append((i, j, s))
            i += 1
            j += 1
    out["skips"] = len(skips)
    print("skipped ciphertext runes: %d (all F: %s) at %s" % (len(skips), all(ct[s] == 0 for s in skips),
                                                             skips[:15]), flush=True)
    print("walked ciphertext %d of %d, plaintext %d of %d" % (i, len(ct), j, len(pt)), flush=True)
    bad = [(ci, pj, s) for ci, pj, s in pairs if s is not None and s != kv[pj % 8]]
    out["mismatch_count"] = len(bad)
    out["first_mismatches"] = [{"ct": ci, "pt": pj, "shift": s, "expected": kv[pj % 8]} for ci, pj, s in bad[:15]]
    print("mismatches against the DIVINITY cycle: %d" % len(bad), flush=True)
    for row in out["first_mismatches"]:
        print("   ct %3d pt %3d shift %2s expected %2s" % (row["ct"], row["pt"], row["shift"], row["expected"]),
              flush=True)

    # how often does the cycle hold in each stretch of 40 ciphertext runes?
    stretch = {}
    for ci, pj, s in pairs:
        if s is None:
            continue
        k = "ct %d-%d" % (ci // 40 * 40, ci // 40 * 40 + 39)
        stretch.setdefault(k, [0, 0])
        stretch[k][1] += 1
        if s == kv[pj % 8]:
            stretch[k][0] += 1
    out["cycle_hold_by_stretch"] = {k: "%d/%d" % (v[0], v[1]) for k, v in sorted(stretch.items())}
    print(json.dumps(out["cycle_hold_by_stretch"], ensure_ascii=False, indent=1), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_361_03_shifts.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
