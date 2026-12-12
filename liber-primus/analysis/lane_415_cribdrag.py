"""Lane 415: derive the key from a guessed plaintext instead of searching for it.

Every attack in the map searches the key.  But if any stretch of book-style English stands anywhere in a page, the key is
determined by it: with c = p - k for a deciphering that subtracts, a crib of length L gives the key stream at those positions,
and if the crib spans two periods the period itself falls out of the stream's own repeats.  A crib drag therefore needs no key
space at all and covers *any* period up to the crib's length - including the eight and thirteen runes the two solved pages use,
which no exhaustive sweep can reach.

Interrupters have to be honoured in the derivation: an interrupter is the plaintext F written bare and consumes no key step
(K-COR-76), so at a crib position whose rune is F the ciphertext should be F and the key must not advance.

Each crib is slid along each unsolved block, the key stream derived, its period taken from the stream's own repeats, and the
following hundred and fifty runes scored with the book-register quadgram mixture.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
F = 0
SCORE_RUNES = 150
MIN_PERIOD = 2
MAX_PERIOD = 24

CRIBS = ["WELCOMEWELCOMEPILGRIMTOTHEGREAT", "ANINSTRUCTION", "AKOAN", "SOMEWISDOM",
         "THEPRIMESARESACRED", "THELOSSOFDIUINITY", "THECIRCUMFERENCE", "WEHAUEWHATWEHAUENOW",
         "MOSTTHNGSARENOTWORTHPRESERUNG", "COMMANDYOUROWNSELF", "YOUAREALAWUNTOYOURSELF",
         "EACHINTELLIGENCEISHOLY", "THATWEMAYEMERGEWIDSOM", "QUESTIANALLTHNGS", "DISCUERTRUTH",
         "INSIDEYOURSELF", "FOLLOWYOURSELF", "AWARNNGBELIEUE", "DO NOT EDIT YOURSELF"]


def crib_idxs(strings):
    out, seen = [], set()
    for s in strings:
        idx = tuple(int(x) for x in l384.names_to_idx("".join(ch for ch in s.upper() if ch.isalpha())))
        if len(idx) >= 8 and idx not in seen:
            seen.add(idx)
            out.append(idx)
    return out


def book_cribs(n_head=12):
    out = []
    for p in corpus.parse():
        txt = (p.get("plaintext") or "").upper()
        if len(txt) < 24:
            continue
        idx = tuple(int(x) for x in l384.names_to_idx("".join(ch for ch in txt if ch.isalpha())))
        if len(idx) >= 10 and idx[:n_head] not in out:
            out.append(idx[:n_head])
    return out


def derive(ct, crib, o):
    """key stream from a crib at offset o, honouring bare-F interrupters; None if the crib cannot stand there"""
    stream = []
    for i, p in enumerate(crib):
        if o + i >= len(ct):
            return None
        if p == F:
            if ct[o + i] != F:
                return None
            continue
        stream.append(int((ct[o + i] - p) % N))
    return stream


def periods(stream, lo=MIN_PERIOD, hi=MAX_PERIOD):
    """every period the derived stream is consistent with, shortest first"""
    out = []
    for d in range(lo, min(hi, len(stream)) + 1):
        if all(stream[i] == stream[i % d] for i in range(len(stream))):
            out.append(d)
    return out


def score(ct, key, o, QLOG, runes=SCORE_RUNES):
    seg = ct[o:min(len(ct), o + runes)]
    if len(seg) < 4:
        return -1e18, np.zeros(0, dtype=np.int64)
    dec = (seg - key[np.arange(len(seg)) % len(key)]) % N
    return float(QLOG[dec[:-3] * N ** 3 + dec[1:-2] * N ** 2 + dec[2:-1] * N + dec[3:]].mean()), dec


def main():
    QLOG = pscreen.mixture()
    lex = lexicon()
    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    targets = [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 60]
    cribs = crib_idxs(CRIBS) + book_cribs()
    print("%d cribs of lengths %s" % (len(cribs), sorted({len(c) for c in cribs})), flush=True)
    import lane_392_resync as m392
    # control: the same machinery on the two pages whose plaintext is known
    for blk, ctrl_crib in ((2, "WELCOMEWELCOMEPILGRIMTOTHEGREAT"), (12, "SOMEWISDOMTHEPRIMES")):
        cct = np.array([IDX[c] for c in pages[blk - 1] if c in IDX], dtype=np.int64)
        st = derive(cct, tuple(int(x) for x in l384.names_to_idx(ctrl_crib)), 0)
        per = periods(st) if st else []
        dec = (cct - np.array(st[:per[0]], dtype=np.int64)[np.arange(len(cct)) % per[0]]) % N if per else cct
        print("control block %2d: crib %-30s period %s key %s | %s"
              % (blk, ctrl_crib[:28], per[:3], l384.translit(np.array(st[:per[0]])) if per else None,
                 l384.translit(dec)[:44]), flush=True)
    hits = []
    for n in targets:
        ct = np.array([IDX[c] for c in pages[n - 1] if c in IDX], dtype=np.int64)
        cands = []
        for crib in cribs:
            L = len(crib)
            for o in range(0, max(1, len(ct) - L - 20)):
                stream = derive(ct, crib, o)
                if not stream:
                    continue
                for d in periods(stream):
                    key = np.array(stream[:d], dtype=np.int64)
                    q, dec = score(ct, key, o, QLOG)
                    cands.append((q, o, d, key, crib))
        cands.sort(key=lambda c: -c[0])
        best = (-1.0, None)
        for q, o, d, key, crib in cands[:20]:
            sc, used = m392.beam_resync(ct[o:], [int(x) for x in key], -1, QLOG, beam=6)
            full = (ct[o:] - np.array(key)[np.arange(len(ct) - o) % d]) % N
            txt = l384.translit(full)
            # score only what follows the crib: the crib itself is English by construction
            tail = l384.translit(full[len(crib):])
            cov = float(phrase_score(tail, lex)["covered"])
            if cov > best[0]:
                best = (cov, {"page": n, "quad": round(q, 3), "offset": int(o), "period": int(d),
                              "key": l384.translit(key), "crib": l384.translit(np.array(crib)),
                              "resync": round(float(sc), 3), "coverage": round(cov, 3), "text": txt[:110],
                              "tail": tail[:110]})
        hits.append(best[1])
        print("page %2d  tailcov %.3f  quad %7.3f  off %3d period %2d  key %-10s | %s"
              % (n, best[1]["coverage"], best[1]["quad"], best[1]["offset"], best[1]["period"],
                 best[1]["key"], best[1]["tail"][:44]), flush=True)
    hits.sort(key=lambda h: -h["coverage"])
    print("\nbest by coverage:")
    for h in hits[:4]:
        print("  page %2d cov %.3f quad %7.3f  key %s  crib %s" % (h["page"], h["coverage"], h["quad"], h["key"],
                                                                   h["crib"][:20]), flush=True)
    json.dump({"cribs": [l384.translit(np.array(c)) for c in cribs], "hits": hits},
              open(os.path.join(HERE, "lane_415_cribdrag.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
