"""C19 checker: an independent second implementation of a ledger negative, diffed against ours. (CHALLENGES.md, C19)

    python challenges/c19_second_impl.py --self-test
    python challenges/c19_second_impl.py --list
    python challenges/c19_second_impl.py my_impl.py [--targets ID,ID] [--keys 64] [--seed <maintainer seed>]

Why this exists. An outside audit (PR #39, mak777uh; fixed in c1be92b) found a dead escalation path
(score >= 5.0 was unreachable), KJV substituted for the solved plaintext, and trial-division primes; RETSAM3301
(#20) found a cleaner that silently dropped the first 5% of markerless sources. A ledger negative can therefore
rest on a bug in code that every lane shares. The cure is a second implementation written from the row's
*specification*, not from our code, and run on the same inputs.

How it works.
  * `challenges/c19/specs/<row_id>.md` (and `_COMMON.md`) specify, for each target row, the inputs, the key
    space, the transform, and the score. They name only public data files. You do not need to read our code.
  * You write `run(row_id, keys, ciphertext) -> [{"plain_idx": [...], "score": float}, ...]`, one entry per key.
    Raise NotImplementedError for rows you did not implement; those targets are skipped.
  * The checker draws a fresh random subset of each target's key space from --seed (default 64 random bits,
    printed), runs OUR committed code for those keys (the adapters below call the row's own functions), runs
    your file in the `python -I` sandbox (challenges/_sandbox.py), and compares:
      - decrypts (`plain_idx`): exact, rune for rune;
      - score: within 1e-6 absolute.
    Every disagreement is listed with the key and both outputs.
  * Your source is refused if it imports anything outside the standard library, numpy, scipy, sympy, numba or
    gmpy2 (so no repo modules: liber-primus, lp, analysis, challenges ...), uses importlib/__import__/exec/
    eval/compile/subprocess/ctypes, touches sys.path, or names a path into liber-primus/analysis, the ledger
    or challenges/. It may read the public data files the specs name.

Finish line (either):
  (a) >= 99.5 % agreement on >= 2 targets on a sealed seed, with no disagreement on any attempted target ->
      "independently reproduced"; credit is recorded on those ledger rows. (At the default 64 keys the 99.5 %
      bar means zero disagreements: one miss is 98.4 %.)
  (b) any disagreement that, on maintainer adjudication, is OUR bug -> crossing, with credit, as for #39.
      A disagreement that is YOURS (you misread the spec) is not a finding; check the spec first.

Exit codes: 0 independently reproduced (a); 2 DISAGREEMENT - submit for adjudication; 1 anything else
(refused source, crash, fewer than two targets agreeing, bad arguments).

Self-test: a reference implementation written from the specs alone (challenges/examples/c19_reference_all.py,
no repo imports) must agree on all six targets, and a copy with one deliberate off-by-one per target (key phase,
prime index, start, column, offset ...) must be caught on that target. That is the instrument's own calibration.
"""
import argparse
import ast
import hashlib
import json
import os
import random
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _common as C  # noqa: E402  (repo source folders on sys.path)
from _sandbox import Sandbox, SubmissionError  # noqa: E402
from lp import ciphers as CI  # noqa: E402
from lp import gematria as gp  # noqa: E402
from lp import score as _score  # noqa: E402

LP = C.LP
N = 29
SPEC_DIR = os.path.join(HERE, "c19", "specs")
REFERENCE = os.path.join(HERE, "examples", "c19_reference_all.py")
SCORE_TOL = 1e-6
AGREE_BAR = 0.995
Q = _score.default()

ALLOWED_TOP = set(sys.stdlib_module_names) | {"numpy", "scipy", "sympy", "numba", "gmpy2", "__future__"}
DENIED_MODULES = {"importlib", "runpy", "subprocess", "ctypes", "pkgutil", "zipimport", "imp", "builtins",
                  "code", "codeop", "pdb", "multiprocessing", "socket", "urllib", "http", "ftplib"}
DENIED_NAMES = {"__import__", "eval", "exec", "compile"}
DENIED_STR = re.compile(r"analysis[/\\]round|liber-primus[/\\](src|benchmark|analysis|LEDGER)|LEDGER\.json"
                        r"|challenges[/\\]|\bround\d\d\b", re.I)


