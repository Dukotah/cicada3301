"""Null-choice lint: flag a dispersion or homogeneity test whose reference rate is the *unsuppressed* one.

The defect this catches is the campaign's own signature one, named at the word level in K-STAT-25 and repeated at the block
level in lane 518: when the counts being tested are already suppressed, comparing them against the unsuppressed
expectation (`pairs / 29`) measures the *deficit*, not its constancy.  The statistic then reports a huge chi-square for a
perfectly homogeneous sample.  Measured on the fifty-six unsolved blocks, the same data reads 301.1 on 55 degrees of
freedom against `pairs / 29` (5.47 per dof, p ~ 1e-33) and 61.2 on 55 against the pooled suppressed rate (1.11 per dof,
p = 0.264, Poisson dispersion 1.096) - so the difference between the two references is the difference between a phantom
signal and none (K-INST-178).

The lint is lexical and it says so: it looks, inside one file, for a chi-square (or a dispersion ratio) computed against
a `/ 29` or `/ N` expectation with no pooled or retention factor anywhere in the same file.  It cannot see a reference
rate computed in another module, and it does not claim to.  What it does is stop this exact class from being reintroduced
by the next lane that copies an old chi-square line, which is how it got reintroduced the first time.

    python3 analysis/null_choice_lint.py --self-test     # the linter against two synthetic cases
    python3 analysis/null_choice_lint.py                # scan the tree, exit 1 if anything is flagged
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PATH = os.path.join(HERE, "null_choice_lint.json")

CHI = re.compile(r"\bchi2\w*\s*=")
UNSUP = re.compile(r"(/\s*(29|N|n)\b)|(/29)")
POOLED = re.compile(r"pooled|retention|\br\s*\*\s*exp|exp_suppressed|homogeneity")


def scan_text(text):
    """Flag a file whose chi-square is taken against an unsuppressed rate with no pooled factor in sight."""
    if not CHI.search(text):
        return None
    if not UNSUP.search(text):
        return None
    if POOLED.search(text):
        return None
    line = next((i + 1 for i, l in enumerate(text.splitlines()) if CHI.search(l) and UNSUP.search(l)), None)
    if line is None:
        line = next((i + 1 for i, l in enumerate(text.splitlines()) if CHI.search(l)), None)
    return dict(line=line, reason="chi-square against an unsuppressed rate, no pooled/retention factor in the file")


SELF_CASES = [
    ("wrong", "obs = np.array(xs)\nexp = np.array(pairs) / 29\nchi2 = float(((obs - exp) ** 2 / exp).sum())\n", True),
    ("right", "obs = np.array(xs)\nexp = np.array(pairs) / 29\npooled = obs.sum() / exp.sum()\n"
              "chi2 = float(((obs - exp * pooled) ** 2 / (exp * pooled)).sum())\n", False),
    ("no chi", "exp = np.array(pairs) / 29\nprint(exp)\n", False),
]


def self_test():
    ok = True
    for name, text, should_flag in SELF_CASES:
        got = scan_text(text) is not None
        if got != should_flag:
            ok = False
            print("SELF-TEST FAIL %s: flagged=%s expected=%s" % (name, got, should_flag))
        else:
            print("self-test ok  %-8s flagged=%s" % (name, got))
    return ok


def main():
    if "--self-test" in sys.argv:
        return 0 if self_test() else 1
    files = sorted(glob.glob(os.path.join(HERE, "*.py"))) + sorted(glob.glob(os.path.join(ROOT, "src", "**", "*.py"),
                                                                             recursive=True))
    findings = {}
    for f in files:
        if os.path.basename(f) == os.path.basename(__file__):
            continue
        try:
            text = open(f, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        hit = scan_text(text)
        if hit:
            findings[os.path.relpath(f, ROOT)] = hit
    out = dict(files_scanned=len(files), flagged=len(findings), findings=findings)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    for path, hit in sorted(findings.items()):
        print("FLAG %s:%s  %s" % (path, hit["line"], hit["reason"]))
    print("scanned %d files, flagged %d" % (len(files), len(findings)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
