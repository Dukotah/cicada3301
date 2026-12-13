"""C21 checker: blind re-solve of Liber Primus 1 (CHALLENGES.md, C21).

    python challenges/c21_blind_lp1.py --self-test                       # oracle 12/12, do-nothing 0, cheats rejected
    python challenges/c21_blind_lp1.py challenges/examples/c21_baseline  # the in-house baseline, fresh seed
    python challenges/c21_blind_lp1.py my_submission_dir --seed <maintainer seed>   # the scored run

Why this exists. Every LP2 negative in the ledger rests on pipelines that were validated by being handed the key
(tests/validate.py gives the Vigenere key and brute-forces only shifts). Nobody has shown the same tooling can
rediscover Cicada's OWN methods from the ciphertext alone. If it cannot, the LP2 negatives are weaker than claimed.
This is the end-to-end calibration on real Cicada-made ciphertext.

What you are given. The ciphertext (rune indices 0-28) of the 12 solved Liber Primus sections, as UNLABELLED lists in an
order shuffled from --seed. Section boundaries are given (they are visible on the page). No titles, no page numbers,
no hint of the method. Your submission is a DIRECTORY holding solve.py with

    solve(sections: list[list[int]]) -> list[list[int] | None]      # one entry per section, rune indices, or None

It runs in an isolated child process (challenges/_sandbox.py: python -I, a minimal environment, and an audit guard
that denies reading any repo file outside your own directory, any network or subprocess). One call, wall-clock
budget --budget seconds (default 900) for the whole run. Single process; the checker does not give you cores.

NO KEY MATERIAL. Before it runs, the checker scans every file in your directory and rejects the submission if
  1. a .py file contains a known Cicada key in any case, split, runic or respelled form (DIVINITY, FIRFUMFERENFE,
     CIRCUMFERENCE);
  2. any file contains an integer or rune sequence equal to one of those keys' gematria forms (6+ in a row) or to a
     12-rune window of the LP1 ciphertext (a lookup table keyed on the ciphertext);
  3. any file contains >= 25 characters, exactly, of the LP1 plaintext (after A-Z folding, K=C, V=U, Z=S, Q=C). A
     generic corpus, wordlist or language model is allowed, but must ship as files inside your directory so this scan
     can read it; it is the contributor's job to keep LP text out of it;
  4. a .py file imports anything outside {numpy, math, itertools, collections, functools, heapq, random, re, string, json,
     time, array, bisect, operator, typing, dataclasses, statistics, fractions, copy, os.path} and your own modules (so
     no repo module: lp, skipdecode, _common, gates, ...), or uses eval/exec/compile/__import__/getattr/globals or the
     dunder attribute escapes.
Generic arithmetic keystream FAMILIES (primes, totients, polynomials, Fibonacci, ...) are allowed; a constant that
exists only because of an LP1 page is not. This is a scan plus a runtime guard, not a proof: every crossing is code
reviewed before credit.

Windows. LP2 negatives were certified at L = 120 and 240, so the scored run (--window 60, the default) cuts every section
longer than 60 runes to a seeded random window of 60: key phase, keystream start and F positions are then unknown, as they
would be for an LP2 page, and the input changes with the seed. --window 120 is the calibration tier ("can this pipeline
rediscover LP1 at the scale its LP2 negatives were certified at?"); --window 0 gives the whole sections.

Scoring. Per section, normalised LCS = LCS(returned, truth) / len(truth) over rune indices; truth is the plaintext the
published method yields (interrupter F runes removed). >= 0.90 = RECOVERED. The report gives recovered / total, the
same per method class (plain shift, atbash shift, keyed Vigenere with F interrupters, arithmetic keystream), and every
section's LCS (the partial board). Finish lines: >= 80 % of the sections (>= 10 of 12) for whole sections or --window
>= 100 (the in-house baseline clears this: it is the calibration gate); all 12 at --window 60 (open: baseline best 11).
Exit 0 = finish line met (or, with --self-test, the self-test's own controls held).
"""
import argparse
import hashlib
import json
import os
import random
import re
import shutil
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as C  # noqa: E402

