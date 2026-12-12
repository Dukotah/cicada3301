"""Lane 388: interrupters are a phase fault, and an F-subset search repairs it.

Master block 2 is the first 251 runes of 03.jpg and decodes to English under DIVINITY only for its first sixty-five runes
(WELCOME, PILGRIM TO THE GREAT JOURNEY TOWARD THE END O...).  Master block 3, which is the page's remaining 143 runes
plus all 121 of 04.jpg, decodes cleanly again but only at a phase four steps away.  Both facts have one explanation: an
interrupter is the plaintext F written as a bare rune that consumes no key step (K-COR-76), so in the transcription every
interrupter pushes the key one position out of step, and a decoder holding the phase fixed reads garbage from the next
interrupter onward.

If that is right, then choosing which F runes are interrupters is a search over subsets -- nine of them on a block of this
size, so 512 decodes -- and the right subset must restore the whole block to English at the phase DIVINITY actually starts
on.  This lane does that on the two solved Vigenere pages, compares the result against their documented plaintext position
by position, and reports what the recovered interrupter pattern looks like.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lp import corpus  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
F_RUNE = 0                      # ᚠ
KEYS = {"DIUINITY": "DIUINITY", "FIRFUMFERENFE": "FIRFUMFERENFE"}


def key_idx(name):
    return [int(x) for x in l384.names_to_idx(name)]


def decode_skip(ct, key, rot, sign, skip):
    """plain rune at a skipped position, key advanced only at the others"""
    k = np.array(key[rot:] + key[:rot], dtype=np.int64)
    L = len(k)
    n = len(ct)
    pos = np.arange(n)
    if skip:
        sk = np.array(sorted(skip), dtype=np.int64)
        used = pos - np.searchsorted(sk, pos, side="left")
        out = (ct - k[used % L]) % N if sign < 0 else (ct + k[used % L]) % N
        out[sk] = ct[sk]
        return out
    return (ct - k[pos % L]) % N if sign < 0 else (ct + k[pos % L]) % N


def letters(seq):
    return l384.translit(seq)


def doc_letters(label):
    p = corpus.page_by_label(label)
    return "".join(ch for ch in (p.get("plaintext") or "").upper() if ch.isalpha())


def search(ct, key, rot, sign, lex, QLOG, max_skip=15, beam=None):
    fpos = [i for i, c in enumerate(ct) if c == F_RUNE]
    if not fpos:
        return []
    n = len(fpos)
    subs = []
    if n <= max_skip and 2 ** n <= 40000:
        for m in range(2 ** n):
            subs.append(frozenset(fpos[i] for i in range(n) if (m >> i) & 1))
    else:                       # greedy beam over positions, adding the best skip one at a time
        cur = [frozenset()]
        for depth in range(max_skip):
            cand = []
            for s in cur:
                for p in fpos:
                    if p not in s:
                        cand.append(s | {p})
            cur = cand
    rows = []
    for s in subs:
        pl = decode_skip(ct, key, rot, sign, set(s))
        txt = letters(pl)
        q = QLOG[pl[:-3] * N ** 3 + pl[1:-2] * N ** 2 + pl[2:-1] * N + pl[3:]].mean()
        rows.append({"skips": sorted(s), "quad": float(q), "text": txt, "phrase": phrase_score(txt, lex)})
    rows.sort(key=lambda r: -r["quad"])
    return rows


def main():
    LOG = l384.m264.bigram_table().ravel()
    QLOG = qscreen.quad_table()
    pages = l384.m277.parse_master()
    lex = lexicon()
    out = {"blocks": {}}
    for block, label, keyname, rot, sign, docslice in ((2, "03.jpg", "DIUINITY", 0, -1, (0, 251)),
                                                       (3, "03.jpg", "DIUINITY", 4, -1, (251, 394))):
        ct = np.array([IDX[c] for c in pages[block - 1]], dtype=np.int64)
        key = key_idx(keyname)
        rows = search(ct, key, rot, sign, lex, QLOG)
        doc = doc_letters(label)
        exp = doc[docslice[0]:docslice[1]]
        rec = {"label": label, "len": int(len(ct)), "fpos": [i for i, c in enumerate(ct) if c == F_RUNE],
               "doc_len": len(exp), "top": []}
        for r in rows[:6]:
            head = r["text"][:len(exp)]
            agree = sum(1 for a, b in zip(head, exp) if a == b) / max(1, len(exp))
            rec["top"].append({"skips": r["skips"], "quad": round(r["quad"], 4),
                               "covered": round(float(r["phrase"]["covered"]), 3),
                               "agree_with_document": round(agree, 3),
                               "text": r["text"][:110]})
            print("block %d  skips %-22s quad %.4f cov %.3f agree %.3f  %s"
                  % (block, str(r["skips"]), r["quad"], r["phrase"]["covered"], agree, r["text"][:86]), flush=True)
        zero = decode_skip(ct, key, rot, sign, set())
        head = letters(zero)[:len(exp)]
        rec["no_skip"] = {"agree": round(sum(1 for a, b in zip(head, exp) if a == b) / max(1, len(exp)), 3),
                          "text": letters(zero)[:110],
                          "documented": exp[:110]}
        print("block %d  no skip: agree %.3f | %s" % (block, rec["no_skip"]["agree"], rec["no_skip"]["text"]), flush=True)
        print("block %d  documented:      %s" % (block, exp[:110]), flush=True)
        out["blocks"][str(block)] = rec
    json.dump(out, open(os.path.join(HERE, "lane_388_interrupters.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
