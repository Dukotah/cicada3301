"""C26 checker: find the pad in depth (CHALLENGES.md, C26).

    python challenges/c26_depth.py --self-test                               # reduced calibration + gate checks
    python challenges/c26_depth.py my_depth.py --books 20 --seed 3           # dev seed: books + answers local
    python challenges/c26_depth.py my_depth.py --books 40 --seed <sealed>    # grading run (maintainers; held-out --text)
    python challenges/c26_depth.py my_depth.py --lp2                         # the real 12,956-rune stream
    add --construction delete for V-DELETE books, --json for machine-readable output, --budget S per book.

Your file defines   find_depth(C) -> [{"i": int, "j": int, "len": int, "score": float[, "len_j": int]}, ...]
claiming that the cipher runes starting at i and at j were enciphered with the same keystream, for `len` runes
on the i side (and `len_j` runes on the j side; default len_j = len). It runs in an isolated `python -I` child
process (challenges/_sandbox.py machinery) and is handed only the 12,956 printed runes C, once per book, in a
random order, with a wall-clock budget per book (default 4 h). Every claim you return COUNTS: apply your own frozen
threshold inside your file. At most MAX_CLAIMS (10) claims per book are read, highest score first.

BOOKS (per seed; book k is deterministic in (seed, construction, k, text)):
  * plaintext: 12,956 runes (keyskip) of English from a random offset in the text stream (dev: _heavy.DEV_ENGLISH;
    grading: a held-out text, --text), read cyclically;
  * key: a fresh SHA-256-counter key mod 29 (_heavy.rand_key);
  * exactly half the books (a seeded shuffle) carry REUSE: 1-3 plants; each plant picks a length band uniformly
    from BANDS, a length L uniformly in it, and a source range [a, a+L) and a destination [b, b+L) of KEY
    POSITIONS (all plant ranges pairwise disjoint, >= 50 apart, inside the first 93 % of key positions); then
    K[b:b+L] = K[a:a+L]. The other half carry the same geometry as DECOYS, with no copy (used only by the oracle);
  * encipherment (decode p = c - k, i.e. c = p + k mod 29):
      keyskip (default): skipdecode.encipher_keyskip at _heavy.EXACT_SUPP (a would-be doublet skips the key
        symbol with probability 0.807 and retries), so LP2's doublet rate;
      delete (--construction delete, C11's V-DELETE): strict filter (a would-be doublet always skips the key
        symbol), then each cipher rune is deleted with probability 0.187 (it takes its plaintext rune and its key
        symbol with it); the first 12,956 printed runes are kept.
  * used[t] = the key position that enciphered printed rune t (strictly increasing).

GROUND TRUTH (cipher coordinates). Key range [a, a+L) maps to the printed range [i0, i1) with
i0 = #{t : used[t] < a}, i1 = #{t : used[t] < a+L} (the printed runes enciphered by those key positions; skipped
and deleted key positions print nothing, so i1 - i0 <= L). Likewise [b, b+L) -> [j0, j1). The pair is ordered so
that i0 < j0. The two sides generally differ in length (each side skips on its own plaintext), which is why a
claim may carry len_j. The aligned pairs of the plant are {(t, s) : used[t] = k, used[s] = k + (b - a)}: the true
alignment walk, which slides by one every time either side skips (about every 18 runes under keyskip).

MATCHING. A claim is normalised so i < j (if i > j, (i, len) and (j, len_j) are swapped). It FINDS a plant iff
    |i - i0| <= 10, |j - j0| <= 10, |(i + len) - i1| <= 10, |(j + len_j) - j1| <= 10
(both ends of both sides within TOL = 10 runes). One claim can find at most one plant and a plant counts once.
  Recall (per band, by the plant's L in key positions) = plants found / plants planted, Wilson 95 % CI.
  False-win = fraction of reuse-free books with ANY claim, Wilson 95 % CI.
  Diagnostic only (not scored): "detect" recall, where a claim merely overlaps >= 50 % of the plant's i-range on
  the right diagonal (|(j - i) - (j0 - i0)| <= 30 + the plant's |len_j - len_i|).

FINISH LINE (calibrated, see challenges/c26/CALIBRATION.json): on the sealed seed (40 books, held-out text,
keyskip), recall >= 0.80 over all plants of L >= 300 key positions AND false-win <= 0.05, then code review.
--lp2 output is "flagged-for-review", never "solved": a claim on LP2 goes to the human oracle (HUMAN-ORACLE.md).
"""
import argparse
import bisect
import hashlib
import json
import math
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

