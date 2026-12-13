"""Record what the alignment actually costs, and the one place where the objective and the printed decode disagree."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-533-ALIGN-COST", lane="533",
         question="Does holding only the reachable states in the alignment dynamic program make the search cheaper, and "
                  "does running the restarts of a climb through one batched alignment preserve the answer?",
         method="Rewrite lane 503's decode_align so the state table is indexed by (base, two steps) - nine states per "
                "base instead of L squared cells - and check it against the dense table value for value and path for "
                "path on five key lengths; then time both on 250-rune ciphertexts at L = 8, 12 and 16, and batch 32 "
                "restarts through one vectorised copy of the same recursion.",
         result="exact and no faster: the sparse form returns the dense maximum to the digit on all five cases (delta "
                "0.00e+00) and re-scores its own path to that value, but it times at 0.5x the dense form at L=8, 0.8x "
                "at L=12 and 1.1x at L=16 (0.0795 against 0.0369 s, 0.0796 against 0.0610, 0.0859 against 0.0903).  The "
                "batched form is exact where it matters - 22 keys at three lengths give identical values, identical "
                "paths and a re-score equal to the maximum - so the machinery for running 32 restarts through one "
                "alignment exists, but the state count was never the cost: 144 of 4096 cells are reachable at L=16 and "
                "cutting them changes nothing, because the 750-odd numpy calls the recursion makes per decode are the "
                "expense, not the L-to-the-fourth gathers inside them.",
         verdict="negative", artifact="analysis/lane_533_sparse_align.json"),
    dict(id="EXP-533-FCONVENTION", lane="533",
         question="Does the alignment score the text its own decode prints?",
         method="Re-score the path decode_align returns under two conventions - the DP's own accounting, where only the "
                "closing rune of a window is an F rune, and the decode's, where a position whose ciphertext rune is F "
                "is the rune F in every window it appears in - and compare them on a twelve-rune repair plant with the "
                "true key and on 200 wrong keys, and on a random-key page at L=8.",
         result="it does not: at an F position the decode prints the rune F but the three windows that follow score that "
                "position as (ct - key).  On the plant, with four F positions in 233 runes, the DP's accounting reads "
                "-2689.23 and the printed text -2689.96, a 0.73-nat gap; on a random-key page at L=8 the gap reached "
                "13.9 nats of 1590.  Scoring the printed text would put the plant 413.74 nats above the best of 200 "
                "wrong keys instead of 408.43, so the direction is consistent and the size is 1.3 per cent of the "
                "margin.",
         verdict="negative", artifact="analysis/lane_533_sparse_align.json"),
]

CLAIMS = [
    dict(id="K-INST-168", section="3. Instruments and their limits", lane="533", epistemic="established",
         text="The alignment's state table is not what costs: the exact nine-states-per-base rewrite returns the dense "
              "maximum to the digit and times at 0.5x, 0.8x and 1.1x the dense form at lengths 8, 12 and 16, because "
              "only 144 of the 4096 cells are reachable at length 16 and the recursion's cost is the number of numpy "
              "calls per position, not the gathers inside them.  Running 32 restarts through one batched alignment is "
              "exact - identical values, identical paths, re-score equal to the maximum on 22 keys - so that is the "
              "road the restart ladder has to take, and the table was a dead end.",
         detail="Recorded because the reach ladder is the binding constraint on the periodic space (K-INST-161, "
                "K-INST-162): sixteen runes need 1024 restarts at 17.4 minutes a block and eighteen fail at 64, so a "
                "constant factor in the alignment is a constant factor in the longest key the corpus has been read at.  "
                "The constant factor is not there in the state count, and the measurement is the useful part: it "
                "converts 'make the decoder faster' from an intuition into a statement about which term dominates.  "
                "The batched form is left in the lane, validated and unused, because the next step it enables - 32 "
                "restarts per alignment call - is a change to climb_em rather than to the alignment.",
         evidence=["analysis/lane_533_sparse_align.py", "analysis/lane_533_sparse_align.json",
                   "analysis/lane_503_em_climb.py"],
         exp="EXP-533-ALIGN-COST"),
    dict(id="K-INST-169", section="3. Instruments and their limits", lane="533", epistemic="established",
         text="The alignment scores a different text from the one it prints.  At a position whose ciphertext rune is F "
              "the decode reports the rune F, but only the window that closes there sees F; the three windows that "
              "follow score that position as (ct - key).  The two conventions differ by 0.73 nats on a twelve-rune "
              "plant with four F positions (of 2689) and by up to 13.9 nats on a 120-rune page, and reading the printed "
              "text would widen the plant's advantage over the best of 200 wrong keys from 408.43 to 413.74 nats.",
         detail="Not a search bug and not a reopened negative: the direction is that the instrument is slightly too "
                "kind to a wrong key, the size is 1.3 per cent of the plant margin, and every corpus read in this map "
                "uses one convention throughout, so the nulls stand as measured.  What it does mean is that the "
                "translit column in the corpus logs is not the text the score describes, and that a decoder scoring the "
                "decode it prints needs the F-ness of the three previous positions in the state - 27 states per base "
                "instead of 9 - which this lane's sparse form can carry without touching the model.  Found by asking "
                "the path to re-score itself, the same question that caught the two bugs in K-INST-147.",
         evidence=["analysis/lane_533_sparse_align.py", "analysis/lane_533_sparse_align.json"],
         exp="EXP-533-FCONVENTION"),
    dict(id="K-INST-170", section="3. Instruments and their limits", lane="533", epistemic="established",
         text="Lane 503's alignment returns a path that attains the maximum it reports: an independently written DP over "
              "the same states, keeping whole paths and using no vectorisation, agrees with it to 1e-12 on eight keys "
              "at length 8, exhaustive enumeration agrees on nine small instances, and the path the search actually "
              "returns re-scores to its own value once the two conventions of K-INST-169 are not mixed.",
         detail="Recorded as a validation rather than a result, because the question is the one that has already cost "
                "this map two instruments (K-INST-147): a decoder whose reported number is not the number its own "
                "decode earns cannot be trusted as a screen.  The apparent counter-example is instructive - re-scoring "
                "the returned path under the decode's convention makes ten of sixteen paths look short of their own "
                "maximum, which is not an error in the DP but the convention gap of K-INST-169, and the naive "
                "implementation is what separates the two readings.",
         evidence=["analysis/lane_533_sparse_align.py", "analysis/lane_533_sparse_align.json"],
         exp="EXP-533-ALIGN-COST"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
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
