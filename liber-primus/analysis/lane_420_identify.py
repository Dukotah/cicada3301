"""Lane 420: what the repair stage can and cannot decide about a page's interrupters.

Lane 419 showed the sweep's winner is one key step out of phase, so a repair at rotation zero returns nothing (EXP-418).
Searching rotation as well fixes the reading, but on the plant several (rotation, skip set) pairs then score within a
hundredth of each other and all of them read as the page's English.  That is not noise: an interrupter that replaces a
plaintext rune costs one letter and one key step, so skipping it or not, compensated by a rotation, produces the same
alignment everywhere else - the pair is degenerate and only the alignment is identifiable.

This lane settles that on the plant by brute force - every rotation, every one of the 512 subsets of the nine F runes - and
reports, rune for rune, which candidates are English, whether the true interrupter set is among them, and how far the
leader is from it.  The contrast that matters is with the real pages, where an interrupter *is* the plaintext F (K-COR-76):
there the right set is the only one that decodes without injecting a wrong letter, and the objective separates it.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
import lane_409_deletions as l409  # noqa: E402
import pscreen  # noqa: E402

N = 29
IDX = l384.IDX
PLANT_KEY = [3, 7, 11, 17, 23, 5]
PLANT_INTERRUPTERS = (3, 12, 26, 40)


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    src = np.array([IDX[c] for c in pages[8] if c in IDX][:240])
    ct = l409.encipher(src, PLANT_KEY, np.random.default_rng(408), repair=0.02, interrupters=PLANT_INTERRUPTERS)
    ct = np.asarray(ct, dtype=np.int64)
    fpos = [i for i, c in enumerate(ct) if c == 0]
    n = len(fpos)
    truth = frozenset(p for p in PLANT_INTERRUPTERS)
    rows = []
    for rot in range(len(PLANT_KEY)):
        k = np.array(PLANT_KEY[rot:] + PLANT_KEY[:rot])
        base = (ct - k[np.arange(len(ct)) % len(k)]) % N
        for m in range(2 ** n):
            sk = frozenset(fpos[i] for i in range(n) if (m >> i) & 1)
            pl = l388.decode_skip(ct, PLANT_KEY, rot, -1, set(sk))
            q = float(QLOG[pl[:-3] * N ** 3 + pl[1:-2] * N ** 2 + pl[2:-1] * N + pl[3:]].mean())
            rows.append({"rot": rot, "skips": sorted(sk), "quad": round(q, 4),
                         "agree_rune": round(float((pl == src).mean()), 3),
                         "text": l384.translit(pl)[:60]})
    rows.sort(key=lambda r: -r["quad"])
    lead = rows[0]
    tr = [r for r in rows if r["rot"] == 0 and frozenset(r["skips"]) == truth][0]
    near = [r for r in rows if lead["quad"] - r["quad"] <= 0.1]
    print("plant %d runes, %d F runes %s, true interrupters %s" % (len(ct), n, fpos, sorted(truth)), flush=True)
    for r in rows[:6]:
        print("  rot %d skips %-26s quad %.4f agree %.3f  %s"
              % (r["rot"], str(r["skips"]), r["quad"], r["agree_rune"], r["text"]), flush=True)
    print("truth: rot 0 skips %s quad %.4f agree %.3f" % (sorted(truth), tr["quad"], tr["agree_rune"]), flush=True)
    print("candidates within 0.1 of the leader: %d, of which rune-agreement >= 0.9: %d"
          % (len(near), sum(1 for r in near if r["agree_rune"] >= 0.9)), flush=True)
    best_agree = max(rows, key=lambda r: r["agree_rune"])
    print("best rune-agreement: rot %d skips %s agree %.3f quad %.4f"
          % (best_agree["rot"], best_agree["skips"], best_agree["agree_rune"], best_agree["quad"]), flush=True)
    out = {"len": int(len(ct)), "fpos": fpos, "interrupters": sorted(truth), "top": rows[:20],
           "truth": tr, "near_leader": len(near), "best_agree": best_agree,
           "alignments": sorted({r["rot"] for r in rows})}
    json.dump(out, open(os.path.join(HERE, "lane_420_identify.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
