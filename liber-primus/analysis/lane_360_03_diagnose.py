"""Diagnose the break: what the key predicts at each position of 03.jpg against the corpus plaintext.

The head of 03.jpg is exact English for 48 runes and then the key stops predicting, and a full dynamic program finds
no alignment better than 165 of 383 runes - so either the interrupters are not single-rune skips or the plaintext this
repo records for the page is only right at the head.  Those two are separable by printing, position by position, the
ciphertext rune, the corpus's plaintext rune, and what each key offset predicts, across the first break and one later
one.  A region where no offset predicts the recorded plaintext says the record is wrong there; a region where one
offset predicts it but the offset is wrong says the alignment lost a step.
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
    out = {"plaintext_head": "".join(NAMES[x] for x in pt[:80])}
    print("plaintext head:", out["plaintext_head"], flush=True)
    print("ciphertext  head:", "".join(NAMES[x] for x in ct[:80]), flush=True)
    for lo, hi in ((40, 80), (140, 180)):
        print("\npos | ci | pt | predictions by key offset (0-7) under p = c - k", flush=True)
        for i in range(lo, min(hi, len(ct))):
            preds = "".join(" %s" % NAMES[(ct[i] - kv[j]) % 29] for j in range(8))
            want = NAMES[pt[i]] if i < len(pt) else "-"
            flag = "  <== match 0" if preds.split()[0] == want else ""
            print("%3d | %2s | %2s |%s%s" % (i, NAMES[ct[i]], want, preds, flag), flush=True)

    # also: is the plaintext this repo records even consistent with the reading lane 357 produced?
    plain_ct = "".join(NAMES[(ct[i] - kv[i % 8]) % 29] for i in range(len(ct)))
    out["plain_convention_reading"] = plain_ct
    print("\nplain-convention reading (first 200):", plain_ct[:200], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_360_03_diagnose.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