NRUNES = 12956
BANDS = ((150, 300), (300, 600), (600, 1000))     # key positions; last band inclusive of 1000
BAND_NAMES = ("150-300", "300-600", "600-1000")
TOL = 10
MAX_CLAIMS = 10
DELTA = 0.187                                     # V-DELETE deletion rate (C11, round48/M1 F2)
PLANT_GAP = 50
FINISH_MIN_L, FINISH_RECALL, FINISH_FALSE_WIN = 300, 0.80, 0.05
DEFAULT_BUDGET = 4 * 3600
CAL_PATH = os.path.join(HERE, "c26", "CALIBRATION.json")


def _H():
    import _heavy as H
    return H


# ------------------------------------------------------------------------------------------------ text
_STREAMS = {}


def text_stream(paths=None):
    key = tuple(paths) if paths else None
    if key not in _STREAMS:
        H = _H()
        _STREAMS[key] = H.english_stream(list(paths)) if paths else H.english_stream()
    return _STREAMS[key]


# ------------------------------------------------------------------------------------------------ encipher
def enc_keyskip(P, K, rng):
    import skipdecode as sk
    C_, _, used = sk.encipher_keyskip(P, K, sign=-1, supp=_H().EXACT_SUPP, seed=rng.getrandbits(32))
    return C_, used


def enc_delete(P, K, rng):
    out, used, j, cp = [], [], 0, None
    for p in P:
        while (p + K[j]) % 29 == cp:
            j += 1
        cp = (p + K[j]) % 29
        if rng.random() >= DELTA:
            out.append(cp)
            used.append(j)
        j += 1
    return out, used


def cipher_span(used, a, L):
    """Printed range [i0, i1) enciphered by key positions [a, a+L)."""
    return bisect.bisect_left(used, a), bisect.bisect_left(used, a + L)


def aligned_pairs(used, a, b, L):
    pos = {k: t for t, k in enumerate(used)}
    out = []
    for k in range(a, a + L):
        t, s = pos.get(k), pos.get(k + b - a)
        if t is not None and s is not None:
            out.append((t, s) if t < s else (s, t))
    out.sort()
    return out


def band_of(L):
    for n, (lo, hi) in enumerate(BANDS):
        if lo <= L < hi or (n == len(BANDS) - 1 and L == hi):
            return n
    return None


