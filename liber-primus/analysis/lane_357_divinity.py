"""Image 03.jpg is recorded as solved in this repo's own SOLVED-PAGES.json, and the map has never recorded it.

The file says image 03.jpg - "WELCOME" - decodes with a Vigenere over the runes under the key DIVINITY and seven
interrupters, and that image 14.jpg decodes under FIRFUMFERENFE.  The second is established in this map (K-COR-46),
the first is not in the ledger at all, which matters because a second solved page is a second known plaintext: it
would give the reconstruction lanes a page to calibrate on that is four times longer than 14.jpg.  Nothing in
SOLVED-PAGES.json is evidence on its own - it is a derived file - so this checks the arithmetic: the page's own runes,
the key's rune values, both signs of the additive convention, with and without the F skip rule, scored with the
English bigram table and read out as words.  A claim that survives all of that is usable; one that does not is a
corpus error to retire.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

STD = m277.STD
IDX = m277.IDX
NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
KEY = "DIVINITY"
CRIB = "WELCOME"


def key_values(word):
    L2I = {n: i for i, n in enumerate(NAMES)}
    out = []
    for ch in word:
        if ch == "K":
            ch = "C"
        if ch == "V":
            ch = "U"
        out.append(L2I[ch])
    return out


def runes_words(raw):
    got, cur = [], []
    for ch in raw:
        if ch in IDX:
            cur.append(ch)
        elif cur:
            got.append("".join(cur))
            cur = []
    if cur:
        got.append("".join(cur))
    return got


def decode(runes, kv, sign=-1, skip_f=True):
    """sign -1: p = c - k; sign +1: p = c + k.  skip_f: an F in the ciphertext consumes no key step."""
    out, j = [], 0
    for ch in runes:
        c = IDX[ch]
        if skip_f and c == 0:
            out.append(0)
            continue
        out.append((c + sign * kv[j % len(kv)]) % 29)
        j += 1
    return out


def score(seq, LOG):
    a = np.asarray(seq, dtype=np.int32)
    if len(a) < 20:
        return None
    return float(LOG[a[:-1], a[1:]].mean())


def main():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    page = corpus.page_by_label("03.jpg")
    raw = page["runes"]
    runes = [ch for ch in raw if ch in IDX]
    ws = runes_words(raw)
    LOG = m264.bigram_table().reshape(29, 29).astype(np.float64)
    kv = key_values(KEY)
    out = {"page": "03.jpg", "runes": len(runes), "key": KEY, "key_values": kv, "words": len(ws)}

    # the parable page, plaintext runes, is this map's readability reference
    pages = m277.parse_master()
    ref = score([IDX[ch] for ch in pages[72] if ch in IDX], LOG)
    out["parable_reference"] = round(ref, 3)
    print("parable reference score %.3f" % ref, flush=True)

    best = None
    for sign in (-1, 1):
        for skip_f in (True, False):
            seq = decode(runes, kv, sign, skip_f)
            s = score(seq, LOG)
            joined = "".join(NAMES[x] for x in seq)
            hit = CRIB in joined
            row = {"sign": sign, "skip_f": skip_f, "score": round(s, 3), "crib_found": hit,
                   "head": " ".join("".join(NAMES[x] for x in seq[i:i + 6]) for i in range(0, 90, 6))}
            print(json.dumps(row, ensure_ascii=False), flush=True)
            out.setdefault("readings", []).append(row)
            if best is None or s > best[0]:
                best = (s, sign, skip_f, seq)
    s, sign, skip_f, seq = best
    out["best"] = {"sign": sign, "skip_f": skip_f, "score": round(s, 3)}
    texts = []
    for w in ws:
        sub = [IDX[ch] for ch in w]
        texts.append("".join(NAMES[x] for x in decode(sub, kv, sign, skip_f)))
    out["best_reading"] = " ".join(texts)
    print("\nbest reading (%s, skip_f=%s) score %.3f:\n%s" % (sign, skip_f, s,
          out["best_reading"][:1200]), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_357_divinity.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
