"""C22 checker: does T7 line up with the book's physical structure? (CHALLENGES.md, C22)

    python challenges/c22_t7_location.py --self-test
    python challenges/c22_t7_location.py --real                    # the pre-registered family, real data
    python challenges/c22_t7_location.py --register mytype.json    # pre-register a NEW boundary type
    python challenges/c22_t7_location.py --real --type mytype      # test a registered type (Holm over the whole family)

=====================================================================================================
PRE-REGISTRATION (written and committed BEFORE any real-data evaluation; R44 / Luxia #44 practice)
=====================================================================================================
Question. T7 is LP2's only reproduced anomaly: three consecutive large doublet gaps in the unsolved
12,956-rune stream (R44-W2-B3, ac1 = +0.380, p = 0.001). A rate change that is localised in the stream
suggests sessions or a stateful generator (R18-L2-A-LOCUS, R48-C5B-SESSION-DETECTOR). If a session
boundary is a physical event (a new sheet, a new page, a new section) the T7 edges should sit on the
book's physical boundaries more often than the same pattern placed anywhere else. This checker asks that
one question and nothing else. It does not say what the mechanism is.

T7 edges (exact definition). Doublet sites are the 0-based stream indices p of the first rune of each
adjacent equal pair (b3lib.sites). T7 is the run of three consecutive inter-site gaps 400 / 712 / 537
(asserted from the data at run time). Its four bounding sites are p = 2739, 3139, 3851, 4388. The EDGE
coordinate of a site is the CUT after its first rune, e = p + 1 = 2740, 3140, 3852, 4389, so that an edge
equals a boundary cut b exactly when the doublet pair straddles the physical break (distance 0). The
pattern is the offset set {0, 400, 1112, 1649} added to a base cut.

Boundary types (the family; K = 8; definitions and sources in c22/build_stream_map.py, all cuts):
  PAGE      first rune of each of the 55 unsolved pages (segments 0-54)
  LINE      first rune of each printed line (after every '/')
  SENTENCE  cut at each '.' (the black 4-dot sentence separator)
  LATTICE   cut at each '&' (13-dot lattice)
  SECTION   cut at each '$' (round44's section delimiter)
  NUMERAL   cut at each inline margin numeral (1-5, 7)
  RED       the first rune of every maximal red run and the first rune after it (R44 census)
  DROPCAP   cut before each of the 13 red drop-cap initials
Types registered later through --register join the family and raise K for every p-value (a failed
proposal still counts: the family only grows).

Statistic (one per type). S_type(base) = mean over the four edges of the circular distance, on the
12,956-cut circle, from the edge to the nearest boundary cut of that type. LOWER = more aligned.

Null. The identical four-edge pattern (internal spacings preserved) at every one of the 12,956 circular
shifts of the base. This is exact enumeration, so there is no Monte-Carlo seed and no p-hacking by seed.
p_type = #{shifts with S <= S_real} / 12,956 (the real placement is one of the shifts, so p >= 1/12,956);
tied shifts count against us. Why shifts and not the C5b session-model nulls: the question is purely
positional (where the pattern sits relative to fixed physical structure), the rate model is not part of
it, and shifting the pattern conditions on everything the rate model would have to reproduce. The caveat
(stated, not hidden): shifting ignores that doublet sites are produced by the stream's runes; a boundary
type that correlates with rune content would need the session-model null, and a new type that does so
should say so in its rationale.

Multiplicity. Holm-Bonferroni across the whole family (K types incl. every registered proposal). A type
ALIGNS with T7 iff its Holm-adjusted p < 0.01. Raw p and the Bonferroni value are reported beside it.
Directionality: one-sided (closer than chance); "farther than chance" is never a claim here.

Self-test (--self-test, synthetic only, fixed seeds): (a) a T7-pattern planted exactly on synthetic
page-break cuts is detected at Holm p < 0.01 in 100% of 50 plants; (b) with the pattern placed at random
the per-type false-alarm rate at raw p < 0.05 lies inside the 99% binomial band around 0.05 and the
family-wise rate at Holm p < 0.01 is at most 6 of 300 (expected 3 at nominal); (c) for a dense type (spacing 22
cuts, LINE-like) even a pattern snapped exactly onto boundaries never reaches raw p < 0.01, so the real run
labels every type whose best attainable p (p_min_attainable, times K) cannot reach alpha as UNDERPOWERED. A
non-alignment for such a type is not evidence of absence; the bound this checker can state is per type.
=====================================================================================================
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _common as C  # noqa: E402

MAP = os.path.join(HERE, "c22", "stream_map.json")
REGISTRY = os.path.join(HERE, "c22", "registry.json")
N = 12956
ALPHA = 0.01
T7_GAPS = (400, 712, 537)
OFFSETS = (0, 400, 1112, 1649)
BASE_TYPES = ["PAGE", "LINE", "SENTENCE", "LATTICE", "SECTION", "NUMERAL", "RED", "DROPCAP"]


def dist_table(cuts, n=N):
    """Circular distance from every cut position 0..n-1 to the nearest boundary cut."""
    b = np.unique(np.asarray(cuts, dtype=np.int64) % n)
    x = np.arange(n)
    i = np.searchsorted(b, x)
    right = b[i % len(b)]
    left = b[(i - 1) % len(b)]
    dr = (right - x) % n
    dl = (x - left) % n
    return np.minimum(dr, dl)


def shift_stats(cuts, offsets=OFFSETS, n=N):
    """S at every base 0..n-1 (mean edge distance); index = base cut of the first edge."""
    d = dist_table(cuts, n)
    base = np.arange(n)
    return np.mean([d[(base + o) % n] for o in offsets], axis=0)


def type_p(cuts, base_real, offsets=OFFSETS, n=N):
    s = shift_stats(cuts, offsets, n)
    s_real = s[base_real % n]
    p_min = float(np.sum(s <= s.min() + 1e-12)) / n   # the best p this type could ever return for this pattern
    return float(np.sum(s <= s_real + 1e-12)) / n, float(s_real), float(np.mean(s)), p_min


def holm(pvals):
    """Holm step-down adjusted p-values (dict name -> adjusted p)."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    k = len(items)
    out, run = {}, 0.0
    for r, (name, p) in enumerate(items):
        run = max(run, min(1.0, (k - r) * p))
        out[name] = run
    return out


