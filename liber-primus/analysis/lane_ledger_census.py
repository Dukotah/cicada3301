"""Lane 60 — C16 from the ledger's side: which negatives actually carry their three conditions?

The brief now says every negative is conditional on (K1) the key space, (K2) the transition model and
(K3) the adjudicator's register, and that a null measured under one construction says nothing about the
others.  That is a claim about the *ledger*, and the ledger is machine-readable, so it can be checked by
machine instead of by reading forty prose documents by hand.

Classification is by keyword over the fields that carry the row's own words — `hypothesis`, `coverage`,
`not_covered`, `result`, `control_detail`, `notes`, `threshold` — and the keyword lists are printed with the
result so a reader can see exactly what was counted and disagree with it.  This is a census, not a verdict:
a row that mentions "skip" may still be conditional, and a row that does not may still be fine because it
never touched a decoder.  What the census measures is how often the condition is *stated*, which is what an
auditor has to go on.

Two outputs: a summary by status, and the ids of the decode-negative rows that are silent on K2 — those are
C16's candidates, because a decode negative is exactly a row whose result came out of a construction-specific
decoder.

Usage: py -3 lane_ledger_census.py [--json out.json]
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "..", "LEDGER.json")

K1 = ("key space", "keyspace", "seed", "ladder", "generator", "prng", "dictionary", "keytext",
      "key text", "family", "families", "sweep", "block", "book", "text as key")
K2 = ("keyskip", "key skip", "skip", "v-delete", "delete", "deletion", "v-silent", "silent",
      "two-layer", "twolayer", "two layer", "transition", "filter", "drift", "pointer", "construction")
K3 = ("register", "language", "welsh", "latin", "german", "old english", "quadgram", "trigram",
      "bigram", "scorer", "monogram", "english")
# a decode negative is one whose result came out of a decoder: these words say so
DECODE = ("beam", "decode", "decoder", "dpdecode", "viterbi", "score", "scored", "recovery",
          "plaintext", "read", "reads")

TEXT_FIELDS = ("hypothesis", "coverage", "not_covered", "result", "control_detail", "notes", "threshold")


def blob(row):
    parts = []
    for f in TEXT_FIELDS:
        v = row.get(f)
        if isinstance(v, str):
            parts.append(v)
        elif isinstance(v, (dict, list)):
            parts.append(json.dumps(v, ensure_ascii=False))
    return " ".join(parts).lower()


def hits(text, words):
    return [w for w in words if w in text]


def main():
    rows = json.load(open(LEDGER, encoding="utf-8"))["entries"]
    out = []
    for r in rows:
        b = blob(r)
        k1, k2, k3 = hits(b, K1), hits(b, K2), hits(b, K3)
        dec = hits(b, DECODE)
        out.append(dict(id=r.get("id"), status=r.get("status"), lane=r.get("lane"),
                        k1=bool(k1), k2=bool(k2), k3=bool(k3), decode=bool(dec),
                        control=r.get("positive_control"), k2_hits=k2[:4], dec_hits=dec[:4]))

    print("keyword lists used (a row counts as conditional if any of these appears):")
    print("  K1 key space  :", ", ".join(K1[:10]), "...")
    print("  K2 transition :", ", ".join(K2[:10]), "...")
    print("  K3 register   :", ", ".join(K3[:9]), "...")
    neg = [o for o in out if o["status"] in ("negative", "eliminated", "partially-run")]
    print(f"\nledger: {len(out)} rows, of which {len(neg)} are negative / eliminated / partially-run\n")
    print(f"{'status':>15} {'rows':>5} {'K1':>4} {'K2':>4} {'K3':>4} {'decoder':>8} "
          f"{'no K2':>6} {'no K2 & decoder':>16}")
    for st in ("negative", "eliminated", "partially-run", "open", "measured", "audit", "never-run"):
        g = [o for o in out if o["status"] == st]
        if not g:
            continue
        print(f"{st:>15} {len(g):5d} {sum(o['k1'] for o in g):4d} {sum(o['k2'] for o in g):4d} "
              f"{sum(o['k3'] for o in g):4d} {sum(o['decode'] for o in g):8d} "
              f"{sum(not o['k2'] for o in g):6d} {sum((not o['k2']) and o['decode'] for o in g):16d}")

    silent = [o for o in neg if not o["k2"]]
    decode_silent = [o for o in silent if o["decode"]]
    print(f"\nC16 candidates — decode negatives silent on the transition model ({len(decode_silent)}):")
    for o in decode_silent:
        print(f"  {o['id']:<34} {o['status']:<14} control {str(o['control']):<8} "
              f"decoder words: {', '.join(o['dec_hits'])}")

    print(f"\nnon-decode negatives silent on K2 ({len([o for o in silent if not o['decode']])}):")
    for o in [o for o in silent if not o["decode"]]:
        print(f"  {o['id']:<34} {o['status']:<14} control {o['control']}")

    ctrl = [o for o in neg if o.get("control") != "passed"]
    print(f"\nnegative rows without a passed positive control: {len(ctrl)}")
    for o in ctrl:
        print(f"  {o['id']:<34} control {o['control']}")

    if "--json" in sys.argv:
        p = sys.argv[sys.argv.index("--json") + 1]
        json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"\nwrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
