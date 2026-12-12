"""Lane 334: align the 14.jpg plaintext to its rune block with edits allowed, then watch the repeats.

Lanes 328-333 could not reproduce the page by arithmetic alone, and the shape of the failure says why: the
corpus's decoded text is a transcription of a translation - it writes LESSION for LESSON, breaks CIRCUM-
FERENCE across lines, and carries punctuation the runes do not.  One missing or extra letter shifts every
later key position, so a strict comparison collapses after a few hundred runes even when the convention is
exactly right.  What is needed is an alignment that tolerates insertions and deletions, and then the page
becomes readable as a *record* of what the encipherer did rather than a test of arithmetic.

The alignment here is plain: match the i-th plaintext rune, enciphered with the key at its own position,
against the j-th rune of the page; allow either side to skip one with no score.  After it, every position
where the natural ciphertext would have repeated the rune before it is a place where the anti-repeat rule
had to act, and the page shows what it wrote instead.  That is the mechanism - redraw, key step, replacement
rule - observed rather than assumed, which is what every decoder in this map has been assuming since K-COR-53.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_333_crib_corpus_runes import corpus_runes  # noqa: E402

N = 29
KEYLEN = len(m285.KEY)


def natural(p, phase, sign=-1):
    """the ciphertext the convention dictates, and the key index used at each plaintext position"""
    out, kpos = [], []
    s = 0
    for x in p:
        if x == 0:
            out.append(0)
            kpos.append(None)
            continue
        out.append((x + sign * m285.KEY[(s + phase) % KEYLEN]) % N)
        kpos.append(s)
        s += 1
    return out, kpos


def align(enc, c):
    """maximise matches; equal cost for skipping either side; returns matched pairs"""
    i, j = len(enc), len(c)
    INF = -10 ** 9
    dp = [[INF] * (j + 1) for _ in range(i + 1)]
    back = [[None] * (j + 1) for _ in range(i + 1)]
    dp[0][0] = 0
    for a in range(i + 1):
        for b in range(j + 1):
            v = dp[a][b]
            if v == INF:
                continue
            if a < i and b < j:
                sc = v + (1 if enc[a] == c[b] else 0)
                if sc > dp[a + 1][b + 1]:
                    dp[a + 1][b + 1] = sc
                    back[a + 1][b + 1] = (a, b, "pair")
            if a < i and v > dp[a + 1][b]:
                dp[a + 1][b] = v
                back[a + 1][b] = (a, b, "plain_gap")
            if b < j and v > dp[a][b + 1]:
                dp[a][b + 1] = v
                back[a][b + 1] = (a, b, "cipher_gap")
    a, b = i, j
    pairs = []
    while back[a][b] is not None:
        pa, pb, op = back[a][b]
        if op == "pair":
            pairs.append((pa, pb))
        a, b = pa, pb
    pairs.reverse()
    return dp[i][j], pairs


def main():
    got = corpus_runes()
    IDX = m277.IDX
    c = [IDX[ch] for ch in got["14_runes"]]
    p = m285.to_idx(got["plain_blocks"][0])
    out = {"cipher_runes": len(c), "plain_runes": len(p), "phases": {}}
    best = None
    for phase in range(KEYLEN):
        enc, _ = natural(p, phase)
        score, pairs = align(enc, c)
        frac = score / len(p)
        out["phases"][phase] = {"matches": score, "frac": round(frac, 3)}
        if best is None or score > best[0]:
            best = (score, phase, enc, pairs)
    score, phase, enc, pairs = best
    out["best"] = {"phase": phase, "matches": score, "frac": round(score / len(p), 3)}
    print("best phase", phase, "matches", score, "of", len(p), flush=True)
    print("per phase", out["phases"], flush=True)

    # after alignment: where the natural ciphertext would have repeated, what did the page write?
    rep, kept, changed = [], [], []
    for idx, (a, b) in enumerate(pairs):
        if idx == 0:
            continue
        prev_c = c[pairs[idx - 1][1]]
        if enc[a] == prev_c:
            rep.append({"plain_i": a, "cipher_j": b, "wrote": int(c[b]),
                        "natural": int(enc[a]), "prev_written": int(prev_c)})
            (kept if c[b] == enc[a] else changed).append(rep[-1])
    out["repeat_positions"] = {"opportunities": len(rep), "kept": len(kept), "changed": len(changed),
                               "detail": rep[:24]}
    print("repeat opportunities", len(rep), "kept", len(kept), "changed", len(changed), flush=True)
    for r in rep[:12]:
        print(r, flush=True)

    # replacement rule, if any: how far the written rune is from the natural one
    if changed:
        out["replacement_deltas"] = [ (r["wrote"] - r["natural"]) % N for r in changed ]
        print("deltas", out["replacement_deltas"][:24], flush=True)

    # gap structure: how many runes the page has that the plaintext does not, and where
    gaps = []
    prev_a = prev_b = -1
    for a, b in pairs:
        if a - prev_a > 1 or b - prev_b > 1:
            gaps.append({"plain_gap": a - prev_a - 1, "cipher_gap": b - prev_b - 1, "at": [a, b]})
        prev_a, prev_b = a, b
    out["gaps"] = gaps[:24]
    out["n_gaps"] = len(gaps)
    print("gaps", len(gaps), gaps[:10], flush=True)
    with open(os.path.join(m277.LP, "analysis", "lane_334_crib_alignment.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
