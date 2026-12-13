"""Record lane 501: the campaign's own pools re-read under the complete mechanism, against a selection null."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-496-POOL-RERANK", lane="501",
         question="The campaign kept four thousand keys a block, chosen by the four-window screen, and those pools have "
                  "never been read by the complete mechanism.  Does any block's pool hold a key the exact model likes far "
                  "better than its peers - a candidate the screen kept for the wrong reason?",
         method="Each block's two hundred best pool keys scored with the F-aware likelihood, against two hundred random "
                "keys; and, because a screen selection beats randomness by construction, the same comparison on shuffled "
                "blocks with the pool made the same way - twenty thousand random keys ranked by the four-window screen, the "
                "best two hundred scored with the exact model.",
         result="Nothing beyond what selection explains.  The pools beat random keys by -0.095 to +0.317 per window, and a "
                "screen selection on a shuffled block buys +0.052 to +0.277 by itself.  Against the shuffle-selected null "
                "the real pools stand +0.012 to +0.191 above it (page 38 highest at +0.190, then 48 at +0.111, 71 at "
                "+0.067, 18 at +0.043, 72 at +0.012) - the same order as every other real-versus-null difference on the "
                "map and an order of magnitude below what a planted six-rune key gives (+1.5 to +2.3).",
         verdict="negative", artifact="analysis/lane_501_pool_rerank.json"),
]

CLAIMS = [
    dict(id="K-INST-114", section="3. Instruments and their limits", lane="501", epistemic="established",
         text="The campaign's key pools hold nothing the complete mechanism prefers: re-scoring each block's two hundred "
              "best keys with the F-aware likelihood puts them -0.095 to +0.317 per window above random keys, where a "
              "screen selection on a shuffled block buys +0.052 to +0.277 by itself; against that selection null the real "
              "pools stand +0.012 to +0.191 (page 38 highest), an order of magnitude below the +1.5 to +2.3 a planted "
              "six-rune key gives.",
         detail="Written down because the pools are the campaign's leftovers and a leftover pool is exactly what a future "
                "reader would mine first.  The methodological point is the null: comparing selected keys with random keys "
                "inflates any real page, and the map has now made that mistake twice at other levels (K-INST-75's shuffle "
                "artefact, K-INST-89's z).  Here the selection null is made by construction - same screen, same page size, "
                "shuffled runes - so the comparison is honest, and it still finds nothing.",
         evidence=["analysis/lane_501_pool_rerank.json", "analysis/lane_501b_selection_null.json",
                   "analysis/lane_501_pool_rerank.py"],
         exp="EXP-496-POOL-RERANK"),
]


def main():
    have = ids()
    for e in EXPS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
