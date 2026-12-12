"""Record lanes 452b-452c: the shared-key hypothesis excluded up to eighty runes, and why that matters."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-447-SHARED-KEY-MID", lane="452",
         question="Lane 451 could not test a shared key of forty runes because its plant had 1 440 runes.  Was that "
                  "the plant's fault or the search's - and if the test can be powered, is a long shared key there?",
         method="The plant was rebuilt at the corpus's own scale: fifty-six blocks of the real lengths, plaintext "
                "from an order-2 Markov chain fitted to the twelve cleartext pages, one random key of L runes, one "
                "random offset per block.  Hard EM (M step on class histograms, E step on offsets, six starts) was "
                "run on plants at L=40, 60, 80, 100 and then on the corpus at the same lengths, each corpus figure "
                "against two or four matched shuffled replicas.  A soft, annealed version of the same EM was tried "
                "first and abandoned: on a corpus-scale L=20 plant it recovered 15 % of the key where hard EM "
                "recovered 100 %, because a nearly uniform offset posterior smears every class histogram at once.",
         result="Powered to eighty and not to a hundred.  The plant's key comes back complete at L=40, 60 and 80 "
                "(hit 1.00, and the attack's decode covers exactly what the true reading covers: 0.0802, 0.0747, "
                "0.0770) and fails at L=100 (0.17), where a 240-rune block has 2.4 runes per class and its own "
                "offset is unidentifiable.  The corpus shows nothing at any length: total likelihood -41 356.3 "
                "against nulls at -41 308.9/-41 318.1 at L=40 (z = -1.1), -41 110.3 against -41 146.5 at L=60 "
                "(z = +1.6), -41 030.8 against -41 007.8 at L=80 (z = -1.1); lexicon coverage 0.0044, 0.0022 and "
                "0.0048 against 0.077-0.085 for a recovered plant.  A real shared key would sit about 2 300 nats "
                "above these nulls, not one standard deviation.",
         verdict="negative", artifact="analysis/lane_452c_corpus.json"),
]

CLAIMS = [
    dict(id="K-INST-69", section="3. Instruments and their limits", lane="452", epistemic="established",
         text="No key of 20, 40, 60 or 80 runes is shared by all fifty-six unsolved blocks.  The test recovers a "
              "planted shared key completely at 40, 60 and 80 runes on corpus-scale plaintext, and every corpus "
              "figure sits within 1.6 standard deviations of its matched null with lexicon coverage at noise.  A "
              "hundred runes and beyond stay untested, because a 240-rune block cannot find its own offset there.",
         detail="This is the first long-key class the map has been able to put on the table at all, and it is "
                "emptied rather than left open: the earlier failure at forty was the plant's 1 440 runes (36 per "
                "class), not the search, and at corpus scale the same code returns the key exactly.  The boundary at "
                "a hundred is not the model but the phase - each block must pick one of L offsets from 240 runes, "
                "which at L=100 leaves 2.4 runes per class, and a plant there recovers 17 %.  What the exclusion "
                "does not cover: a key longer than eighty, a key that changes from page to page, and any "
                "construction that is not additive.",
         evidence=["analysis/lane_452b_plantscale.json", "analysis/lane_452c_corpus.json"],
         exp="EXP-447-SHARED-KEY-MID"),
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
    subprocess.run(LED + ["promote", "--id", "K-INST-68", "--to", "superseded",
                          "--reason", "Extended by K-INST-69: forty was never unpowered by the search, only by "
                                      "the plant's 1 440 runes.  At corpus scale the same machinery recovers a "
                                      "planted forty-, sixty- and eighty-rune shared key completely and finds "
                                      "nothing in the corpus, so those lengths are excluded rather than open."],
                   check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
