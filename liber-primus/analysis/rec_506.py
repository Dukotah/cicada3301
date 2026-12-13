"""Record the null-choice correction, and the measured precision of the lint that guards it."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-535-NULLCHOICE", lane="518",
         question="Is the retention overdispersion in K-INST-142 real, or is the chi-square taken against the wrong "
                  "reference rate?",
         method="Recompute the homogeneity test from the same counts (lane_509_doublets.json, 56 blocks, 88 doublets of "
                "12985 pairs) against two references: the unsuppressed rate pairs/29, which is what lane 518 used, and "
                "the pooled suppressed rate r = 88/12985.  Add the Poisson dispersion and the count of blocks with no "
                "doublet against its expectation.",
         result="the overdispersion is the reference: 301.1 on 55 degrees of freedom against pairs/29 (5.47 per dof, "
                "p ~ 1e-33), and 61.2 on 55 against the pooled suppressed rate (1.11 per dof, p = 0.264), with Poisson "
                "dispersion 1.096 and 13 blocks carrying no doublet against 11.6 expected.  Both numbers reproduce "
                "independently from the artifact, and lane 518 now computes both.",
         verdict="negative", artifact="analysis/lane_518_retention.json"),
    dict(id="EXP-535-LINTPRECISION", lane="518",
         question="Can a lexical lint catch this class of null error, and what is its precision on this tree?",
         method="Write analysis/null_choice_lint.py: flag any file computing a chi-square against a /29 or /N expectation "
                "with no pooled or retention factor in the same file.  Self-test on three synthetic cases, then scan "
                "every .py under analysis/ and src/ and read each flag by hand.",
         result="the rule works and the detector does not: the self-test separates the wrong form from the right one, and "
                "on 898 files it flags four - lane_195 (the match is inside a docstring), lane_221 (a uniformity test on "
                "off-diagonal transitions, which excludes the diagonal by construction), lane_462 (a matched null "
                "computed by the same function on random keys) and r5_doublet_anatomy (a test that conditions on the "
                "doublet count, so the deficit is divided out).  None is an instance of the defect: precision zero.",
         verdict="negative", artifact="analysis/null_choice_lint.json"),
]

CLAIMS = [
    dict(id="K-INST-178", section="3. Instruments and their limits", lane="518", epistemic="established",
         text="There is no retention overdispersion to explain.  The 301.1 on 55 degrees of freedom that K-INST-142 read "
              "as per-block variation far beyond binomial noise is the test's reference, not the book's: the counts are "
              "suppressed, and comparing them with the unsuppressed rate pairs/29 measures the deficit instead of its "
              "constancy.  Against the pooled suppressed rate the same counts give 61.2 on 55 (1.11 per dof, p = 0.264) "
              "with Poisson dispersion 1.096 and 13 blocks carrying no doublet against 11.6 expected, so one global "
              "biased coin stands - K-STAT-23's reading - and per-block retention is not a fingerprint of the key.",
         detail="This is the campaign's own signature defect, caught at the word level in K-STAT-25 ('testing each bucket "
                "against 1/29 measures the deficit instead of its constancy') and repeated at the block level in lane 518, "
                "which is why the correction matters beyond the one claim: a per-block prior built on this number "
                "(the direction EXP-526 pointed) would have been built on nothing, and a reader who took the spread of "
                "retention from 0.0 to 0.69 as structure would have had a phantom signal to chase.  The pooled 0.1965 "
                "itself is untouched, so nothing downstream of the mechanism fork moves.  The matched-null discipline "
                "(K-INST-141) is untouched too: it rests on a selection effect, not on this dispersion.  The lint written "
                "to guard the class is a prompt rather than a detector - its precision on this tree is zero - and that is "
                "recorded in EXP-535-LINTPRECISION rather than left implied.",
         evidence=["analysis/lane_518_retention.py", "analysis/lane_518_retention.json",
                   "analysis/lane_509_doublets.json", "analysis/null_choice_lint.py"],
         exp="EXP-535-NULLCHOICE"),
]


def main():
    have = ids()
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
                     "--experiment", c["exp"], "--supersedes", "K-INST-142"]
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
