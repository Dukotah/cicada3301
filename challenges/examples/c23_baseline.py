"""C23 in-house baseline: an n-gram pair beam that separates a running-key cipher c = p + k (mod 29) into its
plaintext and key streams with neither text in hand (CHALLENGES.md, C23).

    python challenges/examples/c23_baseline.py --dev-tier A --seed 1                 # decode + score a dev tier
    python challenges/examples/c23_baseline.py --cipher challenges/c23/tierA.txt -o reading.txt
    python challenges/examples/c23_baseline.py --dev-tier E --seed 1 --interrupters  # also decide which F are nulls

Model. A hypothesis carries the last n-1 symbols of the plaintext stream (29 runes + word space) and the last n-1
key symbols. Each cipher rune c extends it by p (29 ways) with k = c - p fixed, scored
log P_plain(p | ctx) + log P_key(k | ctx); the best `--beam` hypotheses survive each step (identical states
recombine, so at --n 4 a beam of 3,000 equals the exact Viterbi).
  * plaintext LM: interpolated Witten-Bell n-gram over 30 symbols. The cipher's word marks are the plaintext's
    word boundaries, so a space is emitted exactly where a mark is printed.
  * key LM: the same n-gram over 29 symbols, letters only (a running key has no boundaries).
The models are asymmetric (only the plaintext has spaces), which is how the swap ambiguity P + K = K + P is broken.

The decoder is construction-agnostic: it knows nothing about keyskip or deletions. Under keyskip the key stream it
sees is the key text with ~3 % of letters skipped; under V-DELETE both streams lose 18.7 % of their letters.
With --interrupters every printed F may also be a null (state unchanged, log 0.02), as on tier E.

LM training text (all committed in this repo; none is a dev-tier source, none is a sealed-tier source):
English = pride, moby, war (and peace), walden, dracula, grimm, candide, don quixote, sylvie and bruno;
Latin = Caesar BG I-IV (analysis/latin/latin_218.txt) + Newton's Principia (latin_28233) [+ Aeneid for sealed D];
KJV register = data/kjv.txt (sealed E) or Douay-Rheims + Tyndale (dev E, whose key is the KJV itself).
"""
import argparse
import hashlib
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import _heavy as H  # noqa: E402
import c23_running_key as C23  # noqa: E402
from lp import gematria as gp  # noqa: E402

N, SP = 29, 29
CACHE = os.path.join(os.path.expanduser("~"), ".cache", "cicada-c23")
ENGLISH = ("data/pride.txt", "data/moby.txt", "data/war.txt", "data/keys/campaign12/walden.txt",
           "data/keys/armada19/stoker_dracula.txt", "data/keys/armada19/grimm_fairy_tales.txt",
           "data/keys/armada19/voltaire_candide.txt", "data/keys/armada19/cervantes_don_quixote_ormsby.txt",
           "data/keys/armada19/carroll_sylvie_and_bruno.txt")
LATIN = ("analysis/latin/latin_218.txt", "analysis/latin/latin_28233.txt")
LATIN_SEALED = LATIN + ("data/keys/armada19/virgil_aeneid_latin.txt",)
KJV = ("data/kjv.txt",)
KJV_DEV = ("data/keys/armada19/bible_douay_rheims.txt", "data/keys/armada19/tyndale_new_testament.txt")
KEY_LMS = {"english": ENGLISH, "latin": LATIN, "latin-sealed": LATIN_SEALED, "kjv": KJV, "kjv-dev": KJV_DEV}
DENSE_MAX = 5
IRATE = 0.02


# ------------------------------------------------------------------ language models
def corpus_streams(paths):
    """(plaintext stream with spaces = 29, key stream letters only) as int64 arrays."""
    sp, ks = [], []
    for p in paths:
        for s in C23.sentences(H.read_text(p)):
            for w in s:
                r = C23.word_idx(w)
                sp.extend(r)
                sp.append(SP)
                ks.extend(r)
    return np.asarray(sp, np.int64), np.asarray(ks, np.int64)


def gram_keys(seq, V, o):
    """ctx*V + w for every o-gram of seq; ctx in base V with the most recent symbol as the lowest digit."""
    L = len(seq) - o + 1
    idx = np.zeros(L, np.int64)
    for j in range(o - 1):
        idx += seq[o - 2 - j: o - 2 - j + L] * V ** j
    return idx * V + seq[o - 1: o - 1 + L]