# ------------------------------------------------------------------ shared helpers
def qscore(plain):
    return Q.score_norm("".join(gp.IDX_TO_TRANS[i] for i in plain))


def pages57():
    return [list(map(int, gp.runes_to_indices(s))) for s in C.canon_segments()]


def _pick(rng, seq):
    return seq[rng.randrange(len(seq))]


def seed_digest(seed):
    return hashlib.sha256(str(seed).encode()).hexdigest()[:16]


def _load_py(path, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _funcs_from_script(path, ns, names=None):
    """Execute only the top-level `def`s (and the one-line FUNCS table) of a script that runs a sweep on import.
    This is OUR committed code, verbatim; nothing is re-typed."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    keep = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and (names is None or node.name in names):
            keep.append(node)
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "FUNCS" for t in node.targets):
            keep.append(node)
    mod = ast.Module(body=keep, type_ignores=[])
    exec(compile(mod, path, "exec"), ns)  # noqa: S102
    return ns


# ------------------------------------------------------------------ targets
class Target:
    row_id = ""
    n_keys_max = None            # size of the key space if small

    def draw(self, rng, n, pages):
        raise NotImplementedError

    def ours(self, keys, pages):
        raise NotImplementedError

    def spec_path(self):
        return os.path.join(SPEC_DIR, self.row_id + ".md")


class N1(Target):
    row_id = "R11-N1-NUMBER-CHANNEL"
    n_keys_max = 48

    def draw(self, rng, n, pages):
        space = [dict(mode=m, source=s, f=f, sign=g, dir=d)
                 for m in ("continuous", "reset") for s in ("pt", "ct") for f in ("mod29", "totient", "digitsum")
                 for g in (1, -1) for d in ("fwd", "rev")]
        rng.shuffle(space)
        return space[:min(n, len(space))]

    def ours(self, keys, pages):
        sys.path.insert(0, os.path.join(LP, "analysis", "round11"))
        import lib_numchannel as nc
        ns = {"nc": nc, "N": nc.N, "PRIMES": nc.PRIMES}
        _funcs_from_script(os.path.join(LP, "analysis", "round11", "N1", "n1.py"), ns)
        segs = pages[:55]
        out = []
        for k in keys:
            rev = k["dir"] == "rev"
            if k["mode"] == "continuous":
                u = [x for s in segs for x in s]
                _, dec = ns["score_decode"](u[::-1] if rev else u, k["source"], k["f"], k["sign"])
            else:
                dec = []
                for s in segs:
                    _, d = ns["score_decode"](s[::-1] if rev else s, k["source"], k["f"], k["sign"])
                    dec.extend(d)
            out.append({"plain_idx": [int(x) for x in dec], "score": qscore(dec)})
        return out


class N5(Target):
    row_id = "R11-N5-NUMBER-CHANNEL"
    GENS = ("phi_phi_prime", "lambda_prime", "phi_runsum", "phiphi_runsum", "lambda_runsum", "phi_primeindex",
            "phi_phi_prime_RI", "phi_runsum_RI")
    PREFIX = 1500

    def draw(self, rng, n, pages):
        return [dict(gen=_pick(rng, self.GENS), sign=_pick(rng, (1, -1)), offset=rng.randrange(N)) for _ in range(n)]

    def ours(self, keys, pages):
        sys.path.insert(0, os.path.join(LP, "analysis", "round11", "N5"))
        n5 = _load_py(os.path.join(LP, "analysis", "round11", "N5", "n5.py"), "c19_n5")
        c = [x for s in pages[:55] for x in s][:self.PREFIX]
        cache, out = {}, []
        for k in keys:
            ck = k["gen"]
            if ck not in cache:
                cache[ck] = n5.GENERATORS[ck](c)
            ks = cache[ck]
            dec = [(c[i] + k["sign"] * (ks[i] + k["offset"])) % N for i in range(len(c))]
            out.append({"plain_idx": dec, "score": qscore(dec)})
        return out


class R26(Target):
    row_id = "R26-C-SEMANTIC-SEED-ZOO"
    GENS = ("prime", "totient", "prime_totient")

    def draw(self, rng, n, pages):
        return [dict(gen=_pick(rng, self.GENS), start=rng.randrange(20000), sign=_pick(rng, (1, -1)))
                for _ in range(n)]

    def ours(self, keys, pages):
        c = [x for s in pages[:55] for x in s][:240]
        out = []
        for k in keys:
            if k["gen"] == "prime":
                ks = CI.prime_stream(240, start=k["start"])
            elif k["gen"] == "prime_totient":
                ks = CI.prime_totient_stream(240, start=k["start"])
            else:
                ks = CI.totient_stream(240, start=2 + k["start"])
            dec = [(c[i] + k["sign"] * ks[i]) % N for i in range(240)]
            out.append({"plain_idx": dec, "score": qscore(dec)})
        return out


class W2C6(Target):
    row_id = "R44-W2C6-P49-CLASSICAL"

    def draw(self, rng, n, pages):
        keys = []
        for _ in range(n):
            k = rng.randrange(1, 4)
            keys.append(dict(dir=_pick(rng, ("fwd", "rev")), a=_pick(rng, (1, 28)),
                             s=[rng.randrange(N) for _ in range(k)]))
        return keys

    def ours(self, keys, pages):
        import numpy as np
        sys.path.insert(0, os.path.join(LP, "analysis", "round44", "W2-C6-short-pages"))
        glue = _load_py(os.path.join(LP, "analysis", "round44", "W2-C6-short-pages", "glue.py"), "c19_glue")
        x = np.asarray(pages[49], dtype=np.int64)
        assert len(x) == 66
        want = {}
        for i, k in enumerate(keys):
            want.setdefault((k["dir"], k["a"], len(k["s"])), []).append(i)
        res = [None] * len(keys)
        for meta, dec in glue.attack_candidates(x, glue.en_unigram_logq()):
            tag = (meta["dir"], meta["a"], meta["k"])
            if tag not in want:
                continue
            kk = np.asarray(meta["keys"])
            for i in want[tag]:
                hit = np.where((kk == np.asarray(keys[i]["s"])).all(axis=1))[0]
                assert len(hit) == 1, "key not found in our exhaustive grid"
                p = [int(v) for v in dec[hit[0]]]
                res[i] = {"plain_idx": p, "score": qscore(p)}
            del want[tag]
            if not want:
                break
        return res


class _C2lib:
    mod = None

    @classmethod
    def get(cls):
        if cls.mod is None:
            d = os.path.join(LP, "analysis", "round44", "W2-C2-page-pairs")
            sys.path.insert(0, d)
            cls.mod = _load_py(os.path.join(d, "c2lib.py"), "c19_c2lib")
        return cls.mod


class Pairs(Target):
    row_id = "R44-W2C2-PAGE-PAIRS"

    def draw(self, rng, n, pages):
        keys = []
        while len(keys) < n:
            i, j = rng.randrange(55), rng.randrange(55)
            if i == j:
                continue
            hi = len(pages[i]) - 60
            if hi < 0:
                continue
            o = rng.randrange(0, min(hi, 300) + 1)
            keys.append(dict(key_page=i, ct_page=j, dir=_pick(rng, ("fwd", "rev")),
                             rel=_pick(rng, ("sub", "add", "negadd")), shift=_pick(rng, (0, 1, 28)), off=o))
        return keys

    def ours(self, keys, pages):
        import numpy as np
        c2 = _C2lib.get()
        out = []
        for k in keys:
            K = np.asarray(pages[k["key_page"]], dtype=np.int64)
            if k["dir"] == "rev":
                K = K[::-1].copy()
            ct = np.asarray(pages[k["ct_page"]], dtype=np.int64)
            L = min(len(ct), len(K) - k["off"])
            ej, ei = c2.RELS[k["rel"]]
            X = c2.decode_block(ct, K, [k["off"]], ej, ei, k["shift"], L)
            p = [int(v) for v in X[0]]
            out.append({"plain_idx": p, "score": qscore(p)})
        return out


class Canon(Target):
    row_id = "R44-W2C2-CANON-AS-KEY"

    def draw(self, rng, n, pages):
        keys = []
        for _ in range(n):
            j = rng.randrange(55)
            keys.append(dict(ct_page=j, rel=_pick(rng, ("sub", "add", "negadd")), shift=_pick(rng, (0, 1, 28)),
                             off=rng.randrange(0, 13136 - len(pages[j]) + 1)))
        return keys

    def ours(self, keys, pages):
        import numpy as np
        c2 = _C2lib.get()
        canon = np.asarray([x for s in pages for x in s], dtype=np.int64)
        assert len(canon) == 13136
        out = []
        for k in keys:
            ct = np.asarray(pages[k["ct_page"]], dtype=np.int64)
            ej, ei = c2.RELS[k["rel"]]
            X = c2.decode_block(ct, canon, [k["off"]], ej, ei, k["shift"], len(ct))
            p = [int(v) for v in X[0]]
            out.append({"plain_idx": p, "score": qscore(p)})
        return out


TARGETS = {t.row_id: t for t in (N1(), N5(), R26(), W2C6(), Pairs(), Canon())}


# ------------------------------------------------------------------ source scan
def scan_source(path):
    """Return a list of reasons to refuse the submission (empty = ok)."""
    src = open(path, encoding="utf-8").read()
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [f"syntax error: {e}"]
    why = []
    docstrings = {id(n.body[0].value) for n in ast.walk(tree)
                  if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                  and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = [node.module or ""] if node.level == 0 else ["<relative import>"]
        else:
            mods = []
        for m in mods:
            top = m.split(".")[0]
            if top in DENIED_MODULES or top not in ALLOWED_TOP:
                why.append(f"line {node.lineno}: import of '{m}' is not allowed "
                           "(standard library minus importlib/subprocess/ctypes, numpy, scipy, sympy, numba, gmpy2 only)")
        if isinstance(node, ast.Name) and node.id in DENIED_NAMES:
            why.append(f"line {node.lineno}: use of '{node.id}' is not allowed")
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "sys"
                and node.attr in ("path", "modules")):
            why.append(f"line {node.lineno}: sys.{node.attr} is not allowed")
        if (isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings
                and DENIED_STR.search(node.value)):
            why.append(f"line {node.lineno}: string refers to repo code or the ledger: {node.value[:60]!r}")
    return why


# ------------------------------------------------------------------ compare
def compare(key, ours, theirs):
    """None if they agree, else a dict describing the disagreement."""
    a, b = ours["plain_idx"], theirs["plain_idx"]
    diffs = []
    if len(a) != len(b):
        diffs.append(f"length {len(a)} vs {len(b)}")
    bad = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
    if bad:
        diffs.append(f"{len(bad)} of {min(len(a), len(b))} runes differ; first at position {bad[0]}")
    if abs(ours["score"] - theirs["score"]) > SCORE_TOL:
        diffs.append(f"score {ours['score']:.9f} vs {theirs['score']:.9f}")
    if not diffs:
        return None
    return dict(key=key, why="; ".join(diffs), ours=a, theirs=b, ours_score=ours["score"], theirs_score=theirs["score"])


def run_target(sb, tgt, keys, ours, pages, batch=8, quiet=False):
    """Run the submission on `keys`, compare with `ours`. Returns a result dict."""
    batches = [list(range(i, min(i + batch, len(keys)))) for i in range(0, len(keys), batch)]
    t0 = time.time()
    got = sb.map([(tgt.row_id, [keys[i] for i in b], pages) for b in batches],
                 on_error=lambda i, e: {"__err": str(e)})
    res = dict(row_id=tgt.row_id, n=len(keys), agree=0, disagreements=[], skipped=False, error=None)
    for b, g in zip(batches, got):
        if isinstance(g, dict) and "__err" in g:
            if "NotImplementedError" in g["__err"]:
                res["skipped"] = True
                return res
            res["error"] = g["__err"][:400]
            return res
        if len(g) != len(b):
            res["error"] = f"returned {len(g)} entries for {len(b)} keys"
            return res
        for i, theirs in zip(b, g):
            d = compare(keys[i], ours[i], theirs)
            if d is None:
                res["agree"] += 1
            else:
                res["disagreements"].append(d)
    res["rate"] = res["agree"] / max(1, res["n"])
    res["seconds"] = round(time.time() - t0, 1)
    return res


def short(v, n=24):
    s = ", ".join(map(str, v[:n]))
    return f"[{s}{', ...' if len(v) > n else ''}] (len {len(v)})"


def report(results, as_json=None):
    ran = [r for r in results if not r["skipped"] and not r["error"]]
    print("\ntarget                              keys  agree   rate     verdict")
    for r in results:
        if r["skipped"]:
            print(f"{r['row_id']:<34}  -     -       -        skipped (NotImplementedError)")
        elif r["error"]:
            print(f"{r['row_id']:<34}  {r['n']:<4}  -       -        ERROR: {r['error'][:60]}")
        else:
            ok = r["rate"] >= AGREE_BAR and not r["disagreements"]
            print(f"{r['row_id']:<34}  {r['n']:<4}  {r['agree']:<5}  {r['rate']:.4f}   "
                  f"{'agrees' if ok else 'DISAGREES'}")
    for r in ran:
        for d in r["disagreements"]:
            print(f"\nDISAGREEMENT  {r['row_id']}")
            print(f"  key        {json.dumps(d['key'])}")
            print(f"  why        {d['why']}")
            print(f"  ours       {short(d['ours'])}  score {d['ours_score']:.9f}")
            print(f"  yours      {short(d['theirs'])}  score {d['theirs_score']:.9f}")
    if as_json:
        json.dump(results, open(as_json, "w"), indent=1)
        print(f"\nwrote {as_json}")


def verdict(results):
    ran = [r for r in results if not r["skipped"] and not r["error"]]
    n_dis = sum(len(r["disagreements"]) for r in ran)
    credited = [r for r in ran if r["rate"] >= AGREE_BAR and not r["disagreements"]]
    if any(r["error"] for r in results):
        print("\nFAILED: a target crashed or returned the wrong shape (see ERROR above).")
        return 1
    if n_dis:
        print(f"\nDISAGREEMENT - submit for adjudication  ({n_dis} disagreeing key(s) on "
              f"{sum(1 for r in ran if r['disagreements'])} target(s)).")
        print("Check the spec first: a disagreement that is yours is not a finding. If the spec is what you "
              "implemented, it is ours or the spec's, and either is worth a ledger row.")
        return 2
    if len(credited) >= 2:
        print(f"\nINDEPENDENTLY REPRODUCED on {len(credited)} targets: " + ", ".join(r["row_id"] for r in credited))
        print("Not credited until it is re-run at a sealed maintainer seed and the source is reviewed.")
        return 0
    print(f"\nNot done: {len(credited)} target(s) agree; the finish line is 2 (CHALLENGES.md, C19).")
    return 1


# ------------------------------------------------------------------ one full run
def draw_all(rows, seed, n_keys, pages):
    drawn = {}
    for rid in rows:
        rng = random.Random(f"c19:{seed}:{rid}")
        drawn[rid] = TARGETS[rid].draw(rng, n_keys, pages)
    return drawn


def evaluate(path, rows, seed, n_keys, timeout, pages):
    drawn = draw_all(rows, seed, n_keys, pages)
    results = []
    with Sandbox(path, "run", "c19", timeout=timeout) as sb:
        for rid in rows:
            tgt, keys = TARGETS[rid], drawn[rid]
            t0 = time.time()
            ours = tgt.ours(keys, pages)
            print(f"  {rid}: our code done on {len(keys)} keys ({time.time() - t0:.1f}s); running yours ...",
                  flush=True)
            results.append(run_target(sb, tgt, keys, ours, pages))
    return results


# ------------------------------------------------------------------ self-test
MUTATIONS = {
    # row: (exact text in the reference, replacement): one deliberate off-by-one each
    "R11-N1-NUMBER-CHANNEL": ("run += PV[p] if source == \"pt\" else PV[c]",
                              "run += PV[(p + 1) % M] if source == \"pt\" else PV[c]"),
    "R11-N5-NUMBER-CHANNEL": ("pr = primes_upto_count(n + 5)[:n]", "pr = primes_upto_count(n + 6)[1:n + 1]"),
    "R26-C-SEMANTIC-SEED-ZOO": ("ks = [phi(2 + st + i) % M for i in range(240)]",
                                "ks = [phi(3 + st + i) % M for i in range(240)]"),
    "R44-W2C6-P49-CLASSICAL": ("s[i % len(s)]", "s[(i + 1) % len(s)]"),
    "R44-W2C2-PAGE-PAIRS": ("ei * K[o + t] + key[\"shift\"]", "ei * K[(o + t + 1) % len(K)] + key[\"shift\"]"),
    "R44-W2C2-CANON-AS-KEY": ("ei * canon[o + t] + key[\"shift\"]", "ei * canon[o + t] + key[\"shift\"] + 1"),
}


def self_test(seed, timeout):
    pages = pages57()
    assert len(pages) == 57 and sum(len(p) for p in pages[:55]) == 12956
    rows = list(TARGETS)
    print(f"C19 self-test   seed={seed} (sha256[:16] {seed_digest(seed)})")
    print("\n1. refusal scan: a submission that imports repo code must be refused")
    bad = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8")
    bad.write("import sys\nfrom lp import ciphers\nimport importlib\nx = open('liber-primus/analysis/round11/N1/n1.py')\n"
              "def run(*a): return []\n")
    bad.close()
    why = scan_source(bad.name)
    os.unlink(bad.name)
    print("   " + "\n   ".join(why))
    assert len(why) >= 3, "scan failed to refuse repo imports"
    assert not scan_source(REFERENCE), scan_source(REFERENCE)
    print("   reference source passes the scan")

    print("\n2. the reference implementation (written from the specs alone) must agree on every target")
    res = evaluate(REFERENCE, rows, seed, 12, timeout, pages)
    report(res)
    ok_ref = all((not r["skipped"]) and not r["error"] and not r["disagreements"] and r["rate"] >= AGREE_BAR
                 for r in res)

    print("\n3. each deliberate off-by-one must be caught on its own target")
    src = open(REFERENCE, encoding="utf-8").read()
    caught = {}
    for rid, (old, new) in MUTATIONS.items():
        assert src.count(old) == 1, f"mutation text for {rid} not unique in the reference: {src.count(old)}"
        tmp = tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8")
        tmp.write(src.replace(old, new))
        tmp.close()
        try:
            r = evaluate(tmp.name, [rid], seed, 16, timeout, pages)[0]
        finally:
            os.unlink(tmp.name)
        assert not r["error"] and not r["skipped"], r
        caught[rid] = bool(r["disagreements"])
        nd = len(r["disagreements"])
        print(f"   {rid:<34} mutated: {nd}/{r['n']} keys disagree -> {'CAUGHT' if caught[rid] else 'MISSED'}")
    ok_mut = all(caught.values())
    print("\nself-test:", "PASS" if ok_ref and ok_mut else "FAIL",
          f"(reference agrees on {sum(1 for r in res if not r['disagreements'])}/{len(res)} targets; "
          f"{sum(caught.values())}/{len(caught)} mutations caught)")
    return 0 if ok_ref and ok_mut else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("submission", nargs="?", help=".py defining run(row_id, keys, ciphertext)")
    ap.add_argument("--targets", help="comma-separated row ids (default: all)")
    ap.add_argument("--keys", type=int, default=64, help="keys per target (scored run: 64)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--timeout", type=float, default=600.0, help="seconds per batch of 8 keys")
    ap.add_argument("--list", action="store_true", help="list the targets and their specs")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", help="write the full result (every disagreement) here")
    a = ap.parse_args()

    if a.list:
        for rid, t in TARGETS.items():
            print(f"{rid:<30} {os.path.relpath(t.spec_path(), C.ROOT)}")
        print(f"{'(shared definitions)':<30} {os.path.relpath(os.path.join(SPEC_DIR, '_COMMON.md'), C.ROOT)}")
        return 0
    seed = int.from_bytes(os.urandom(8), "big") if a.seed is None else a.seed
    if a.self_test:
        return self_test(seed, a.timeout)
    if not a.submission or not os.path.exists(a.submission):
        ap.error("give a submission .py (or --self-test / --list)")
    rows = list(TARGETS)
    if a.targets:
        rows = [r.strip() for r in a.targets.split(",")]
        unknown = [r for r in rows if r not in TARGETS]
        if unknown:
            print("unknown target(s):", ", ".join(unknown), "(see --list)")
            return 1
    print(f"C19 second implementation   seed={seed} (sha256[:16] {seed_digest(seed)})   keys/target={a.keys}")
    why = scan_source(a.submission)
    if why:
        print("REFUSED: your source breaks the independence rules:")
        for w in why:
            print("  " + w)
        return 1
    pages = pages57()
    try:
        results = evaluate(a.submission, rows, seed, a.keys, a.timeout, pages)
    except SubmissionError as e:
        print("FAILED to run your file:", e)
        return 1
    report(results, a.json)
    return verdict(results)


if __name__ == "__main__":
    sys.exit(main())
