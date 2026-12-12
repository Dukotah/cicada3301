"""What does a suppressed adjacent repeat become? The first-difference histogram answers it.

K-COR-20 established that the 5.2-fold deficit of adjacent equal runes is not produced by inserting a rune, by a fixed
increment, or by a word-level rule, and K-STR-09 fixed the shape as one biased coin with retention 0.193.  What has not
been said is what the rune becomes instead, and the ciphertext's first differences carry exactly that: under a
re-draw from a uniform keystream the difference distribution stays flat except at zero, where the deficit sits, while
any deterministic repair - an increment, a fixed substitution, a swap - puts an excess on one specific difference.  So
measure the histogram of (c_i - c_{i-1}) mod 29 within blocks, and compare it against the same statistic generated under
the map's own repair model from known English and a random keystream, which is the shape the deficit alone predicts.
Two deterministic alternatives are simulated for contrast, so that an excess of any size is recognisable.
"""
import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

N = 29
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
Q = 0.807          # the filter that reproduces the observed deficit (retention 0.193)


def diffs(seq):
    a = np.asarray(seq, dtype=np.int64)
    return (a[1:] - a[:-1]) % N


def hist(seqs):
    h = np.zeros(N)
    for s in seqs:
        d = diffs(s)
        np.add.at(h, d, 1.0)
    return h


def chi_uniform(h, skip_zero=False):
    tot = h.sum()
    keep = np.ones(N, dtype=bool)
    if skip_zero:
        keep[0] = False
    obs = h[keep]
    exp = obs.sum() / obs.size
    return float(((obs - exp) ** 2 / exp).sum()), int(obs.size - 1), int(obs.sum())


def English():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus
    text = []
    for label in ("05.jpg", "06.jpg"):
        page = corpus.page_by_label(label)
        text += [m277.IDX[ch] for ch in page["runes"] if ch in m277.IDX]
    return text


def simulate(plain_cycle, lengths, rng, mode):
    """mode 'redraw' skips a keystream symbol on collision; 'increment' adds one to the output instead"""
    seqs, pos = [], 0
    for n in lengths:
        out = []
        while len(out) < n:
            p = plain_cycle[pos % len(plain_cycle)]
            k = int(rng.integers(0, N))
            c = (p + k) % N
            pos += 1
            if out and c == out[-1]:
                if rng.random() < Q:
                    if mode == "redraw":
                        k = int(rng.integers(0, N))
                        c = (p + k) % N
                        pos += 1
                    else:
                        c = (c + 1) % N
            out.append(c)
        seqs.append(out)
    return seqs


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    targets = [n for n in range(1, len(pages) + 1) if n not in CLEARTEXT and len(pages[n - 1]) >= 40]
    real = [[IDX[ch] for ch in pages[n - 1]] for n in targets]
    h = hist(real)
    out = {"blocks": len(real), "pairs": int(h.sum()), "hist": [int(v) for v in h],
           "rate_zero": round(float(h[0] / h.sum()), 4), "flat_rate": round(1 / N, 4)}
    c_all, df_all, n_all = chi_uniform(h)
    c_nz, df_nz, n_nz = chi_uniform(h, skip_zero=True)
    out["chi_all"] = round(c_all, 2)
    out["chi_nonzero"] = round(c_nz, 2)
    out["df_nonzero"] = df_nz
    # per-value deviation with a multiplicity bar over the 28 non-zero cells
    exp_nz = n_nz / df_nz
    z = (h[1:] - exp_nz) / np.sqrt(exp_nz)
    out["max_abs_z_nonzero"] = round(float(np.max(np.abs(z))), 2)
    out["at_difference"] = int(np.argmax(np.abs(z)) + 1)
    out["bar_28_cells_two_sided"] = 2.9
    print("real: pairs %d, zero rate %.4f, chi_all %.1f, chi_nonzero %.1f/%d df, max|z| %.2f at d=%d"
          % (out["pairs"], out["rate_zero"], c_all, c_nz, df_nz, out["max_abs_z_nonzero"], out["at_difference"]),
          flush=True)

    plain = English()
    lengths = [len(s) for s in real]
    rng = np.random.default_rng(3301)
    sims = {}
    for mode in ("redraw", "increment"):
        hs = []
        for _ in range(6):
            seqs = simulate(plain, lengths, rng, mode)
            hs.append(hist(seqs))
        hh = np.mean(hs, axis=0)
        cz, dfz, nz = chi_uniform(hh, skip_zero=True)
        sims[mode] = {"rate_zero": round(float(hh[0] / hh.sum()), 4), "chi_nonzero": round(cz, 2),
                      "max_abs_z_nonzero": round(float(np.max(np.abs((hh[1:] - nz / dfz) / np.sqrt(nz / dfz)))), 2),
                      "hist": [round(float(v), 1) for v in hh]}
        print(mode, {k: sims[mode][k] for k in ("rate_zero", "chi_nonzero", "max_abs_z_nonzero")}, flush=True)
    out["simulations"] = sims
    # how far the real histogram is from the redraw one, per cell, in units of the real count's sd
    hr = np.array(sims["redraw"]["hist"])
    dev = (h - hr * (h.sum() / hr.sum())) / np.sqrt(np.maximum(h, 1))
    out["real_vs_redraw"] = {"max_abs_dev": round(float(np.max(np.abs(dev))), 2),
                            "at_difference": int(np.argmax(np.abs(dev))),
                            "mean_abs_dev": round(float(np.mean(np.abs(dev))), 2)}
    print("real vs redraw model:", out["real_vs_redraw"], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_379_diff_histogram.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