def evaluate(types, base_real, offsets=OFFSETS, n=N):
    raw, det = {}, {}
    for name, cuts in types.items():
        p, s_real, s_mean, p_min = type_p(cuts, base_real, offsets, n)
        raw[name] = p
        det[name] = {"n_boundaries": int(len(set(int(c) % n for c in cuts))),
                     "S_real": round(s_real, 3), "S_null_mean": round(s_mean, 3), "p_raw": p,
                     "p_min_attainable": p_min}
    adj = holm(raw)
    k = len(raw)
    for name in raw:
        det[name]["p_holm"] = adj[name]
        det[name]["p_bonferroni"] = min(1.0, raw[name] * k)
        det[name]["aligned"] = bool(adj[name] < ALPHA)
        det[name]["can_reach_alpha"] = bool(min(1.0, det[name]["p_min_attainable"] * k) < ALPHA)
    return det


def load_map():
    return json.load(open(MAP, encoding="utf-8"))


def load_registry():
    if os.path.exists(REGISTRY):
        return json.load(open(REGISTRY, encoding="utf-8"))
    return []


def t7_real():
    """T7 edges, asserted from the real stream (no hard-coded positions are trusted)."""
    x, _ = C.unsolved_stream()
    sites = np.flatnonzero(x[1:] == x[:-1])
    gaps = np.diff(sites)
    idx = [k for k in range(len(gaps) - 2) if tuple(gaps[k:k + 3]) == T7_GAPS]
    assert len(idx) == 1, idx
    k = idx[0]
    p = [int(v) for v in sites[k:k + 4]]
    assert p == [2739, 3139, 3851, 4388], p
    edges = [v + 1 for v in p]
    assert tuple(e - edges[0] for e in edges) == OFFSETS
    return edges


def family(m, registry, only=None):
    types = {t: m["boundaries"][t] for t in BASE_TYPES}
    for r in registry:
        types[r["name"]] = json.load(open(os.path.join(HERE, "c22", r["file"]), encoding="utf-8"))["cuts"]
    return types


