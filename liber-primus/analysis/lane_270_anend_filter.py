"""Lane 270: does the AN END page use a repeat-avoiding filter?

The community's "F-skip" reading of LP2 says the encipherer redraws whenever the
rune it would write repeats its neighbour, which would explain the book's low
doublet rate.  The AN END page is the only page where plaintext, ciphertext and
key stream are all known exactly (K-COR-34), so the filter can be tested directly:
a redraw would make the key stream skip a prime at that position.

The plaintext used is the page's own decode, so the test does not depend on how a
latin string is turned into runes.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_263_anend_std as m263  # noqa: E402  (standard Gematria order, KEY)


def doublets(seq):
    return [{"pos": i, "rune": m263.STD[seq[i]]} for i in range(1, len(seq)) if seq[i] == seq[i - 1]]


def main():
    bs = m263.blocks()
    KEY = m263.KEY
    PR = m263.PR
    out = {}

    c1 = bs[0]
    P1 = [(c1[i] - KEY[i]) % 29 for i in range(len(c1))]
    out["s1_len"] = len(c1)
    out["s1_plain"] = "".join(m263.STD[x] for x in P1)
    out["s1_cipher"] = "".join(m263.STD[x] for x in c1)
    out["s1_stream_ok"] = all((P1[i] + KEY[i]) % 29 == c1[i] for i in range(len(c1)))
    out["s1_plain_doublets"] = doublets(P1)
    out["s1_cipher_doublets"] = doublets(c1)
    out["s1_key_steps_at_plain_doublets"] = [
        {"pos": d["pos"], "key_prev": int(KEY[d["pos"] - 1]), "key_here": int(KEY[d["pos"]])}
        for d in out["s1_plain_doublets"]
    ]

    c2 = bs[1]
    S2 = m263.to_idx("IT IS THE DUTY OF EVERY PILGRIM TO SEEK OUT THIS PAGE")
    ks = [(c2[i] - S2[i]) % 29 for i in range(len(c2))]
    out["s2_len"] = len(c2)
    out["s2_required_keys"] = ks
    out["s2_stream_keys"] = [int(x) for x in KEY[45:45 + len(c2)]]
    out["s2_mismatches"] = [i for i in range(len(ks)) if ks[i] != KEY[45 + i]]
    out["s2_plain_doublets"] = doublets(S2)
    out["s2_cipher_doublets"] = doublets(c2)
    if out["s2_mismatches"]:
        i0 = out["s2_mismatches"][0]
        need = ks[i0]
        hits = [i for i in range(45, 400) if KEY[i] == need]
        out["mismatch_detail"] = {
            "pos": i0, "needed_key": need, "stream_key": int(KEY[45 + i0]),
            "needed_key_at_prime_indices": hits[:5],
            "needed_key_primes": [int(PR[i]) for i in hits[:5]],
            "cipher_rune": m263.STD[c2[i0]],
            "plain_rune_assumed": m263.STD[S2[i0]],
        }

    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m263.LP, "analysis/lane_270_anend_filter.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