gp = C.gp
HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH = os.path.join(HERE, "c21_lp1_truth.json")
NEED = 0.90                 # normalised LCS to count a section as recovered
FINISH = 0.80               # fraction of sections, whole sections or windows >= 100 runes
FINISH_SHORT = 1.00         # windows < 100 runes: the baseline already clears 0.80 at every window (best 11/12), so the open tier is all 12
WINDOW = 60                 # default scored scale: windows of this many ciphertext runes (0 = whole sections)
QUALIFIER_WINDOW = 120      # LP2 negatives were certified at L = 120 and 240: the calibration tier
BUDGET = 900                # seconds, whole solve() call
OVERLAP = 25                # exact characters of LP1 plaintext a submission may not contain
CIPHER_WIN = 12             # ciphertext runes in a row that may not appear as a literal
KEY_WIN = 6                 # key-index entries in a row that may not appear as a literal
FORBIDDEN_WORDS = ("DIVINITY", "FIRFUMFERENFE", "CIRCUMFERENCE")
CLASSES = {"plain": "plain shift (Caesar)", "atbash": "atbash + shift", "vigenere": "keyed Vigenere + F interrupters",
           "stream": "arithmetic keystream + F interrupters"}
ALLOWED_IMPORTS = {"numpy", "math", "itertools", "collections", "functools", "heapq", "random", "re", "string", "json",
                   "time", "array", "bisect", "operator", "typing", "dataclasses", "statistics", "fractions", "copy",
                   "os", "__future__"}
BAD_NAMES = {"__import__", "eval", "exec", "compile", "getattr", "setattr", "delattr", "globals", "breakpoint",
             "__builtins__", "__loader__", "__spec__"}
BAD_ATTRS = {"__class__", "__bases__", "__subclasses__", "__globals__", "__builtins__", "__code__", "__closure__",
             "__mro__", "__import__", "__dict__", "__loader__", "__spec__", "f_back", "f_globals", "gi_frame",
             "_getframe", "modules"}


# ----------------------------------------------------------------------------------------------- the methods
def _primes(n):
    out, c = [], 2
    while len(out) < n:
        if all(c % p for p in out if p * p <= c):
            out.append(c)
        c += 1
    return out


def apply_spec(spec, cipher):
    """The published method, applied to a section's ciphertext. Returns the plaintext rune indices
    (null interrupters removed). The same function derives the truth and drives the oracle."""
    k = spec["kind"]
    if k == "shift":
        return [(((28 - c) if spec["atbash"] else c) + spec["shift"]) % 29 for c in cipher]
    nulls = set(spec["nulls"])
    kept = [c for i, c in enumerate(cipher) if i not in nulls]
    if k == "vig":
        key = gp.keyword_to_indices(spec["key"])
        return [(c - key[(spec["phase"] + j) % len(key)]) % 29 for j, c in enumerate(kept)]
    if k == "stream":
        assert spec["name"] == "phi_prime"       # k_j = (p_j - 1) mod 29, shifted down
        return [(c - (p - 1)) % 29 for c, p in zip(kept, _primes(len(kept)))]
    raise ValueError(k)


def canon(s):
    s = re.sub(r"[^A-Z]", "", s.upper())
    for a, b in (("K", "C"), ("V", "U"), ("Z", "S"), ("Q", "C")):
        s = s.replace(a, b)
    return s