def reuse_flags(seed, n_books):
    idx = list(range(n_books))
    random.Random(f"c26|{seed}|assign|{n_books}").shuffle(idx)
    flags = [False] * n_books
    for k in idx[:n_books // 2]:
        flags[k] = True
    return flags


def _geometry(rng, key_limit):
    """1-3 plants: (a, b, L), all ranges pairwise disjoint and >= PLANT_GAP apart, inside [0, key_limit)."""
    n = rng.randint(1, 3)
    for _ in range(1000):
        plants, ranges = [], []
        ok = True
        for _p in range(n):
            lo, hi = BANDS[rng.randrange(len(BANDS))]
            L = rng.randint(lo, hi - 1) if hi != BANDS[-1][1] else rng.randint(lo, hi)
            placed = False
            for _t in range(200):
                a, b = rng.randrange(0, key_limit - L), rng.randrange(0, key_limit - L)
                cand = [(a, a + L), (b, b + L)]
                if abs(a - b) < L + PLANT_GAP:
                    continue
                if all(x[1] + PLANT_GAP <= y[0] or y[1] + PLANT_GAP <= x[0] for x in cand for y in ranges):
                    plants.append((a, b, L))
                    ranges += cand
                    placed = True
                    break
            if not placed:
                ok = False
                break
        if ok:
            return plants
    raise RuntimeError("could not place plants")


def make_book(seed, k, has_reuse, construction="keyskip", paths=None):
    """One book: {"C", "reuse", "plants": [{a, b, L, band, i, i_end, j, j_end, pairs}], "construction"}.
    For a reuse-free book "plants" holds the DECOY geometry (no key was copied)."""
    H = _H()
    stream = text_stream(paths)
    rng = random.Random(f"c26|{seed}|{construction}|{k}")
    n_plain = NRUNES if construction == "keyskip" else int(NRUNES / (1 - DELTA)) + 400
    off = rng.randrange(len(stream))
    P = [stream[(off + t) % len(stream)] for t in range(n_plain)]
    key_len = int(n_plain * 1.6) + 1000
    K = H.rand_key(rng, key_len)
    geo = _geometry(rng, int(0.93 * NRUNES))
    if has_reuse:
        for a, b, L in geo:
            K[b:b + L] = K[a:a + L]
    enc = enc_keyskip if construction == "keyskip" else enc_delete
    C_, used = enc(P, K, rng)
    if len(C_) < NRUNES:
        raise RuntimeError("book too short; raise n_plain")
    C_, used = C_[:NRUNES], used[:NRUNES]
    plants = []
    for a, b, L in geo:
        i0, i1 = cipher_span(used, a, L)
        j0, j1 = cipher_span(used, b, L)
        if i0 > j0:
            i0, i1, j0, j1 = j0, j1, i0, i1
        assert j1 <= NRUNES and i1 > i0 and j1 > j0
        plants.append({"a": a, "b": b, "L": L, "band": band_of(L), "i": i0, "i_end": i1, "j": j0, "j_end": j1,
                       "pairs": aligned_pairs(used, a, b, L)})
    return {"k": k, "C": [int(c) for c in C_], "reuse": has_reuse, "plants": plants, "construction": construction}


def make_books(seed, n_books, construction="keyskip", paths=None):
    flags = reuse_flags(seed, n_books)
    return [make_book(seed, k, flags[k], construction, paths) for k in range(n_books)]


# ------------------------------------------------------------------------------------------------ scoring
def coerce_claims(v):
    """Validate a find_depth return value; returns a clean list (raises ValueError on a malformed one)."""
    if not isinstance(v, (list, tuple)):
        raise ValueError('return a list of {"i": int, "j": int, "len": int, "score": float}')
    out = []
    for e in v:
        if not isinstance(e, dict) or not all(x in e for x in ("i", "j", "len", "score")):
            raise ValueError('each claim must be {"i", "j", "len", "score"[, "len_j"]}')
        c = {"i": int(e["i"]), "j": int(e["j"]), "len": int(e["len"]), "len_j": int(e.get("len_j", e["len"])),
             "score": float(e["score"])}
        if c["score"] != c["score"]:
            raise ValueError("score is NaN")
        out.append(c)
    return out


def normalise(c):
    c = dict(c)
    c.setdefault("len_j", c["len"])
    if c["i"] > c["j"]:
        return {"i": c["j"], "j": c["i"], "len": c["len_j"], "len_j": c["len"], "score": c["score"]}
    return dict(c)


def matches(claim, plant, tol=TOL):
    c = normalise(claim)
    return (abs(c["i"] - plant["i"]) <= tol and abs(c["j"] - plant["j"]) <= tol
            and abs(c["i"] + c["len"] - plant["i_end"]) <= tol and abs(c["j"] + c["len_j"] - plant["j_end"]) <= tol)


def detects(claim, plant):
    """Diagnostic: right diagonal, >= 50 % overlap of the plant's i-range."""
    c = normalise(claim)
    li, lj = plant["i_end"] - plant["i"], plant["j_end"] - plant["j"]
    if abs((c["j"] - c["i"]) - (plant["j"] - plant["i"])) > 30 + abs(li - lj):
        return False
    ov = min(c["i"] + c["len"], plant["i_end"]) - max(c["i"], plant["i"])
    return ov >= 0.5 * li


def _assign(claims, plants, fn):
    """Greedy one-to-one assignment, claims in score order."""
    found, used_claims = [False] * len(plants), set()
    for ci in sorted(range(len(claims)), key=lambda x: -claims[x]["score"]):
        for pi, p in enumerate(plants):
            if not found[pi] and fn(claims[ci], p):
                found[pi] = True
                used_claims.add(ci)
                break
    return found


def top_claims(claims):
    return sorted(claims, key=lambda c: -c["score"])[:MAX_CLAIMS]


def score(books, claims_per_book, errors=None):
    H = _H()
    errors = errors or [None] * len(books)
    planted = [0] * len(BANDS)
    found = [0] * len(BANDS)
    detected = [0] * len(BANDS)
    free, free_wins = 0, 0
    per_book = []
    for bk, claims, err in zip(books, claims_per_book, errors):
        claims = top_claims(claims or [])
        row = {"k": bk["k"], "reuse": bk["reuse"], "n_claims": len(claims), "error": err}
        if bk["reuse"]:
            f = _assign(claims, bk["plants"], matches)
            d = _assign(claims, bk["plants"], detects)
            row["plants"] = [{"L": p["L"], "band": BAND_NAMES[p["band"]], "i": p["i"], "j": p["j"],
                              "len_i": p["i_end"] - p["i"], "len_j": p["j_end"] - p["j"], "found": ff, "detected": dd}
                             for p, ff, dd in zip(bk["plants"], f, d)]
            for p, ff, dd in zip(bk["plants"], f, d):
                planted[p["band"]] += 1
                found[p["band"]] += ff
                detected[p["band"]] += dd
        else:
            free += 1
            free_wins += bool(claims)
            row["false_win"] = bool(claims)
        per_book.append(row)
    bands = {}
    for n, name in enumerate(BAND_NAMES):
        bands[name] = {"found": found[n], "planted": planted[n],
                       "recall": round(found[n] / planted[n], 3) if planted[n] else None,
                       "wilson": H.wilson(found[n], planted[n]),
                       "detect_recall": round(detected[n] / planted[n], 3) if planted[n] else None}
    long_idx = [n for n, (lo, _) in enumerate(BANDS) if lo >= FINISH_MIN_L]
    lf, lp = sum(found[n] for n in long_idx), sum(planted[n] for n in long_idx)
    res = {"bands": bands,
           "finish_recall": {"found": lf, "planted": lp, "recall": round(lf / lp, 3) if lp else None,
                             "wilson": H.wilson(lf, lp)},
           "false_win": {"wins": free_wins, "books": free, "rate": round(free_wins / free, 3) if free else None,
                         "wilson": H.wilson(free_wins, free)},
           "n_books": len(books), "per_book": per_book,
           "errors": sum(1 for e in errors if e)}
    res["finish_met"] = bool(lp and free and lf / lp >= FINISH_RECALL and free_wins / free <= FINISH_FALSE_WIN
                             and res["errors"] == 0)
    return res


def print_table(name, res):
    print(f"\n{name}")
    print(f"  {'band (key pos.)':<16} {'found/planted':>14} {'recall':>7}  {'Wilson 95%':<15} {'detect*':>7}")
    for b, r in res["bands"].items():
        rec = "-" if r["recall"] is None else f"{r['recall']:.3f}"
        det = "-" if r["detect_recall"] is None else f"{r['detect_recall']:.3f}"
        print(f"  {b:<16} {r['found']:>6}/{r['planted']:<7} {rec:>7}  {str(r['wilson']):<15} {det:>7}")
    fr = res["finish_recall"]
    fw = res["false_win"]
    print(f"  {'L >= 300 (scored)':<16} {fr['found']:>6}/{fr['planted']:<7} "
          f"{('-' if fr['recall'] is None else format(fr['recall'], '.3f')):>7}  {str(fr['wilson']):<15}")
    print(f"  false-win: {fw['wins']}/{fw['books']} reuse-free books = {fw['rate']}  Wilson {fw['wilson']}"
          + (f"   ERRORS {res['errors']}" if res["errors"] else ""))
    print("  * detect = diagnostic (right diagonal, >= 50 % overlap), not scored")


# ------------------------------------------------------------------------------------------------ sandbox
class DepthSandbox:
    """_sandbox.Sandbox, but the child coerces the return value with coerce_claims (a list of claim dicts,
    which none of _sandbox's kinds accepts). Same isolation: python -I, minimal env, repo root as cwd."""

    def __new__(cls, path, timeout=None):
        import _sandbox

        class _SB(_sandbox.Sandbox):
            def _start(self):
                import queue
                import threading
                env = {k: os.environ[k] for k in _sandbox._ENV_KEEP if k in os.environ}
                env["PYTHONIOENCODING"] = "utf-8"
                self.p = subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), "--child", self.path],
                                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=_sandbox.ROOT, env=env,
                                          text=True, encoding="utf-8", bufsize=1)
                self.q = queue.Queue()
                p, q = self.p, self.q

                def pump():
                    for line in p.stdout:
                        q.put(line)
                    q.put(None)
                threading.Thread(target=pump, daemon=True).start()
                hello = self._read(timeout=300)
                if "e" in hello:
                    self.close()
                    raise _sandbox.SubmissionError(f"could not load {self.path}: {hello['e']}")
                self.attrs = hello.get("attrs", {})
        return _SB(path, "find_depth", "depth", attrs=("NAME", "THRESHOLD"), timeout=timeout)


