"""Hygiene: K-OPEN-19's global search has been run, and lane 465's plant flag must not mislead.

Two small repairs, no new experiments.

K-OPEN-19 asks what search would be adequate for a repeated key hidden behind the repair, and says the
model needs a global search over the key or a crib.  Since it was written the map has run that global
search four times over - shared keys at unknown offsets (K-INST-69), aligned keys to 250 runes
(K-INST-70), aligned keys with a small offset (K-INST-72) and a pooled EM to eighty runes (K-INST-69) -
so the claim now needs to say which part of it is answered and which is not.

Lane 465's plant dict records found: False for the width-four period-five plant, because the reported
period was ten.  Ten is a multiple of five and the decode is identical, so the flag is wrong in a way
that would mislead a reader of the snapshot.  The criterion is corrected in the code to accept a
reported period that is a multiple of the true one, and the existing record is explained.
"""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"
ADD = ("  Status at map 105: the global search this claim asks for has since been run for every family in which "
       "it is possible at all - keys shared by all blocks at unknown offsets were excluded to eighty runes "
       "(K-INST-69), aligned keys to 250 (K-INST-70), aligned keys with a small per-page offset (K-INST-72), and a "
       "pooled EM with corpus-scale plants (EXP-447).  What remains open is the per-page key longer than about six "
       "runes, which no pooling can reach because the key is not shared, and the crib, of which the map has none "
       "that has ever fitted (K-EX-35, EXP-415-CRIBS).")


def main():
    recs = [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]
    for r in recs:
        if r["id"] == "K-OPEN-19" and ADD.strip() not in (r.get("detail") or ""):
            r["detail"] = (r.get("detail") or "") + ADD
            print("appended to K-OPEN-19")
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, sort_keys=True) + "\n")

    p = "analysis/lane_465_transposition_refined.py"
    src = open(p, encoding="utf-8").read()
    old = '            found = bool(ww == w and LL == L and list(pp) == list(perm))'
    new = ('            # a reported period that is a multiple of the true one is the same decode\n'
           '            found = bool(ww == w and list(pp) == list(perm) and LL % L == 0)')
    if old in src:
        open(p, "w", encoding="utf-8").write(src.replace(old, new))
        print("corrected the plant criterion in lane 465")
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