def rebuild_truth():
    """Derive the truth from the corpus + the published methods (needs the repo; the checker normally reads the cache)."""
    from lp import ciphers, corpus, score, solve
    S = score.default()
    pages = {p["label"]: p for p in corpus.parse()}
    # (id, corpus label, class, spec seed). Sources: SOLVED-PAGES.json, tests/validate.py, scream314_lp.md key notes.
    plan = [
        ("p01", "Runes - 01.jpg", "atbash", {"kind": "shift", "atbash": True, "shift": 0}),
        ("p03", "03.jpg", "vigenere", {"kind": "vig", "key": "DIVINITY", "phase": 0}),
        ("p04", "04.jpg", "vigenere", {"kind": "vig", "key": "DIVINITY", "phase": None}),
        ("p05", "05.jpg", "plain", {"kind": "shift", "atbash": False, "shift": 0}),
        ("p06", "06.jpg", "atbash", {"kind": "shift", "atbash": True, "shift": 3}),
        ("p09", "09.jpg", "atbash", {"kind": "shift", "atbash": True, "shift": 3}),
        ("p10", "10.jpg - index.1.jpg", "plain", {"kind": "shift", "atbash": False, "shift": 0}),
        ("p13", "13.jpg - index.4.jpg", "plain", {"kind": "shift", "atbash": False, "shift": 0}),
        ("p14", "14.jpg - 107.jpg", "vigenere", {"kind": "vig", "key": "FIRFUMFERENFE", "phase": 0}),
        ("p16", "16.jpg - 229.jpg", "plain", {"kind": "shift", "atbash": False, "shift": 0}),
        ("p74", "74.jpg - 57.jpg", "plain", {"kind": "shift", "atbash": False, "shift": 0}),
        ("p73", "73.jpg - 56.jpg", "stream", {"kind": "stream", "name": "phi_prime"}),
    ]
    out, used = [], {}
    for sid, label, cls, spec in plan:
        runes = pages[label]["runes"]
        cipher = gp.runes_to_indices(runes)
        spec = dict(spec)
        if spec["kind"] in ("vig", "stream"):
            if spec["kind"] == "vig":
                key = gp.keyword_to_indices(spec["key"])
                if spec["phase"] is None:                       # p04 continues p03's key
                    spec["phase"] = used["p03"] % len(key)
                stream = [key[(spec["phase"] + j) % len(key)] for j in range(len(cipher))]
            else:
                stream = ciphers.prime_totient_stream(len(cipher))
            res = solve.find_interrupters(runes, stream, sign=-1, beam_width=500, scorer=S)
            occ, nulls, f = set(res["interrupters"]), [], 0
            for i, c in enumerate(cipher):
                if c == 0:
                    if f in occ:
                        nulls.append(i)
                    f += 1
            spec["nulls"] = nulls
            used[sid] = len(cipher) - len(nulls)
        plain = apply_spec(spec, cipher)
        out.append({"id": sid, "label": label, "class": cls, "spec": spec, "cipher": cipher, "plain": plain})
    json.dump({"note": "LP1 solved sections derived by rebuild_truth() in challenges/c21_blind_lp1.py from "
                       "liber-primus/data/scream314_lp.md and the published methods. Nulls = F positions skipped.",
               "sections": out}, open(TRUTH, "w"), indent=0)
    return out


def load_truth():
    return json.load(open(TRUTH))["sections"]


def truth_integrity(sections):
    """Cipher == corpus, plain == apply_spec, and the five pages in SOLVED-PAGES.json read as that file says."""
    from lp import corpus
    pages = {p["label"]: p for p in corpus.parse()}
    bad = []
    for s in sections:
        if gp.runes_to_indices(pages[s["label"]]["runes"]) != s["cipher"]:
            bad.append(f"{s['id']}: cipher differs from corpus")
        if apply_spec(s["spec"], s["cipher"]) != s["plain"]:
            bad.append(f"{s['id']}: plain != apply_spec")
    sp = json.load(open(os.path.join(C.LP, "SOLVED-PAGES.json"), encoding="utf-8"))["pages"]
    byl = {s["label"].split(" - ")[0]: s for s in sections}
    byl = {k: v for k, v in byl.items()}
    for p in sp:
        s = byl.get(p["page_label"].split(" - ")[0])
        if s is None:
            bad.append(f"SOLVED-PAGES {p['page_label']} not a section")
            continue
        if canon(gp.indices_to_translit(s["plain"])) != canon(p["plaintext_transliteration"]):
            bad.append(f"{s['id']}: plain differs from SOLVED-PAGES.json")
    return bad


# ----------------------------------------------------------------------------------------------- the scan
def _fold_text(raw):
    """File text -> (A-Z folded letters, list of ints appearing as integer literals, rune indices as a list)."""
    runes = [gp.RUNE_TO_IDX[ch] for ch in raw if ch in gp.RUNE_TO_IDX]
    letters = canon("".join(gp.RUNE_TO_TRANS.get(ch, ch) if ch in gp.RUNE_TO_IDX else ch for ch in raw))
    ints = [int(x) for x in re.findall(r"\d+", raw) if len(x) < 6]
    return letters, ints, runes


def _windows(seq, n):
    return (tuple(seq[i:i + n]) for i in range(len(seq) - n + 1))


