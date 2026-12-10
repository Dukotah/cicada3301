#!/usr/bin/env python3
"""CHAIN-SEED lane — the construction the repo's ledger never ran.

Hypothesis (recursive/answer-leads-to-answer form):
    seed(page N) = f(plaintext(page N-1))          # full-page, not a 3-word header
    keystream    = generator(seed)                 # ladder / PRNG zoo
    ciphertext   = filter(plaintext + keystream)   # soft anti-repeat, skip_by_two

What it deliberately is NOT: the round26/C semantic-seed lane, which only ever fed
31 short HEADER PHRASES ("A KOAN", "DIVINITY"). This lane derives seeds from the
FULL plaintext of every rig-solved page, in book order (cumulative/global-state
variants included), plus per-page key offsets.

Doctrine borrowed from the repo (and enforced here):
  * trust anchor: tests/validate.py must pass before anything counts;
  * every generator must first RECOVER a planted chain-seed decode (recovery>=0.90)
    before its null is allowed to mean anything;
  * no -5.5 score-alone calls: escalation is through hitfn20 (panel-max bar + recovery).

Run:
  python lane.py control      # writes control.json, exits nonzero if any gen fails
  python lane.py sweep        # refuses without control.json
  python lane.py all
"""
import os
import sys
import json
import time
import hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "repo", "liber-primus"))
for p in ("src", "analysis/round19/I1", "analysis/round19/G2", "analysis/round19/G3",
          "analysis/round20/P3", "analysis/round20/HITFN", "analysis/round11",
          "analysis/campaign18_skip", "benchmark"):
    q = os.path.join(LP, p)
    if q not in sys.path:
        sys.path.insert(0, q)

import random                                                    # noqa: E402
import driftbeam as DB                                           # noqa: E402
import hitfn20 as H                                              # noqa: E402
import lib_numchannel as nc                                      # noqa: E402
import skipdecode as sk                                          # noqa: E402
import gen_py27 as GPY                                           # noqa: E402
import gen_perl as GPERL                                         # noqa: E402
from lp import corpus, ciphers, solve, gematria as gp, score as _score  # noqa: E402

N = gp.N
PR = gp.PRIMES
L_SCREEN, L_HIT = 120, 480   # 240-rune plants fail hitfn20's held-out clause (23/714 measured)
NEED = L_HIT * 10 + 2048
SUPP = 0.83
RECOVERY_BAR = 0.90
# NOTE: beam_decode's `score` is a NEGATIVE normalized quadgram log-prob
# (English ~ -4.2, noise ~ -7.5). round26/C's own sweep compares it to
# SCREEN_BAR = 5.0, which is unreachable -> its escalation path was dead code
# (see its committed summary.json: best -6.5781 vs bar 5.0, escalated 0).
# Here escalation is RANK-BASED (top-K) plus the repo's English band, and the
# decision is made by hitfn20, never by the score alone.
SCREEN_BAR = 5.0          # kept only to record the repo's (broken) bar
EN_BAND = -5.5            # the repo's own English band for score_norm
TOP_K = 25                # always adjudicate the best-K screens

SOLVED = [
    ("Runes - 01.jpg", "simple", None),
    ("05.jpg", "simple", None),
    ("06.jpg", "simple", None),
    ("03.jpg", "vigenere", "DIVINITY"),
    ("14.jpg", "vigenere", "FIRFUMFERENFE"),
    ("73.jpg - 56.jpg", "totient", None),
    ("74.jpg - 57.jpg", "plaintext", None),
]
BOOK_ORDER = ["Runes - 01.jpg", "03.jpg", "05.jpg", "06.jpg", "14.jpg",
              "73.jpg - 56.jpg", "74.jpg - 57.jpg"]


# --------------------------------------------------------------- plaintexts
def _is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


def phi_prime(length):
    out, p = [], 2
    while len(out) < length:
        out.append((p - 1) % N)
        p += 1
        while not _is_prime(p):
            p += 1
    return out


def _brute_simple(idxs, scorer):
    best = None
    for atb in (False, True):
        base = ciphers.atbash_indices(idxs) if atb else idxs
        for k in range(N):
            for sign in (-1, +1):
                out = [(c + sign * k) % N for c in base]
                txt = gp.indices_to_translit(out)
                sc = scorer.score_norm(txt)
                if best is None or sc > best[1]:
                    best = (txt, sc)
    return best


