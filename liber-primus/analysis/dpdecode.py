"""Exact Viterbi over (position, key index) — the instrument the beam replacement needs.

Why not the repo's beam: the beam prunes paths by English quadgrams of the *intermediate*
text. With an inner cipher layer the intermediate text is not English (atbash-English,
Vigenere-English), so the beam scores the correct path as noise — measured: recovery 0.03
for shift+3 and 0.11 for Vigenere, with the head of the decode matching the truth exactly
before drifting. Folding the inner layer into a flat keystream works only for ciphers that
are position-independent (atbash, atbash+shift); additive position-dependent layers cannot
fold because the key index j = i + (skips) is not i.

So: enumerate the skip structure exactly. The ciphertext fixes the skip sites (a skip can
only occur where c[i] == c[i-1]), so a path is a subset of the 86 doublet sites, and the
key index is j = i + k where k = number of skips so far. State = (k, tail-of-3-letters);
the score is the quadgram score of the plaintext after the inner layer is inverted AT
POSITION i (so the criterion is always the final register, never the intermediate one).

Beam width M keeps the top-M states per position; with k <= ~110 and few tails, M=200 is
effectively exhaustive. Control: a planted book must be recovered for every inner layer.
"""
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("lc", os.path.join(HERE, "lane_continuous2.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
spec2 = importlib.util.spec_from_file_location("lane", os.path.join(HERE, "lane.py"))
L = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(L)

from lp import gematria as gp, score as S  # noqa: E402

N = m.N
TRANS = gp.TRANSLIT
Q = S.default()
DIV = gp.keyword_to_indices("DIVINITY")
FIR = gp.keyword_to_indices("FIRFUMFERENFE")
INNERS = ("none", "atbash", "shift+3", "atbash+3", "vig_DIVINITY", "vig_FIRFUM")
M = 200


def inv_inner(p, i, inner):
    if inner == "none":
        return p
    if inner == "atbash":
        return (N - 1 - p) % N
    if inner == "shift+3":
        return (p - 3) % N
    if inner == "atbash+3":
        return ((N - 1 - p) + 3) % N
    if inner == "vig_DIVINITY":
        return (p - DIV[i % len(DIV)]) % N
    if inner == "vig_FIRFUM":
        return (p - FIR[i % len(FIR)]) % N
    raise ValueError(inner)


def viterbi(C, K, inner="none", start=0, width=M):
    """Exact-ish (top-`width` states per position) decode of C under keystream K."""
    # state: (k, tail) -> (score, text)
    states = {(start, ""): (0.0, "", [])}
    for i, c in enumerate(C):
        nxt = {}
        # Skip sites are NOT visible in the ciphertext: the encoder skips when the
        # *rejected* candidate would have repeated the previous output, so it emits a
        # different value. The condition is still checkable arithmetically, for a
        # transition k -> k+2 at position i:
        #     (c_i - K[i+k+2] + K[i+k]) == c_{i-1}   (the candidate at i+k repeated)
        # and a double skip needs that identity at both steps.
        prev_c = C[i - 1] if i > 0 else None
        for (j0, tail), (sc, txt, idxs) in states.items():
            advs = [0]
            if prev_c is not None and i + j0 + 2 < len(K):
                if (c - K[i + j0 + 2] + K[i + j0]) % N == prev_c:
                    advs.append(2)
                    if (i + j0 + 4 < len(K)
                            and (c - K[i + j0 + 4] + K[i + j0 + 2]) % N == prev_c):
                        advs.append(4)
            for adv in advs:
                j = i + j0 + adv
                if j >= len(K):
                    continue
                p = inv_inner((c - K[j]) % N, i, inner)
                letters = TRANS[p]
                s2 = sc
                new_tail = tail + letters
                # score every newly completed 4-gram
                while len(new_tail) >= 4:
                    s2 += Q.d.get(new_tail[:4], Q.floor)
                    new_tail = new_tail[1:]
                key = (j0 + adv, new_tail)
                cand = (s2, txt + letters, idxs + [p])
                if key not in nxt or cand[0] > nxt[key][0]:
                    nxt[key] = cand
        if len(nxt) > width:
            states = dict(sorted(nxt.items(), key=lambda kv: -kv[1][0])[:width])
        else:
            states = nxt
    best = max(states.values(), key=lambda v: v[0])
    n = max(1, len(best[1]) - 3)
    return {"text": best[1], "plain_idx": best[2], "score": round(best[0] / n, 4),
            "raw": best[0]}


if __name__ == "__main__":
    pages = m.pages_unsolved()
    C_all = [x for pg in pages for x in pg]
    K = m.ladder("totient_prime")
    P = m.english_stream(len(C_all))
    print(f"target {len(C_all)} runes", flush=True)

    # control: every inner layer must be recovered
    ctrl, ok = {}, True
    for inner in INNERS:
        Pi = [(p + 3 * (0 if inner in ("none", "atbash") else 1)) for p in P]  # placeholder
        # build the inner-enciphered plaintext properly
        if inner == "none":
            Pi = list(P)
        elif inner == "atbash":
            Pi = [(N - 1 - p) % N for p in P]
        elif inner == "shift+3":
            Pi = [(p + 3) % N for p in P]
        elif inner == "atbash+3":
            Pi = [((N - 1 - p) + 3) % N for p in P]
        elif inner == "vig_DIVINITY":
            Pi = [(p + DIV[i % len(DIV)]) % N for i, p in enumerate(P)]
        else:
            Pi = [(p + FIR[i % len(FIR)]) % N for i, p in enumerate(P)]
        Cp = m.enc_book(Pi, K)
        r = viterbi(Cp, K, inner=inner)
        got = r["plain_idx"]        # rune indices, never the text (multi-letter runes)
        rec = sum(1 for a, b in zip(got, P) if a == b) / len(P)
        ctrl[inner] = {"recovery": round(rec, 4), "score": r["score"]}
        ok = ok and rec >= 0.90
        print(f"  CONTROL inner={inner:14s} recovery {rec:.4f} score {r['score']:.2f}", flush=True)
    json.dump({"all_pass": ok, "control": ctrl},
              open(os.path.join(HERE, "dp_control.json"), "w"), indent=1)
    if not ok:
        raise SystemExit("REFUSE: Viterbi does not recover a planted composition")

    # sweep
    res, t0 = {}, time.time()
    for inner in INNERS:
        r = viterbi(C_all, K, inner=inner)
        res[inner] = {"score": r["score"], "head": r["text"][:60]}
        print(f"  {inner:14s} {r['score']:7.2f}  {r['text'][:40]}", flush=True)
    json.dump(res, open(os.path.join(HERE, "dp_results.json"), "w"), indent=1)
    print(f"done in {time.time()-t0:.0f}s | English ~ -2.2/quadgram, noise < -4")