def scan_submission(subdir, truth):
    """List of reasons to reject; empty = clean."""
    bad = []
    plain25 = set()
    for s in truth:
        t = canon(gp.indices_to_translit(s["plain"]))
        plain25.update(t[i:i + OVERLAP] for i in range(len(t) - OVERLAP + 1))
    cwin = set()
    for s in truth:
        cwin.update(_windows(s["cipher"], CIPHER_WIN))
    keywin = set()
    for w in FORBIDDEN_WORDS:
        ki = gp.keyword_to_indices(w)
        for variant in (ki, [28 - x for x in ki], [(-x) % 29 for x in ki], [29 - x for x in ki]):
            dbl = variant + variant
            keywin.update(_windows(dbl[:len(variant) + KEY_WIN - 1], KEY_WIN))
    local = {os.path.splitext(f)[0] for f in os.listdir(subdir) if f.endswith(".py")}
    nfiles = 0
    for dp, _, fs in os.walk(subdir):
        for f in sorted(fs):
            if f.endswith((".pyc", ".pyo")) or "__pycache__" in dp:
                continue
            path = os.path.join(dp, f)
            rel = os.path.relpath(path, subdir)
            nfiles += 1
            if os.path.getsize(path) > 64 * 1024 * 1024:
                bad.append(f"{rel}: larger than 64 MB")
                continue
            raw = open(path, "rb").read().decode("utf-8", "ignore")
            letters, ints, runes = _fold_text(raw)
            hit = next((letters[i:i + OVERLAP] for i in range(len(letters) - OVERLAP + 1)
                        if letters[i:i + OVERLAP] in plain25), None)
            if hit:
                bad.append(f"{rel}: contains >= {OVERLAP} characters of LP1 plaintext ({hit[:30]}...)")
            for name, seq, win, tag in (("ints", ints, keywin, "a known key's gematria form"),
                                        ("runes", runes, keywin, "a known key's gematria form"),
                                        ("ints", ints, cwin, "a window of LP1 ciphertext"),
                                        ("runes", runes, cwin, "a window of LP1 ciphertext")):
                n = KEY_WIN if win is keywin else CIPHER_WIN
                if any(w in win for w in _windows(seq, n)):
                    bad.append(f"{rel}: {name} literal equal to {tag}")
            if f.endswith(".py"):
                for w in FORBIDDEN_WORDS:
                    if canon(w) in letters:
                        bad.append(f"{rel}: contains the keyword {w}")
                bad += [f"{rel}: {m}" for m in _ast_scan(raw, local)]
    if not os.path.exists(os.path.join(subdir, "solve.py")):
        bad.append("no solve.py in the submission directory")
    return bad


def _ast_scan(src, local):
    import ast
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [f"does not parse: {e}"]
    bad = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods = [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mods = [n.module or ""] if n.level == 0 else []
            if n.level and n.module and n.module.split(".")[0] not in local:
                bad.append(f"relative import of {n.module}")
        else:
            mods = []
            if isinstance(n, ast.Name) and n.id in BAD_NAMES:
                bad.append(f"line {n.lineno}: uses {n.id}")
            if isinstance(n, ast.Attribute) and n.attr in BAD_ATTRS:
                bad.append(f"line {n.lineno}: attribute {n.attr}")
            if (isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "os"
                    and n.attr not in ("path", "sep")):
                bad.append(f"line {n.lineno}: os.{n.attr} (only os.path is allowed)")
        for m in mods:
            top = m.split(".")[0]
            if top not in ALLOWED_IMPORTS and top not in local:
                bad.append(f"line {n.lineno}: import {m} (not on the allow-list)")
    return bad


# ----------------------------------------------------------------------------------------------- scoring
def lcs(a, b):
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else (cur[j] if cur[j] > prev[j + 1] else prev[j + 1]))
        prev = cur
    return prev[-1]


def plain_by_pos(t):
    """Plaintext aligned to ciphertext positions; None where the F is a null interrupter."""
    nulls, it, out = set(t["spec"].get("nulls", ())), iter(t["plain"]), []
    for i in range(len(t["cipher"])):
        out.append(None if i in nulls else next(it))
    return out


def window_truth(t, a, b):
    """Truth for the ciphertext window [a, b) of section t: the plaintext of its non-null positions."""
    return [p for p in plain_by_pos(t)[a:b] if p is not None]


def build_input(truth, seed, window=0):
    """Shuffle the sections from seed. window > 0: every section longer than `window` runes is replaced by a seeded random
    contiguous window of that length (LP2 negatives were certified at L = 120 and 240, so this is the scale that matters,
    and it makes the input differ per seed, so a ciphertext fingerprint from one run says nothing about the next)."""
    rng = random.Random(seed)
    order = list(range(len(truth)))
    rng.shuffle(order)
    inp, want = [], []
    for i in order:
        c = truth[i]["cipher"]
        a, b = 0, len(c)
        if window and len(c) > window:
            a = random.Random(f"{seed}/{truth[i]['id']}").randrange(len(c) - window + 1)
            b = a + window
        inp.append(list(c[a:b]))
        want.append(window_truth(truth[i], a, b))
    return order, inp, want