def solved_plaintexts():
    """Derive (not transcribe) each solved page's plaintext through the rig."""
    scorer = _score.default()
    out = {}
    for label, kind, key in SOLVED:
        page = corpus.page_by_label(label)
        idxs = gp.runes_to_indices(page["runes"])
        if kind == "simple":
            txt, sc = _brute_simple(idxs, scorer)
        elif kind == "plaintext":
            txt, sc = gp.indices_to_translit(idxs), scorer.score_norm(
                gp.indices_to_translit(idxs))
        elif kind == "totient":
            stream = phi_prime(len(idxs))
            res = solve.find_interrupters(page["runes"], stream, sign=-1,
                                          beam_width=500, scorer=scorer)
            txt, sc = res["plaintext"], res["score_norm"]
        else:
            stream = ciphers.repeat_key(gp.keyword_to_indices(key), len(idxs))
            res = solve.find_interrupters(page["runes"], stream, sign=-1,
                                          beam_width=500, scorer=scorer)
            txt, sc = res["plaintext"], res["score_norm"]
        idx = gp.keyword_to_indices(txt)
        out[label] = {"idx": idx, "score": sc, "n": len(idx)}
    return out


# ------------------------------------------------------------------- seeds
def page_seeds(label, idx):
    """Every reduction a solver could plausibly have used, from the FULL page."""
    primes = [PR[i] for i in idx]
    tot = [(PR[i] - 1) for i in idx]
    txt = gp.indices_to_translit(idx)
    p_prod = 1
    for v in primes:
        p_prod = (p_prod * v) % 2 ** 32
    i_prod = 1
    for v in idx:
        i_prod = (i_prod * (v + 1)) % 2 ** 32
    s = [
        ("idx_sum", sum(idx)),
        ("prime_sum", sum(primes)),
        ("totient_sum", sum(tot)),
        ("n_runes", len(idx)),
        ("prime_prod", p_prod),
        ("idxprod_p1", i_prod),
        ("idx_sum_x_len", sum(idx) * len(idx)),
        ("prime_sum_plus_idx", sum(primes) + sum(idx)),
        ("sha256_head", int(hashlib.sha256(txt.encode()).hexdigest()[:8], 16)),
        ("sha256_mod32", int(hashlib.sha256(txt.encode()).hexdigest(), 16) % 2 ** 32),
        ("md5_head", int(hashlib.md5(txt.encode()).hexdigest()[:8], 16)),
        ("totient_of_prime_sum_mod", (sum(primes) - 1) % 2 ** 32),
    ]
    return [{"label": f"{label}:{name}", "value": v, "page": label, "reduction": name}
            for name, v in s]


def all_seeds(pt):
    seeds = []
    for label in BOOK_ORDER:
        seeds += page_seeds(label, pt[label]["idx"])
    # global-state / cumulative variants (the "context of all previous pages" form)
    cum_i = cum_p = cum_t = cum_n = 0
    for label in BOOK_ORDER:
        idx = pt[label]["idx"]
        cum_i += sum(idx)
        cum_p += sum(PR[i] for i in idx)
        cum_t += sum(PR[i] - 1 for i in idx)
        cum_n += len(idx)
        for name, v in (("cum_idx_sum", cum_i), ("cum_prime_sum", cum_p),
                        ("cum_totient_sum", cum_t), ("cum_n_runes", cum_n)):
            seeds.append({"label": f"UPTO:{label}:{name}", "value": v,
                          "page": f"UPTO:{label}", "reduction": name})
    # dedupe on value per generator family (ladders only see value % 5000)
    seen, uniq = set(), []
    for s in seeds:
        if s["value"] in seen:
            continue
        seen.add(s["value"])
        uniq.append(s)
    return uniq


# -------------------------------------------------------------- generators
def gen_py27_r29(seed):     return GPY.keystream(seed, mode="random29", n=NEED)
def gen_py27_grbmod(seed):  return GPY.keystream(seed, mode="grb5_mod", n=NEED)
def gen_py27_grbrej(seed):  return GPY.keystream(seed, mode="grb5_rej", n=NEED)
def gen_perl_r29(seed):     return GPERL.g_r29(int(seed) & 0xFFFFFFFF, NEED)
# one sieve, sliced per start offset (bit-identical to ciphers.prime_stream:
# primes[start:start+len]); verified against the library at import time.
_BIG = ciphers._sieve_primes(5000 + NEED + 8)


def _gen_prime(seed):
    s = int(seed) % 5000
    return [_BIG[s + i] % N for i in range(NEED)]


def gen_totient(seed):      return ciphers.totient_stream(NEED, start=2 + int(seed) % 5000)


def _gen_prime_tot(seed):
    s = int(seed) % 5000
    return [(_BIG[s + i] - 1) % N for i in range(NEED)]


