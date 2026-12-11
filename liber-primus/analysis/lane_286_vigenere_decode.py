"""Lane 286: decrypt the book's own Vigenere page with the published key.

The corpus gives the key (13 shifts) and the convention (F is written literally and
consumes no shift), but its translation is incomplete, so the plaintext is not the
thing to test against.  Instead the page is decrypted with the published key and
read, under two models:

  naive   p_i = c_i - shift[i mod 13]           (no skip)
  skip    a DP over (key position, previous rune) in which a ciphertext F may be a
          literal F that leaves the key position where it is, exactly the branch the
          AN END page required (K-COR-38)

If the skip model returns English where the naive one does not, the convention is
confirmed on a second page and its decoder is validated for the unsolved pages.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

KEY = [k % 29 for k in (29, 19, 25, 29, 28, 10, 29, 11, 25, 11, 20, 29, 11)]
STD = m264.STD


def score(seq, LOG):
    import numpy as np
    a = np.asarray(seq, dtype=np.int32)
    return float(LOG[a[:-1], a[1:]].mean())


def decode_naive(c, key):
    return [(c[i] - key[i % len(key)]) % 29 for i in range(len(c))]


def decode_skip(c, key, LOG, beam=6):
    """DP over (keypos, prev rune); escape branch only when the ciphertext rune is F"""
    import numpy as np
    states = {(0, 0): (0.0, [])}
    for i, cv in enumerate(c):
        new = {}
        for (kp, prev), (sc, path) in states.items():
            p = (cv - key[kp % len(key)]) % 29
            ns = sc + LOG[prev, p]
            k2 = ((kp + 1) % len(key), p)
            if k2 not in new or new[k2][0] < ns:
                new[k2] = (ns, path + [p])
            if cv == 0:                       # literal F, key does not advance
                ns2 = sc + LOG[prev, 0]
                k3 = (kp, 0)
                if k3 not in new or new[k3][0] < ns2:
                    new[k3] = (ns2, path + [0])
        # prune
        by_kp = {}
        for (kp, prev), v in new.items():
            by_kp.setdefault(kp, []).append((v[0], prev, v[1]))
        states = {}
        for kp, lst in by_kp.items():
            lst.sort(key=lambda t: -t[0])
            for sc, prev, path in lst[:beam]:
                states[(kp, prev)] = (sc, path)
    best = max(states.values(), key=lambda v: v[0])
    return best[0] / (len(c) - 1), best[1]


def main():
    import numpy as np
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"key_shifts": KEY, "pages": {}}
    for label, pis in (("p14", [13]), ("p15", [14]), ("p14_15", [13, 14])):
        c = []
        for pi in pis:
            c += [IDX[ch] for ch in pages[pi - 1]]
        naive = decode_naive(c, KEY)
        s_naive = score(naive, LOG)
        s_skip, path = decode_skip(c, KEY, LOG)
        out["pages"][label] = {
            "runes": len(c),
            "naive_score": round(s_naive, 4),
            "skip_score": round(s_skip, 4),
            "naive_text": "".join(STD[x] for x in naive[:90]),
            "skip_text": "".join(STD[x] for x in path[:90]),
        }
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m277.LP, "analysis", "lane_286_vigenere_decode.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
