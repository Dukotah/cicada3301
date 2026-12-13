"""C21 ORACLE - self-test only. It is handed the keys (it reads them from c21_lp1_truth.json) and applies the published
methods. It exists to prove the checker's plumbing (shuffle, windows, sandbox, scoring) can score a perfect run; it is
rejected by the scan if submitted, on purpose: it holds key material."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import c21_blind_lp1 as K  # noqa: E402


def _find(truth, s):
    for t in truth:
        c = t["cipher"]
        for a in range(len(c) - len(s) + 1):
            if c[a:a + len(s)] == s:
                return t, a
    return None, 0


def solve(sections):
    truth = K.load_truth()
    out = []
    for s in sections:
        t, a = _find(truth, list(s))
        out.append(None if t is None else K.window_truth(t, a, a + len(s)))
    return out
