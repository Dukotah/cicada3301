"""Record the Beaufort corpus read, and close thirteen's row in K-INST-173 with its finished numbers."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"

SUBS = [
    ("thirteen 53 of 56 with -12.7091", "thirteen 56 blocks with -12.0231 and none at the bar"),
    ("and thirteen is the last one still running.",
     "so every interior length is now read to completion at the bar's own budget."),
]

EXPERIMENTS = [
    dict(id="EXP-534-BEAUFORT-CORPUS", lane="534",
         question="Does the Beaufort reading, which this map never ran on the corpus, hold anything at the bar?",
         method="Negate every block's ciphertext, so that p = k - c becomes the additive search p = -c - k' with "
                "k' = -k, and run the same batched climb at 512 restarts over all 56 unsolved blocks.",
         result="negative, and identical in shape to the additive read: 56 blocks, best -12.1543 on page 65, median "
                "-13.2391, nothing at the -12.0 bar.  The best values agree with the additive read's own ceiling "
                "(-12.1476) to 0.0067 nats, which is what the isomorphism predicts rather than a coincidence.",
         verdict="negative", artifact="analysis/lane_503_corpus12_beaufort.json"),
]

CLAIMS = [
    dict(id="K-INST-175", section="3. Instruments and their limits", lane="534", epistemic="established",
         text="The sign gap is closed on the corpus and could not have held the solution: read as Beaufort over all 56 "
              "blocks the best block is -12.1543 (page 65) with a median of -13.2391 and nothing at the bar, and because "
              "negating the ciphertext turns the Beaufort search into the additive search with the negated key, the two "
              "readings are the same landscape - which the ceilings show, -12.1543 against -12.1476, 0.0067 apart.",
         detail="Worth stating plainly because a coverage gap and a failed class are different things: the gap was real "
                "(every earlier read in this map computed p = c - k and nothing else, K-INST-167), and closing it was "
                "right, but an isomorphism cannot add statistical power, so the agreement of the two ceilings is an "
                "implementation check on the negation rather than a second, independent negative.  The distinction "
                "matters for how the corpus of negatives is counted: this one is coverage, not evidence.",
         evidence=["analysis/lane_503_corpus12_beaufort.json", "analysis/lane_532_beaufort.py"],
         exp="EXP-534-BEAUFORT-CORPUS"),
]


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                              "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                              "--lane", str(e["lane"])], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    lines = open(LEDGER, encoding="utf-8").read().splitlines()
    out, hits = [], 0
    for line in lines:
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("id") == "K-INST-173":
            for old, new in SUBS:
                if old in (rec.get("text") or ""):
                    rec["text"] = rec["text"].replace(old, new)
                    hits += 1
                if old in (rec.get("detail") or ""):
                    rec["detail"] = rec["detail"].replace(old, new)
                    hits += 1
            line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
        out.append(line)
    if hits != len(SUBS):
        raise SystemExit("expected %d K-INST-173 substitutions, made %d" % (len(SUBS), hits))
    with open(LEDGER, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print("amended K-INST-173 with thirteen's finished row")
    subprocess.run(["python3", "analysis/repin.py", "K-INST-173", "analysis/lane_503_corpus.json"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