class NGram:
    """Interpolated Witten-Bell n-gram: dense tables up to order 5, sorted sparse counts above."""

    def __init__(self, V, n, arrays):
        self.V, self.n = V, n
        self.dense = arrays["dense"]                    # probabilities of order min(n, 5), index ctx*V + w
        self.sparse = [(arrays[f"hw{o}"], arrays[f"chw{o}"], arrays[f"h{o}"], arrays[f"ch{o}"], arrays[f"T{o}"])
                       for o in range(DENSE_MAX + 1, n + 1)]

    @staticmethod
    def build(seq, V, n):
        uni = np.bincount(seq, minlength=V).astype(np.float64) + 1.0
        P = uni / uni.sum()
        for o in range(2, min(n, DENSE_MAX) + 1):
            c = np.bincount(gram_keys(seq, V, o), minlength=V ** o).reshape(V ** (o - 1), V).astype(np.float64)
            ch = c.sum(1, keepdims=True)
            T = (c > 0).sum(1, keepdims=True).astype(np.float64)
            low = np.tile(P.reshape(-1, V) if o > 2 else P.reshape(1, V), (V, 1))   # drop the OLDEST symbol
            P = ((c + T * low) / np.maximum(ch + T, 1e-12)).reshape(-1)
            P = np.where(np.repeat(ch[:, 0], V) > 0, P, low.reshape(-1))
        out = {"dense": P.astype(np.float32)}
        for o in range(DENSE_MAX + 1, n + 1):
            hw, chw = np.unique(gram_keys(seq, V, o), return_counts=True)
            h, inv = np.unique(hw // V, return_inverse=True)
            out[f"hw{o}"], out[f"chw{o}"], out[f"h{o}"] = hw, chw.astype(np.float32), h
            out[f"ch{o}"] = np.bincount(inv, weights=chw).astype(np.float32)
            out[f"T{o}"] = np.bincount(inv).astype(np.float32)
        return out

    def prob(self, ctx, w, o=None):
        """P(w | ctx) for int64 arrays ctx (base V, n-1 digits, most recent lowest) and w."""
        o = o or self.n
        if o <= DENSE_MAX:
            return self.dense[(ctx % self.V ** (o - 1)) * self.V + w]
        hw, chw, h, ch, T = self.sparse[o - DENSE_MAX - 1]
        cx = ctx % self.V ** (o - 1)
        low = self.prob(cx, w, o - 1)
        key = cx * self.V + w
        i = np.minimum(np.searchsorted(hw, key), len(hw) - 1)
        c_hw = np.where(hw[i] == key, chw[i], 0.0)
        j = np.minimum(np.searchsorted(h, cx), len(h) - 1)
        hit = h[j] == cx
        c_h, t_h = np.where(hit, ch[j], 0.0), np.where(hit, T[j], 0.0)
        return np.where(hit, (c_hw + t_h * low) / np.maximum(c_h + t_h, 1e-9), low)

    def logp(self, ctx, w):
        return np.log(np.maximum(self.prob(ctx, w), 1e-12)).astype(np.float32)


def load_lm(paths, which, V, n):
    os.makedirs(CACHE, exist_ok=True)
    tag = hashlib.sha256(json.dumps([n, V, which, list(paths)]).encode()).hexdigest()[:12]
    f = os.path.join(CACHE, f"lm_{tag}.npz")
    if not os.path.exists(f):
        sp, ks = corpus_streams(paths)
        np.savez(f, **NGram.build(sp if which == "plain" else ks, V, n))
    z = np.load(f)
    return NGram(V, n, {k: z[k] for k in z.files})


# ------------------------------------------------------------------ cipher parsing
def parse(text):
    """Runes and, per rune, whether a word mark ('-' or '.') precedes it. '#' lines are comments."""
    C, mark, pending = [], [], True
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        for ch in line:
            if ch in gp.RUNE_TO_IDX:
                C.append(gp.RUNE_TO_IDX[ch])
                mark.append(pending)
                pending = False
            elif ch in "-.":
                pending = True
    return C, mark


# ------------------------------------------------------------------ beam
def beam(C, mark, lmp, lmk, n, width, interrupters=False):
    m = n - 1
    MP, MK = (N + 1) ** m, N ** m
    pv = np.arange(N, dtype=np.int64)
    pc = np.array([MP - 1], np.int64)                    # all spaces
    kc = np.zeros(1, np.int64)
    pend = np.zeros(1, bool)                             # a word mark waiting for the next enciphered rune
    V = np.zeros(1, np.float32)
    parents, emits = [], []
    lnull, lenc = np.log(IRATE), np.log(1 - IRATE)
    for t, c in enumerate(C):
        sp = pend | mark[t]
        pc1 = np.where(sp, (pc * (N + 1) + SP) % MP, pc)
        v1 = V + np.where(sp, lmp.logp(pc, np.full(len(pc), SP)), 0.0)
        npc = ((pc1[:, None] * (N + 1) + pv[None, :]) % MP).reshape(-1)
        k = (c - pv) % N
        nkc = ((kc[:, None] * N + k[None, :]) % MK).reshape(-1)
        L = len(pc)
        sc = (v1[:, None] + lmp.logp(np.repeat(pc1, N), np.tile(pv, L)).reshape(L, N)
              + lmk.logp(np.repeat(kc, N), np.tile(k, L)).reshape(L, N)).reshape(-1)
        par = np.repeat(np.arange(L), N)
        em = np.tile(pv, L)
        npend = np.zeros(len(sc), bool)
        if interrupters and c == 0:
            sc = np.concatenate([sc + lenc, V + lnull])
            npc = np.concatenate([npc, pc])
            nkc = np.concatenate([nkc, kc])
            par = np.concatenate([par, np.arange(L)])
            em = np.concatenate([em, np.full(L, -1)])
            npend = np.concatenate([npend, sp])
        elif interrupters:
            sc = sc + lenc
        key = (npc * MK + nkc) * 2 + npend
        order = np.lexsort((-sc, key))
        first = np.ones(len(order), bool)
        first[1:] = key[order][1:] != key[order][:-1]
        keep = order[first]
        if len(keep) > width:
            keep = keep[np.argpartition(-sc[keep], width)[:width]]
        parents.append(par[keep].astype(np.int32))
        emits.append(em[keep].astype(np.int8))
        pc, kc, pend, V = npc[keep], nkc[keep], npend[keep], sc[keep].astype(np.float32)
        V = V - V.max()
    i = int(V.argmax())
    out = []
    for t in range(len(C) - 1, -1, -1):
        e = int(emits[t][i])
        out.append(e)
        i = int(parents[t][i])
    out.reverse()
    return out                                            # -1 = judged a null interrupter


def decode(text, n=6, key_lm="english", width=3000, interrupters=False):
    C, mark = parse(text)
    lmp = load_lm(ENGLISH, "plain", N + 1, n)
    lmk = load_lm(KEY_LMS[key_lm], "key", N, n)
    out = beam(C, mark, lmp, lmk, n, width, interrupters)
    P = [p for p in out if p >= 0]
    K = [(c - p) % N for c, p in zip(C, out) if p >= 0]
    return P, K, sum(1 for p in out if p < 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dev-tier", choices=list(C23.TIERS))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--cipher", help="a tier file (sealed or dev) to decode")
    ap.add_argument("--n", type=int, default=6, help="n-gram order")
    ap.add_argument("--beam", type=int, default=3000)
    ap.add_argument("--key-lm", choices=list(KEY_LMS), default=None)
    ap.add_argument("--interrupters", action="store_true", help="every printed F may be a null (tier E)")
    ap.add_argument("-o", "--out", help="write the plaintext reading (runes) here")
    ap.add_argument("--json", help="append a result row (JSON line) here")
    a = ap.parse_args()
    t0 = time.time()
    if a.dev_tier:
        text, plain, kal, meta = C23.dev_tier(a.dev_tier, a.seed)
        klm = a.key_lm or {"D": "latin", "E": "kjv-dev"}.get(a.dev_tier, "english")
    else:
        text = open(a.cipher, encoding="utf-8").read()
        klm = a.key_lm or "english"
    P, K, nn = decode(text, a.n, klm, a.beam, a.interrupters)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(gp.indices_to_runes(P) + "\n")
    row = {"input": a.cipher or f"dev-{a.dev_tier}-seed{a.seed}", "n": a.n, "beam": a.beam, "key_lm": klm,
           "interrupters": a.interrupters, "nulls_found": nn, "runes": len(P), "secs": round(time.time() - t0, 1)}
    if a.dev_tier:
        r = C23.dev_score(P, plain, a.dev_tier)
        r_sw = sum(x == y for x, y in zip(P, kal)) / len(plain)
        row.update(construction=meta["construction"], positional=round(r["positional"], 3), lcs=round(r["lcs"], 3),
                   blocks=r["blocks"], blocks_total=r["blocks_total"], swapped_positional=round(r_sw, 3),
                   true_nulls=meta["interrupters"])
    print(json.dumps(row))
    print("reading:", C23.sk.idx_to_trans(P[:160]))
    if a.json:
        open(a.json, "a").write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
