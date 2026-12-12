"""Lane 449: the alphabet-collapse test - does any shift class carry fewer runes than a rune text can?

The map has no register-aware objective (K-OPEN-21).  Every screen in it scores how *English-like* a
decode looks, which silently assumes the plaintext is prose in runes.  But the unsolved sections read
like lists - 244 single-rune tokens, bare line ends, the 256 two-digit codes of page 66 - so a decode
whose alphabet collapses to ten or twelve runes would be scored as noise by all of them.

The test needs no key and no plaintext model, only the shape of the ciphertext.  Under an additive
keystream with period L, the runes of one residue class r are p_r + key_r, so a plaintext class that
uses ten symbols produces a ciphertext class that also uses ten, however wrong our idea of the key is.
A rune plaintext produces a class that uses nearly every rune the class has room for.  So for each
block and each L this counts the distinct runes in every class and compares the total against the
same count after shuffling the block, which is the null of a text with the same rune frequencies but
no periodicity at all.

A synthetic page with a ten-symbol plaintext and a six-rune key is carried through the same code, so
the test's power is measured rather than assumed: on it the collapse must show, or the negative on
the real corpus means nothing.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402

N = 29
IDX = l384.IDX
LMAX = 14
PERM = 60
MINCLASS = 12


def unsolved():
    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    return [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 40]


def block(page):
    pages = l384.m277.parse_master()
    return np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)


def distinct_total(ct, L):
    """Distinct runes summed over residue classes that are big enough to say anything."""
    total = 0
    used = 0
    for r in range(L):
        cl = ct[r::L]
        if len(cl) >= MINCLASS:
            total += len(np.unique(cl))
            used += 1
    return total, used


def collapse(ct, L, rng):
    obs, used = distinct_total(ct, L)
    if used == 0:
        return None
    null = []
    for _ in range(PERM):
        sh = ct.copy()
        rng.shuffle(sh)
        v, u = distinct_total(sh, L)
        if u == used:
            null.append(v)
    if len(null) < PERM // 2:
        return None
    null = np.asarray(null, dtype=float)
    powered = L > 1  # at L=1 a shuffle cannot change anything, so the null is the observation itself
    return dict(L=L, classes=used, obs=obs, null_mean=round(float(null.mean()), 2),
                null_min=int(null.min()), z=round(float((obs - null.mean()) / (null.std() + 1e-9)), 2),
                below_all=bool(powered and obs <= null.min()))


def main():
    rng = np.random.default_rng(449)

    # power check: a ten-symbol plaintext under a six-rune additive key, same length as a real block
    ten = np.arange(10)
    plain = rng.choice(ten, size=260)
    key = rng.integers(0, N, size=6)
    synth = (plain + key[np.arange(260) % 6]) % N
    control = [collapse(synth, L, rng) for L in range(1, LMAX + 1)]
    ctl = [c for c in control if c]
    ctl_best = min([c for c in ctl if c["L"] > 1], key=lambda c: c["z"])
    print("synthetic ten-symbol page: best class collapse L=%d z=%.2f below_all=%s"
          % (ctl_best["L"], ctl_best["z"], ctl_best["below_all"]))

    path = os.path.join(HERE, "lane_449_collapse.json")
    out = json.load(open(path)) if os.path.exists(path) else dict(
        minclass=MINCLASS, perm=PERM,
        control=dict(best=ctl_best, curve=[(c["L"], c["z"]) for c in ctl]),
        pages={})
    for page in unsolved():
        if str(page) in out["pages"]:
            continue
        ct = block(page)
        rows = [collapse(ct, L, rng) for L in range(1, LMAX + 1)]
        rows = [r for r in rows if r]
        best = min([r for r in rows if r["L"] > 1], key=lambda r: r["z"])
        out["pages"][str(page)] = dict(len=int(len(ct)), best=best, curve=[(r["L"], r["z"]) for r in rows],
                                       below_all=[r["L"] for r in rows if r["below_all"]])
        print("page %-3s len=%3d best L=%2d z=%+.2f below_all=%s"
              % (page, len(ct), best["L"], best["z"], out["pages"][str(page)]["below_all"]), flush=True)
        with open(path, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    zs = [p["best"]["z"] for p in out["pages"].values()]
    allowed = ctl_best["z"]
    hits = [k for k, p in out["pages"].items() if p["best"]["z"] <= allowed]
    print("\nblocks %d, best z over blocks %+.2f, median %+.2f; control threshold z<=%.2f, blocks at or "
          "below it: %s" % (len(zs), min(zs), float(np.median(zs)), allowed, hits or "none"))
    with open(path, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