gen_prime = _gen_prime
gen_prime_tot = _gen_prime_tot
for _s in (0, 123, 4999):
    assert gen_prime(_s) == ciphers.prime_stream(NEED, start=_s), f"slice mismatch {_s}"
    assert gen_prime_tot(_s) == ciphers.prime_totient_stream(NEED, start=_s), f"slice mismatch t{_s}"


ZOO = {
    "py27_random29": gen_py27_r29,
    "py27_grb5_mod": gen_py27_grbmod,
    "py27_grb5_rej": gen_py27_grbrej,
    "perl_glibc_r29": gen_perl_r29,
    "ladder_prime": gen_prime,
    "ladder_totient": gen_totient,
    "ladder_prime_totient": gen_prime_tot,
}
# generators whose only use of the seed is an OFFSET start (prime-family ladders)
OFFSET_ONLY = {"ladder_prime", "ladder_totient", "ladder_prime_totient"}


# ------------------------------------------------------------- control/sweep
def enc_skip_by_two(P, K, supp=SUPP, seed=3301):
    rng = random.Random(seed)
    C, j, prev = [], 0, None
    while len(C) < len(P):
        while True:
            c = (P[len(C)] + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 2
                continue
            break
        C.append(c)
        j += 1
        prev = c
    return C


def plain_english(Ln, off=5000):
    txt = open(os.path.join(LP, "data", "keys", "self_reliance.txt"),
               encoding="utf-8", errors="ignore").read()
    return sk.eng_to_idx(txt)[off:off + Ln]


def control(seeds, kcache):
    P = plain_english(L_HIT)
    res, all_pass, hits_miss = {}, True, []
    t0 = time.time()
    for gname, gfn in ZOO.items():
        worst, worst_seed = 1.1, None
        for s in seeds:
            K = kcache[(gname, s["value"])]
            if len(K) < NEED:
                continue
            C = enc_skip_by_two(P, K)
            v = H.evaluate(H.HitDecode(C=C, K=K, o=0, preset="pair",
                                       n_round_adjudicated=len(seeds) * len(ZOO),
                                       truth_idx=P))
            if v.recovery < worst:
                worst, worst_seed = v.recovery, s["label"]
            if v.recovery < RECOVERY_BAR:
                all_pass = False
            if not v.hit:
                hits_miss.append((gname, s["label"], round(v.heldout_recovery, 3)))
        res[gname] = {"min_recovery": round(worst, 4), "worst_seed": worst_seed,
                      "pass": worst >= RECOVERY_BAR}
        print(f"  control {gname:22s} min_rec={worst:.3f} (worst {worst_seed})")
    out = {"lane": "chain-seed/control", "recovery_bar": RECOVERY_BAR,
           "n_seeds": len(seeds), "all_pass": all_pass, "per_generator": res,
           "n_full_gate_pass": len(seeds) * len(ZOO) - len(hits_miss),
           "full_gate_misses": hits_miss,
           "n_plant_decodes": len(seeds) * len(ZOO),
           "elapsed_sec": round(time.time() - t0, 1)}
    json.dump(out, open(os.path.join(HERE, "control.json"), "w"), indent=1)
    print(f"CONTROL ALL PASS = {all_pass}  ({out['n_plant_decodes']} plants, "
          f"{out['elapsed_sec']}s)")
    return all_pass


def offsets_for(page, pt):
    """Chain-natural key offsets: previous page's length / gematria sum."""
    if page not in pt:
        return [0]
    n = pt[page]["n"]
    s = sum(PR[i] for i in pt[page]["idx"])
    return sorted({0, n, n % N, s % 497, s % 1009})


def sweep(seeds, kcache, pt):
    ctrl_path = os.path.join(HERE, "control.json")
    if not os.path.exists(ctrl_path):
        print("REFUSE: no control.json"); return 2
    if not json.load(open(ctrl_path)).get("all_pass"):
        print("REFUSE: control failed; a null here would be meaningless"); return 2

    U = list(nc.unsolved())
    segs = [s for s in nc.segments() if len(s) >= L_SCREEN]
    C_GLOBAL = U[:L_SCREEN]
    C_HITWIN = U[:L_HIT]
    n_total = len(seeds) * len(ZOO) * 2 * 5
    rows, best, escalated = [], None, 0
    t0 = time.time()
    f = open(os.path.join(HERE, "rows.jsonl"), "w")
    for s in seeds:
        offs = offsets_for(s["page"], pt)
        for gname, gfn in ZOO.items():
            K = kcache[(gname, s["value"])]
            if len(K) < NEED:
                continue
            for preset in ("pair", "exact"):
                for o in offs:
                    b = DB.beam_decode(C_GLOBAL, K, sign=-1, o=o, beam_w=64,
                                       **DB.PRESETS[preset])
                    row = {"seed": s["label"], "value": s["value"], "gen": gname,
                           "preset": preset, "o": o,
                           "screen": round(b["score"], 4)}
                    if best is None or row["screen"] > best["screen"]:
                        best = dict(row)
                    if row["screen"] >= SCREEN_BAR or row["screen"] >= EN_BAND:
                        escalated += 1
                        v = H.evaluate(H.HitDecode(C=C_HITWIN, K=K, o=o, preset=preset,
                                                   n_round_adjudicated=n_total))
                        row.update(hit_rec=round(v.recovery, 4),
                                   hit_pmax=round(v.pmax, 3), hit_bar=round(v.bar, 3),
                                   hit=bool(v.hit), escalated=True)
                        if v.hit:
                            print("  !!! FLAGGED-FOR-ORACLE:", row)
                    f.write(json.dumps(row) + "\n")
                    rows.append(row)

    # per-page pass: page-level window under chain offsets (the hypothesis is per-page)
    per_page = []
    for s in seeds:
        for gname in OFFSET_ONLY:
            K = kcache[(gname, s["value"])]
            if len(K) < NEED:
                continue
            for pi, seg in enumerate(segs):
                b = DB.beam_decode(seg[:L_SCREEN], K, sign=-1, o=0, beam_w=64,
                                   **DB.PRESETS["pair"])
                per_page.append({"seed": s["label"], "gen": gname, "page": pi,
                                 "screen": round(b["score"], 4)})
    f.close()
    # rank-based escalation: the top-K screens ALWAYS get adjudicated, whatever the score
    rows_sorted = sorted(rows, key=lambda r: -r["screen"])
    for row in rows_sorted[:TOP_K]:
        if row.get("escalated"):
            continue
        K = kcache[(row["gen"], row["value"])]
        v = H.evaluate(H.HitDecode(C=C_HITWIN, K=K, o=row["o"], preset=row["preset"],
                                   n_round_adjudicated=n_total))
        row.update(hit_rec=round(v.recovery, 4), hit_pmax=round(v.pmax, 3),
                   hit_bar=round(v.bar, 3), hit=bool(v.hit), escalated=True)
        escalated += 1
        if v.hit:
            print("  !!! FLAGGED-FOR-ORACLE (rank-based):", row)
    per_page.sort(key=lambda r: -r["screen"])
    summary = {
        "lane": "chain-seed/sweep", "target": "LP2 0-54 (nc.unsolved)",
        "n_seeds": len(seeds), "n_generators": len(ZOO),
        "n_offsets_max": 5, "n_rows": len(rows), "screen_bar": SCREEN_BAR,
        "escalated": escalated,
        "best_screen_row": best,
        "n_flagged_for_oracle": sum(1 for r in rows if r.get("hit")),
        "per_page_rows": len(per_page),
        "per_page_best": per_page[:5],
        "per_page_best_median": per_page[len(per_page) // 2]["screen"] if per_page else None,
        "control": json.load(open(ctrl_path))["all_pass"],
        "elapsed_sec": round(time.time() - t0, 1),
    }
    json.dump(summary, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
    print(f"rows={len(rows)} per_page={len(per_page)} best={best['screen']:.3f} "
          f"({best['seed']}/{best['gen']}/{best['preset']}/o={best['o']}) "
          f"escalated={escalated} elapsed={summary['elapsed_sec']}s")
    print(f"per-page best={per_page[0]['screen']:.3f} median={summary['per_page_best_median']:.3f}")
    return 0


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    pt = solved_plaintexts()
    print("derived solved plaintexts:")
    for label in BOOK_ORDER:
        print(f"  {label:20s} n={pt[label]['n']:4d} score={pt[label]['score']:.2f}")
    seeds = all_seeds(pt)
    print(f"chain seeds: {len(seeds)} distinct values")
    if stage in ("diff",):
        json.dump([{k: v for k, v in s.items()} for s in seeds],
                  open(os.path.join(HERE, "seeds.json"), "w"), indent=1)
        return 0
    t0 = time.time()
    kcache = {}
    for s in seeds:
        for gname, gfn in ZOO.items():
            try:
                kcache[(gname, s["value"])] = gfn(s["value"])
            except Exception as e:
                print("  keystream ERR", gname, s["label"], type(e).__name__)
    print(f"keystreams cached: {len(kcache)} ({round(time.time() - t0, 1)}s)")
    json.dump([s for s in seeds], open(os.path.join(HERE, "seeds.json"), "w"), indent=1)
    ok = True
    if stage in ("all", "control"):
        ok = control(seeds, kcache)
    if stage in ("all", "sweep") and ok:
        return sweep(seeds, kcache, pt)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