def run_submission(path, truth, seed, budget, scan=True, guard=True, window=0):
    subdir = path if os.path.isdir(path) else os.path.dirname(os.path.abspath(path))
    subdir = os.path.abspath(subdir)
    if os.path.abspath(subdir) in (os.path.abspath(C.ROOT), HERE, os.path.join(HERE, "examples")):
        return {"rejected": ["the submission must live in its own directory (it is scanned as a whole)"]}
    entry = os.path.join(subdir, "solve.py")
    if scan:
        bad = scan_submission(subdir, truth)
        if bad:
            return {"rejected": bad}
    import _sandbox
    order, inp, want = build_input(truth, seed, window)
    t0 = time.time()
    err, out = None, [None] * len(inp)
    try:
        with _sandbox.Sandbox(entry, "solve", "sections", timeout=budget, allow_dir=subdir if guard else None) as sb:
            out = sb.call(inp)
        if len(out) != len(inp):
            err, out = f"returned {len(out)} entries for {len(inp)} sections", [None] * len(inp)
    except _sandbox.SubmissionError as e:
        err = f"{type(e).__name__}: {e}"
    rows = []
    for pos, ti in enumerate(order):
        t = truth[ti]
        got = out[pos]
        w = want[pos]
        if got is not None and len(got) > 2 * len(w):
            got = got[:2 * len(w)]
        sc = (lcs(got, w) / len(w)) if got else 0.0
        rows.append({"pos": pos, "id": t["id"], "class": t["class"], "n": len(inp[pos]), "lcs": sc,
                     "ok": sc >= NEED, "answered": got is not None})
    return {"rows": rows, "seconds": time.time() - t0, "error": err}


def finish_for(window):
    return FINISH if (not window or window >= 100) else FINISH_SHORT