def _child(path):
    sys.path.insert(0, HERE)
    import _sandbox
    orig = _sandbox._coerce
    _sandbox._coerce = lambda kind, v: coerce_claims(v) if kind == "depth" else orig(kind, v)
    _sandbox._child(path, "find_depth", "depth", ["NAME", "THRESHOLD"])


def run_submission(path, books, budget):
    import _sandbox
    claims, errors = [None] * len(books), [None] * len(books)
    t0 = time.time()
    order = list(range(len(books)))
    random.SystemRandom().shuffle(order)
    sb = DepthSandbox(path, timeout=budget)
    try:
        for k in order:
            try:
                claims[k] = sb.call(books[k]["C"])
            except _sandbox.SubmissionError as e:
                errors[k] = f"{type(e).__name__}: {e}"
                claims[k] = []
                if sb.p.poll() is not None:
                    sb._start()
    finally:
        sb.close()
    return claims, errors, time.time() - t0


# ------------------------------------------------------------------------------------------------ oracle
def oracle_claims(book, z_thr=None):
    """The ceiling (examples/c26_oracle.py): told every plant's true alignment walk (decoys on reuse-free books),
    scores it with the English difference-LLR and claims the exact truth when z > its frozen threshold."""
    sys.path.insert(0, os.path.join(HERE, "examples"))
    import c26_oracle as O
    return O.claims(book["C"], book["plants"], z_thr)