def run_real(only=None):
    m = load_map()
    reg = load_registry()
    for r in reg:  # registered files must be unchanged since registration
        h = hashlib.sha256(open(os.path.join(HERE, "c22", r["file"]), "rb").read()).hexdigest()
        if h != r["sha256"]:
            sys.exit("registered type %s was modified after registration" % r["name"])
    types = family(m, reg)
    edges = t7_real()
    det = evaluate(types, edges[0])
    out = {
        "edges_cut": edges, "pattern_offsets": list(OFFSETS), "n_shifts": N, "K": len(types),
        "alpha_holm": ALPHA, "checker_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
        "map_sha256": hashlib.sha256(open(MAP, "rb").read()).hexdigest(),
        "types": det,
        "aligned": [t for t, d in det.items() if d["aligned"]],
    }
    # descriptive context (NOT part of the registered test): where each edge falls
    rt = m["rune_table"]
    out["edge_locations"] = [
        {"edge_cut": e, "rune_after": e, "segment": rt["page"][e], "book_page": m["pages"][rt["page"][e]]["book_page"],
         "line_in_page": rt["line"][e], "section": rt["section"][e], "red": rt["red"][e],
         "dist": {t: int(dist_table(types[t])[e]) for t in types}} for e in edges]
    try:
        out["git_head"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip()
    except Exception:
        out["git_head"] = None
    return out, det


def print_real(out):
    print("T7 edge cuts:", out["edges_cut"], " K =", out["K"], " shifts =", out["n_shifts"])
    print("%-10s %6s %8s %8s %10s %10s %10s  %s" % ("type", "nB", "S_real", "S_null", "p_raw", "p_holm",
                                                      "p_min", "aligned (can reach alpha?)"))
    for t, d in out["types"].items():
        print("%-10s %6d %8.2f %8.2f %10.5f %10.5f %10.5f  %s (%s)" % (
            t, d["n_boundaries"], d["S_real"], d["S_null_mean"], d["p_raw"], d["p_holm"],
            d["p_min_attainable"], "YES" if d["aligned"] else "no",
            "yes" if d["can_reach_alpha"] else "NO - underpowered type"))
    print("aligned at Holm p <", ALPHA, ":", out["aligned"] or "none")


def register(path):
    d = json.load(open(path, encoding="utf-8"))
    name = d["name"].upper()
    assert name.isalnum() and name not in BASE_TYPES, "name must be alphanumeric and new"
    assert d.get("rationale") and len(d["rationale"]) > 80, "a written rationale is required"
    assert d.get("provenance"), "say where the positions come from (page images, two readers)"
    cuts = sorted({int(c) % N for c in d["cuts"]})
    assert len(cuts) >= 3, "need at least 3 boundary cuts"
    fn = "type_%s.json" % name.lower()
    path_out = os.path.join(HERE, "c22", fn)
    json.dump({"name": name, "rationale": d["rationale"], "provenance": d["provenance"], "cuts": cuts},
              open(path_out, "w", encoding="utf-8"), indent=1)
    reg = [r for r in load_registry() if r["name"] != name]
    reg.append({"name": name, "file": fn, "sha256": hashlib.sha256(open(path_out, "rb").read()).hexdigest()})
    json.dump(reg, open(REGISTRY, "w", encoding="utf-8"), indent=1)
    print("registered", name, "family size K is now", len(BASE_TYPES) + len(reg))


# ----------------------------------------------------------------------------- self-test
def synthetic_types(rng, k=8, n_b=54):
    return {"T%d" % i: rng.choice(N, size=n_b, replace=False) for i in range(k)}


def self_test():
    ok = True
    # (a) plant on synthetic page breaks
    rng = np.random.default_rng(22)
    det_hits = 0
    for _ in range(50):
        types = synthetic_types(rng)
        base = int(rng.integers(N))
        planted = np.concatenate([types["T0"][:50], [(base + o) % N for o in OFFSETS]])
        types["T0"] = planted
        d = evaluate(types, base)
        det_hits += d["T0"]["aligned"]
    a = det_hits == 50
    print("(a) planted exactly on page-break cuts: detected %d/50 %s" % (det_hits, "PASS" if a else "FAIL"))
    # (b) random placement: size
    rng = np.random.default_rng(23)
    raw_hits, tot, fw = 0, 0, 0
    trials = 300
    for _ in range(trials):
        types = synthetic_types(rng)
        d = evaluate(types, int(rng.integers(N)))
        raw_hits += sum(v["p_raw"] < 0.05 for v in d.values())
        tot += len(d)
        fw += any(v["aligned"] for v in d.values())
    rate = raw_hits / tot
    sd = (0.05 * 0.95 / tot) ** 0.5
    b1 = abs(rate - 0.05) < 2.58 * sd
    b2 = fw <= 6
    print("(b) random placement: per-type false alarm at raw p<0.05 = %.4f (band %.4f..%.4f) %s; "
          "family-wise at Holm p<0.01 = %d/%d (nominal <= 3) %s" % (
              rate, 0.05 - 2.58 * sd, 0.05 + 2.58 * sd, "PASS" if b1 else "FAIL", fw, trials,
              "PASS" if b2 else "FAIL"))
    # (c) honest power statement for a dense type (spacing 22): even a PERFECT plant cannot reach alpha
    rng = np.random.default_rng(24)
    line_like = np.arange(0, N, 22)
    reps, hit = 40, 0
    for _ in range(reps):
        base0 = int(rng.choice(line_like))
        snapped = [int(line_like[np.argmin(np.abs(line_like - (base0 + o)))]) for o in OFFSETS]
        d = evaluate({"DENSE": line_like}, snapped[0], offsets=tuple(v - snapped[0] for v in snapped))["DENSE"]
        hit += d["p_raw"] < 0.01
    c = hit == 0
    print("(c) dense type (spacing 22): a plant snapped exactly onto boundaries still gets raw p<0.01 in "
          "%d/%d -> dense types are UNDERPOWERED by construction and are labelled so in the output %s" % (
              hit, reps, "PASS" if c else "FAIL"))
    allok = a and b1 and b2 and c
    print("SELF-TEST", "PASS" if allok else "FAIL")
    return 0 if allok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--register", metavar="TYPE.json")
    ap.add_argument("--type", help="with --real: print only this type (family and Holm unchanged)")
    ap.add_argument("--out", help="with --real: write the result JSON here")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())
    if a.register:
        register(a.register)
    elif a.real:
        res, _ = run_real()
        if a.out:
            json.dump(res, open(a.out, "w", encoding="utf-8"), indent=1)
        print_real(res)
    else:
        ap.print_help()