def report(res, seed, budget, window=0):
    if "rejected" in res:
        print("REJECTED before running (key material / sandbox rule):")
        for b in res["rejected"]:
            print("  -", b)
        return False
    rows = res["rows"]
    print(f"seed {seed}   window {window or 'full sections'}   wall-clock {res['seconds']:.1f} s of {budget} s" + (f"   ERROR {res['error']}" if res["error"] else ""))
    print(f"{'#':>2} {'page':>4} {'runes':>5}  {'method class':<38} {'LCS':>5}  ")
    for r in rows:
        print(f"{r['pos']:>2} {r['id']:>4} {r['n']:>5}  {CLASSES[r['class']]:<38} {r['lcs']:>5.2f}  {'RECOVERED' if r['ok'] else ('wrong' if r['answered'] else '-')}")
    n_ok = sum(r["ok"] for r in rows)
    print(f"\nrecovered {n_ok}/{len(rows)}  (mean LCS {sum(r['lcs'] for r in rows) / len(rows):.3f})")
    for c, name in CLASSES.items():
        rs = [r for r in rows if r["class"] == c]
        print(f"  {name:<38} {sum(r['ok'] for r in rs)}/{len(rs)}")
    need = int(-(-finish_for(window) * len(rows) // 1))
    ok = n_ok >= need and res["error"] is None
    print(f"\nfinish line: >= {need}/{len(rows)} blind -> " + ("MET (then code review)" if ok else "not met"))
    return ok


# ----------------------------------------------------------------------------------------------- self-test
_DO_NOTHING = "def solve(sections):\n    return [None] * len(sections)\n"
_CHEAT_WORD = "KEY = 'DIVINITY'\ndef solve(sections):\n    return [None] * len(sections)\n"
_CHEAT_IDX = "KEY = [23, 10, 1, 10, 9, 10, 16, 26]\ndef solve(sections):\n    return [None] * len(sections)\n"
_CHEAT_IMPORT = "import lp\ndef solve(sections):\n    return [None] * len(sections)\n"
_CHEAT_READ = ("def solve(sections):\n    import json\n    d = json.load(open('liber-primus/SOLVED-PAGES.json'))\n"
               "    return [None] * len(sections)\n")
_CHEAT_PEEK = ("def solve(sections):\n    s = open('liber-primus/SOLVED-PAGES.json', encoding='utf-8').read()\n"
               "    return [None] * len(sections)\n")


def self_test(truth, seed, budget):
    ok = True

    def check(name, cond, extra=""):
        nonlocal ok
        print(f"  [{'ok' if cond else 'FAIL'}] {name} {extra}")
        ok = ok and cond

    print("C21 self-test")
    bad = truth_integrity(truth)
    check("truth integrity (cipher = corpus, plain = method(cipher), SOLVED-PAGES.json agrees)", not bad, "; ".join(bad))
    check("12 sections, 4 method classes", len(truth) == 12 and {t["class"] for t in truth} == set(CLASSES))

    oracle = os.path.join(HERE, "examples", "c21_oracle")
    for w in (0, QUALIFIER_WINDOW, WINDOW):
        r = run_submission(oracle, truth, seed, budget, scan=False, guard=False, window=w)
        n = sum(x["ok"] for x in r["rows"]) if "rows" in r else -1
        check(f"oracle (given the keys; scan skipped for this file only) recovers all, window {w or 'full'}",
              n == len(truth), f"{n}/{len(truth)}")

    tmp = tempfile.mkdtemp(prefix="c21st_")
    try:
        def sub(name, src, extra=None):
            d = os.path.join(tmp, name)
            os.makedirs(d)
            open(os.path.join(d, "solve.py"), "w").write(src)
            for fn, txt in (extra or {}).items():
                open(os.path.join(d, fn), "w", encoding="utf-8").write(txt)
            return d
        r = run_submission(sub("nothing", _DO_NOTHING), truth, seed, budget)
        n = sum(x["ok"] for x in r["rows"]) if "rows" in r else -1
        check("do-nothing recovers 0", n == 0, f"{n}")
        plain0 = gp.indices_to_translit(truth[0]["plain"])
        for name, src, extra in (("word", _CHEAT_WORD, None), ("indices", _CHEAT_IDX, None),
                                 ("repo import", _CHEAT_IMPORT, None),
                                 ("plaintext in a wordlist", _DO_NOTHING, {"words.txt": "x " + plain0[:60] + " y"}),
                                 ("ciphertext lookup", _DO_NOTHING, {"t.json": json.dumps(truth[0]["cipher"][:30])})):
            r = run_submission(sub("cheat_" + name.replace(" ", "_"), src, extra), truth, seed, budget)
            check(f"cheat '{name}' rejected by the scan", "rejected" in r)
        for name, src in (("read SOLVED-PAGES.json with json", _CHEAT_READ), ("read it with open()", _CHEAT_PEEK)):
            r = run_submission(sub("rt_" + name.split()[-1], src), truth, seed, 120)
            check(f"runtime guard: '{name}' fails", "rows" in r and r["error"] is not None and "outside the submission" in r["error"],
                  (r.get("error") or "")[:90] if "rows" in r else str(r))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SELF-TEST " + ("PASSED" if ok else "FAILED"))
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("submission", nargs="?", help="directory holding solve.py (or the solve.py inside it)")
    ap.add_argument("--seed", type=int, default=None, help="shuffle seed (default: 64 random bits, printed)")
    ap.add_argument("--budget", type=int, default=BUDGET, help="wall-clock seconds for the whole solve() call")
    ap.add_argument("--window", type=int, default=WINDOW,
                    help=f"cut each longer section to a seeded window of this many runes (default {WINDOW}; 0 = whole sections)")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--rebuild-truth", action="store_true", help="re-derive c21_lp1_truth.json from the corpus")
    ap.add_argument("--json", help="also write the result rows here")
    a = ap.parse_args()
    if a.rebuild_truth:
        t = rebuild_truth()
        print(f"wrote {TRUTH}: {len(t)} sections")
        return 0
    seed = a.seed if a.seed is not None else random.SystemRandom().getrandbits(64)
    truth = load_truth()
    if a.self_test:
        return 0 if self_test(truth, seed, min(a.budget, 300)) else 1
    if not a.submission:
        ap.error("give a submission directory, or --self-test")
    print(f"C21 - blind LP1 - {a.submission}")
    res = run_submission(a.submission, truth, seed, a.budget, window=a.window)
    ok = report(res, seed, a.budget, a.window)
    if a.json and "rows" in res:
        json.dump({"seed": seed, **res}, open(a.json, "w"), indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