# ------------------------------------------------------------------------------------------------ lp2
def run_lp2(path, budget, construction_note=True):
    H = _H()
    x = H.lp2_stream()
    out = {}
    sb = DepthSandbox(path, timeout=budget)
    try:
        fwd = coerce_claims(sb.call(x))
        rev_raw = coerce_claims(sb.call(x[::-1]))
    finally:
        sb.close()
    n = len(x)
    rev = []
    for c in rev_raw:   # map reversed coordinates back: run [i, i+len) reversed = [n-i-len, n-i)
        rev.append({"i": n - c["i"] - c["len"], "j": n - c["j"] - c["len_j"], "len": c["len"], "len_j": c["len_j"],
                    "score": c["score"]})
    out["forward"] = [normalise(c) for c in top_claims(fwd)]
    out["reversed"] = [normalise(c) for c in top_claims(rev)]
    return out


# ------------------------------------------------------------------------------------------------ self-test
def self_test(args):
    H = _H()
    ok = True

    def check(name, cond, extra=""):
        nonlocal ok
        print(f"  [{'ok' if cond else 'FAIL'}] {name} {extra}")
        ok = ok and bool(cond)

    seed = 2026121426 if args.seed is None else args.seed
    nb = args.books or 6
    print(f"C26 self-test   seed={seed}   books={nb}   construction={args.construction}")
    t0 = time.time()
    books = make_books(seed, nb, args.construction, args.text)
    print(f"  built {nb} books in {time.time() - t0:.1f}s")
    b2 = make_book(seed, 0, books[0]["reuse"], args.construction, args.text)
    check("generator is deterministic in (seed, k)", b2["C"] == books[0]["C"] and b2["plants"] == books[0]["plants"])
    check("every book has 12,956 runes", all(len(b["C"]) == NRUNES for b in books))
    check("half the books carry reuse", sum(b["reuse"] for b in books) == nb // 2)
    dbl = sum(sum(1 for t in range(1, NRUNES) if b["C"][t] == b["C"][t - 1]) for b in books) / (nb * (NRUNES - 1))
    check("doublet rate is LP2's (~0.66 %)", 0.003 < dbl < 0.011, f"({100 * dbl:.3f} %)")
    # aligned pairs of a real plant really share key: c_t - c_s = p_t - p_s, so the coincidence rate is English's
    same = tot = 0
    for b in books:
        if b["reuse"]:
            for p in b["plants"]:
                for t, s in p["pairs"]:
                    same += b["C"][t] == b["C"][s]
                    tot += 1
    check("planted pairs coincide at English's rate (~0.062), not 1/29", tot and 0.045 < same / tot < 0.085,
          f"({same}/{tot} = {same / max(1, tot):.4f})")
    check("empty claims -> recall 0, false-win 0",
          (lambda r: r["false_win"]["wins"] == 0 and all(v["found"] == 0 for v in r["bands"].values()))(
              score(books, [[] for _ in books])))
    orc = [oracle_claims(b) for b in books]
    r_or = score(books, orc)
    print_table("ORACLE (told the true walk; difference-LLR z > frozen bar) on these books", r_or)
    check("oracle finds every plant of L >= 600 here", r_or["bands"]["600-1000"]["found"]
          == r_or["bands"]["600-1000"]["planted"])
    # spam is not a free lunch: a claim on every reuse-free book is a false win
    spam = [[{"i": 0, "j": 5000, "len": 300, "score": 1.0}] for _ in books]
    check("a constant claim is a false win on every reuse-free book", score(books, spam)["false_win"]["rate"] == 1.0)
    if not args.no_sandbox:
        for name in ("c26_kappa_baseline.py", "c26_walk_finder.py"):
            p = os.path.join(HERE, "examples", name)
            t1 = time.time()
            cl, err, _ = run_submission(p, books, args.budget)
            r = score(books, cl, err)
            print_table(f"{name} (sandboxed, frozen threshold) on these books  [{time.time() - t1:.0f}s]", r)
            check(f"{name} ran without errors", r["errors"] == 0)
            check(f"{name} stays below the finish line here (it is a reference, not a crossing)", not r["finish_met"])
    if os.path.exists(CAL_PATH):
        cal = json.load(open(CAL_PATH, encoding="utf-8"))
        print(f"\nFULL CALIBRATION (challenges/c26/CALIBRATION.json, {cal.get('measured', '')}):")
        for row in cal.get("table", []):
            print("  " + row)
        print("  " + cal.get("finish_line", ""))
    print(f"\n{time.time() - t0:.0f}s   SELF-TEST " + ("PASS" if ok else "FAIL"))
    return ok


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("submission", nargs="?", help=".py defining find_depth(C)")
    ap.add_argument("--books", type=int, default=None, help="books (scored run: 40; default 20, self-test 6)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--construction", choices=("keyskip", "delete"), default="keyskip")
    ap.add_argument("--text", action="append", help="plaintext source(s) instead of the English dev texts")
    ap.add_argument("--budget", type=float, default=DEFAULT_BUDGET, help="wall-clock seconds per book (4 h)")
    ap.add_argument("--lp2", action="store_true", help="run find_depth on LP2 (forward and reversed)")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--no-sandbox", action="store_true", help="self-test: skip the two sandboxed references")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.self_test:
        sys.exit(0 if self_test(a) else 1)
    if not a.submission:
        ap.error("give a submission .py (or --self-test)")
    if a.lp2:
        out = run_lp2(a.submission, a.budget)
        if a.json:
            print(json.dumps({"lp2": out, "status": "flagged-for-review" if (out["forward"] or out["reversed"])
                              else "no claims"}, indent=1))
        else:
            print(f"C26 on LP2 (12,956 runes), {a.submission}")
            for d in ("forward", "reversed"):
                print(f"  {d}: {len(out[d])} claim(s) above the file's frozen threshold")
                for c in out[d]:
                    print(f"    i={c['i']} j={c['j']} len={c['len']} len_j={c['len_j']} score={c['score']:.3f}"
                          "   -> FLAGGED FOR REVIEW (not a solve; liber-primus/HUMAN-ORACLE.md)")
        sys.exit(0)
    H = _H()
    seed = H.resolve_seed(a.seed)
    nb = a.books or 20
    if not a.json:
        H.banner("C26 find the pad in depth", seed, f"books={nb}  construction={a.construction}  budget={a.budget:.0f}s/book")
    books = make_books(seed, nb, a.construction, a.text)
    claims, errors, secs = run_submission(a.submission, books, a.budget)
    res = score(books, claims, errors)
    res.update({"seed": seed, "seed_sha256": hashlib.sha256(str(seed).encode()).hexdigest(),
                "construction": a.construction, "seconds": round(secs, 1), "submission": a.submission})
    if a.json:
        print(json.dumps(res, indent=1))
    else:
        print_table(a.submission, res)
        print(f"\nwall-clock {secs:.0f}s for {nb} books")
        if res["finish_met"] and nb < 40:
            print("Looks good: re-run with --books 40 (the scored size) on a fresh seed before you submit.")
        print("FINISH LINE MET, pending code review" if res["finish_met"] and nb >= 40 else "finish line not met")
    sys.exit(0 if res["finish_met"] and nb >= 40 else 1)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--child":
        _child(sys.argv[2])
    else:
        main()
