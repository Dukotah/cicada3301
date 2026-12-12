"""Lane 457b: more nulls for the one short page that came out ahead.

Page 65 is 66 runes long, so its quadgram z is the noisiest in the corpus, and its single null came out
half a unit worse than the page itself.  Half a unit on a 63-window score is not a finding until the
spread is known, so this runs four more shuffles of the same page - and of page 67, the next shortest -
to say what the spread actually is.

Usage: python3 analysis/lane_457b_nulls.py 65 67
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402
import lane_457_mixed_feedback as l457  # noqa: E402

PATH = os.path.join(HERE, "lane_457_mixed_feedback.json")


def main():
    pages = [int(a) for a in sys.argv[1:] if a.isdigit()] or [65, 67]
    out = json.load(open(PATH))
    out.setdefault("null", {})
    for page in pages:
        c = l451.block(page)
        for rep in range(1, 5):
            tag = "%d#%d" % (page, rep)
            if tag in out["null"]:
                continue
            rng = np.random.default_rng(4750 + 31 * page + rep)
            sh = c[rng.permutation(len(c))]
            z = l457.search(sh)[0]
            out["null"][tag] = dict(len=int(len(c)), top=z, rep=rep)
            print("null %-6s len=%3d z=%.2f" % (tag, len(c), z[0]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
        zs = [v["top"][0] for t, v in out["null"].items() if t.split("#")[0] == str(page)]
        print("page %d: corpus %.2f | nulls %s mean %.2f"
              % (page, out["blocks"][str(page)]["top"][0], [round(x, 2) for x in zs], float(np.mean(zs))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
