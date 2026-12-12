"""Record lane 457's open question under a free id, and repair the reference K-INST-74 made to the wrong one.

K-OPEN-22 was already taken by the seven-versus-eight-rune question, so the page-65 question is recorded
as K-OPEN-23 and K-INST-74's detail is rewritten to point at it.  Two collisions in two sessions is
enough to stop guessing at ids: this script takes the next free number by inspection rather than by
assumption.
"""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def load():
    return [json.loads(l) for l in open(LEDGER, encoding="utf-8") if l.strip()]


def free_open(recs):
    used = {r["id"] for r in recs if r["id"].startswith("K-OPEN-")}
    n = 1
    while "K-OPEN-%02d" % n in used:
        n += 1
    return "K-OPEN-%02d" % n


def main():
    recs = load()
    by_id = {r["id"]: r for r in recs}
    target = free_open(recs)
    print("free open id:", target)

    changed = False
    for r in recs:
        if r["id"] == "K-INST-74" and "K-OPEN-22" in (r.get("detail") or ""):
            r["detail"] = r["detail"].replace("page 65 (K-OPEN-22)", "page 65 (%s)" % target)
            changed = True
    if changed:
        with open(LEDGER, "w", encoding="utf-8") as fh:
            for r in recs:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
        print("repointed K-INST-74 at", target)

    if target not in by_id:
        subprocess.run(LED + ["claim", "--id", target, "--section", "5. Open", "--lane", "457",
                              "--epistemic", "open",
                              "--text", "What makes 66 runes of page 65 stand 0.49 units above every one of its "
                                        "five shuffles under the mixed-recurrence search, when the same page's raw "
                                        "ciphertext sits exactly at its shuffle level and no filter produces a word?",
                              "--detail", "The edge is five standard deviations of the null's own spread, so it is "
                                          "not noise in the usual sense; it is also a tenth of the margin a planted "
                                          "chain gives, so it is not a decode.  Candidates: a short repeated sequence "
                                          "inside a hint page, an artefact of maximising over 48 778 filters being "
                                          "sharper on 66 runes than on 240, or the shadow of the page's own "
                                          "two-digit code structure (K-OPEN-07).  Page 67 shows a smaller version of "
                                          "the same effect on the raw scale.  A decisive test would score these "
                                          "pages with an instrument that does not maximise over filters at all.",
                              "--evidence", "analysis/lane_457_mixed_feedback.json",
                              "--experiment", "EXP-452-MIXED-FEEDBACK"], check=True)
        print("recorded", target)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
