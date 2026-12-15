"""C24 checker: recover a PRNG past its seed space (CHALLENGES.md, C24).

    python challenges/c24_prng_state.py --tier 3 --state my_state.json          # a sealed tier
    python challenges/c24_prng_state.py --dev-tier 3 --seed 11 --write DIR      # unsealed practice tier + its answer
    python challenges/c24_prng_state.py --dev-tier 3 --seed 11 --state s.json   # check a state on that dev tier
    python challenges/c24_prng_state.py --self-test                             # ports vs real runtimes, gate
    ... --json                                                                  # machine-readable result

You submit a generator STATE, not a plaintext. The checker regenerates the keystream from it (challenges/c24/
generators.py, byte-exact against the real JDK, glibc and Python 2.7 in challenges/c24/vectors.json), deciphers
the tier EXACTLY (no language model, no beam: c24/tierlib.py exact_decipher enumerates every key-skip pattern
consistent with the cipher and keeps the one whose 100-rune blocks hash to the committed block hashes), and
compares the plaintext hash with challenges/c24/COMMITMENTS.json.

State JSON, one object (integers may be JSON numbers or "0x.." strings; "discard" is optional, default 0, at most
2^20 generator outputs thrown away before the keystream starts):

  tiers 1, 2   {"generator": "java.util.Random", "state48": <0 .. 2^48-1>}
               the private field Random.seed BEFORE the first nextInt(29), or "seed": <long> = the constructor
               argument (state48 = (seed ^ 0x5DEECE66D) mod 2^48)
  tier 3       {"generator": "glibc.random", "words31": [31 x uint32], "discard": d}
               int32 words 1..31 of the 128-byte TYPE_3 buffer with rptr = word 1, fptr = word 4 (the layout after
               initstate(.., 128) or setstate(buf) with header word 3), or "seed": <uint32> for srandom(seed)
  tier 4       {"generator": "python2.7.random", "mt": [624 x uint32], "pos": <0..624>, "discard": d}
               = random.getstate()[1] in Python 2.7 just before the first random.choice, or "seed": <int>

Any state whose keystream deciphers the tier counts: the gate is the plaintext, and two states that give the
same key symbols over the tier are the same answer.

Exit 0 = the state deciphers the whole tier and the plaintext hash matches. Exit 1 = it does not (the output says
how many leading 100-rune blocks it deciphered). Exit 3 = the state file is malformed (the message says why).
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C24 = os.path.join(HERE, "c24")
sys.path.insert(0, C24)
import generators as G  # noqa: E402
import tierlib as T  # noqa: E402

COMMIT = os.path.join(C24, "COMMITMENTS.json")
VECTORS = os.path.join(C24, "vectors.json")


# ---------------------------------------------------------------- the gate
def check_state(st_raw, cipher, commit, generator):
    """Returns a result dict. Raises T.SchemaError on a malformed state."""
    st = T.validate_state(st_raw, generator)
    K = T.keystream(st, T.key_budget(len(cipher)))
    P, nb, paths = T.exact_decipher(cipher, K, commit["block_hashes"])
    full = P is not None and T.sha(T.serialize(P)) == commit["plaintext_sha256"]
    return {"generator": generator, "printed_runes": len(cipher), "blocks_total": len(commit["block_hashes"]),
            "blocks_deciphered": nb, "skip_paths_enumerated": paths, "full_match": bool(full),
            "plaintext_sha256": T.sha(T.serialize(P)) if P is not None else None,
            "plaintext_head": T.latin(P[:120]) if full else None}


def report(res, as_json, label):
    if as_json:
        print(json.dumps(dict(res, tier=label), indent=1))
        return
    print(f"{label}: {res['generator']}, {res['printed_runes']} runes, "
          f"{res['blocks_deciphered']}/{res['blocks_total']} blocks deciphered exactly")
    if res["full_match"]:
        print(f"FULL MATCH: plaintext sha256 {res['plaintext_sha256']}")
        print(f"  {res['plaintext_head']}...")
    elif res["blocks_deciphered"]:
        print("no full match: the keystream is right for the leading blocks only (wrong discard, a port bug, or a "
              "state that agrees with the secret one only for a while)")
    else:
        print("no match: this state's keystream does not decipher block 0")


def load_state(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise T.SchemaError(f"{path} is not valid JSON: {e}") from None


def sealed(tier, state_path, as_json):
    com = json.load(open(COMMIT, encoding="utf-8"))
    tc = com["tiers"][str(tier)]
    path = os.path.join(C24, tc["cipher_file"])
    if T.file_sha(path) != tc["cipher_file_sha256"]:
        print(f"WARNING: {tc['cipher_file']} does not match its committed sha256 (re-download it)")
    cipher = T.runes_of(open(path, encoding="utf-8").read())
    res = check_state(load_state(state_path), cipher, tc, tc["generator"])
    report(res, as_json, f"tier {tier}")
    return 0 if res["full_match"] else 1


# ---------------------------------------------------------------- dev tiers
def write_dev(rec, out):
    os.makedirs(out, exist_ok=True)
    t = rec["tier"]
    open(os.path.join(out, f"dev_tier{t}.txt"), "w", encoding="utf-8").write(rec["text"])
    json.dump(rec["state"], open(os.path.join(out, "answer_state.json"), "w"))
    open(os.path.join(out, "answer_plaintext.txt"), "w").write(T.latin(rec["plaintext"]) + "\n")
    json.dump(dict(T.commitment(rec), cipher_file=f"dev_tier{t}.txt"),
              open(os.path.join(out, "commitments.json"), "w"), indent=1)
    if "crib" in rec:
        json.dump(dict(rec["crib"], latin=T.latin(rec["crib"]["plaintext"])),
                  open(os.path.join(out, f"dev_tier{t}_crib.json"), "w"), indent=1)
    json.dump({"skips": rec["skips"], "doublets": rec["doublets"], "keys_used": rec["keys_used"],
               "filter_seed": rec["filter_seed"]}, open(os.path.join(out, "answer_construction.json"), "w"), indent=1)


def dev(tier, seed, state_path, write, as_json):
    rec = T.dev_tier(tier, seed)
    if write:
        write_dev(rec, write)
        print(f"dev tier {tier}, seed {seed}: {len(rec['cipher'])} runes, {rec['skips']} key skips, "
              f"{rec['doublets']} printed doublets; files in {write} (answer_state.json is the answer)")
    st = load_state(state_path) if state_path else rec["state"]
    res = check_state(st, rec["cipher"], T.commitment(rec), rec["generator"])
    report(res, as_json, f"dev tier {tier} seed {seed}" + ("" if state_path else " (its own answer)"))
    return 0 if res["full_match"] else 1


# ---------------------------------------------------------------- self-test
def self_test():
    ok = True

    def check(name, cond):
        nonlocal ok
        print(f"  {'ok  ' if cond else 'FAIL'} {name}")
        ok &= bool(cond)

    v = json.load(open(VECTORS))
    n = v["n"]
    print("ports vs the real runtimes (" + "; ".join(sum(v["runtimes"].values(), [])) + ")")
    for c in v["java"]:
        got = G.java_keystream(n, seed=c["seed"], discard=c["discard"])
        check(f"java Random({c['seed']}) discard {c['discard']}: {n} x nextInt(29)" +
              (f"  [{c['note']}]" if "note" in c else ""), got == c["nextInt29"])
    rej = [c for c in v["java"] if "note" in c][0]
    r = G.JavaRandom(seed=rej["seed"])
    check("the rejection vector really rejects (first next(31) >= 2^31 - 8)", r.next(31) >= (1 << 31) - 8)
    for c in v["glibc"]:
        kw = {"words31": c["words31"]} if "words31" in c else {"seed": c["seed"]}
        got = G.glibc_raw(n, discard=c["discard"], **kw)
        check(f"glibc {'setstate(31 words)' if 'words31' in c else 'srandom(%d)' % c['seed']} discard "
              f"{c['discard']}: {n} x random()", got == c["random"])
    for c in v.get("python2.7", []):
        kw = {"mt": c["mt"], "pos": c["pos"]} if "mt" in c else {"seed": c["seed"]}
        got = G.py27_keystream(n, discard=c["discard"], **kw)
        m = G.MT19937(**kw)
        for _ in range(c["discard"]):
            m.random()
        fl = [repr(m.random()) for _ in range(8)]
        check(f"python2.7 {'setstate(mt, pos=%d)' % c['pos'] if 'mt' in c else 'seed(%d)' % c['seed']} discard "
              f"{c['discard']}: {n} x choice(29), 8 x repr(random())", got == c["choice"] and fl == c["random_repr"])
    if "python2.7" not in v:
        check("python2.7 vectors present", False)

    print("gate on dev tiers (seed 7)")
    for tier in (1, 3, 4):
        rec = T.dev_tier(tier, 7)
        com = T.commitment(rec)
        res = check_state(rec["state"], rec["cipher"], com, rec["generator"])
        check(f"tier {tier}: true state deciphers {res['blocks_deciphered']}/{res['blocks_total']} blocks, hash match",
              res["full_match"])
        st = json.loads(json.dumps(rec["state"]))
        if "state48" in st:
            st["state48"] ^= 1
            what = "state48 bit 0"
        elif "words31" in st:
            st["words31"][17] ^= 1 << 9
            what = "words31[17] bit 9"
        else:
            st["mt"][0] ^= 1 << 31
            what = "mt[0] bit 31"
        res = check_state(st, rec["cipher"], com, rec["generator"])
        check(f"tier {tier}: one bit flipped ({what}) fails ({res['blocks_deciphered']} blocks)", not res["full_match"])
        st = json.loads(json.dumps(rec["state"]))
        st["discard"] = 1
        res = check_state(st, rec["cipher"], com, rec["generator"])
        check(f"tier {tier}: right state, discard off by one fails", not res["full_match"])
        if tier == 1:
            alt = {"generator": "java.util.Random", "seed": rec["state"]["state48"] ^ G.J_MULT}
            check("tier 1: the same state given as a constructor seed passes",
                  check_state(alt, rec["cipher"], com, rec["generator"])["full_match"])
        if tier == 3:
            # a discard is absorbed into the state: (state, discard 37) == (state 37 outputs later, discard 0)
            g = G.GlibcRandom(words31=rec["state"]["words31"])
            for _ in range(37):
                g.random()
            later = {"generator": "glibc.random", "words31": g.buffer_words(), "discard": 0}
            k1 = T.keystream(dict(rec["state"], discard=37), 500)
            check("glibc: (state, discard 37) and (state after 37 outputs, discard 0) give the same keystream",
                  k1 == T.keystream(later, 500))

    print("schema errors are reported, not crashed on")
    bad = [({"generator": "java.util.Random"}, "exactly one of state48, seed"),
           ({"generator": "java.util.Random", "state48": 1 << 48}, "outside"),
           ({"generator": "glibc.random", "words31": [1] * 30}, "exactly 31 words"),
           ({"generator": "glibc.random", "words31": [1] * 30 + [-1]}, "outside"),
           ({"generator": "python2.7.random", "mt": [1] * 624}, "needs pos"),
           ({"generator": "python2.7.random", "mt": [0] * 624, "pos": 624}, "degenerate"),
           ({"generator": "mersenne"}, "not one of"),
           ({"generator": "java.util.Random", "state48": 5, "discard": -1}, "outside"),
           ({"generator": "java.util.Random", "state48": "zz"}, "not an integer"),
           ({"generator": "java.util.Random", "state48": 5, "words31": []}, "unknown field"),
           ([1, 2, 3], "one JSON object")]
    for st, frag in bad:
        try:
            T.validate_state(st)
            check(f"rejects {json.dumps(st)[:60]}", False)
        except T.SchemaError as e:
            check(f"rejects {json.dumps(st)[:50]:50s} -> '{e}'", frag in str(e))
    try:
        T.validate_state({"generator": "glibc.random", "seed": 1}, "java.util.Random")
        check("wrong generator for the tier is rejected", False)
    except T.SchemaError as e:
        check(f"wrong generator for the tier -> '{e}'", "this tier uses" in str(e))

    print("calibration: false-win rate of the gate")
    rec = T.dev_tier(3, 7)
    com = T.commitment(rec)
    rr = random.Random(99)
    wins = sum(check_state({"generator": "glibc.random", "words31": [rr.getrandbits(32) for _ in range(31)]},
                           rec["cipher"], com, rec["generator"])["blocks_deciphered"] > 0 for _ in range(200))
    check(f"200 random glibc states: {wins} decipher even block 0 (a block match is a SHA-256 hit, 2^-256)",
          wins == 0)

    if os.path.exists(COMMIT):
        print("published tier files vs COMMITMENTS.json")
        com = json.load(open(COMMIT))
        for t, tc in sorted(com["tiers"].items()):
            p = os.path.join(C24, tc["cipher_file"])
            cipher = T.runes_of(open(p, encoding="utf-8").read()) if os.path.exists(p) else []
            check(f"tier {t}: file sha256 and {tc['printed_runes']} runes match; {len(tc['block_hashes'])} ordered "
                  f"block hashes", T.file_sha(p) == tc["cipher_file_sha256"] and len(cipher) == tc["printed_runes"]
                  and len(tc["block_hashes"]) == -(-tc["printed_runes"] // T.BLOCK))
        for name, h in com.get("public_files_sha256", {}).items():
            check(f"{name} unchanged since sealing", T.file_sha(os.path.join(HERE, name)) == h)
        if os.path.exists(os.path.join(C24, "tier1_crib.json")):
            cr = json.load(open(os.path.join(C24, "tier1_crib.json")))
            check("tier 1 crib: 60 runes at a stated cipher position",
                  len(cr["plaintext"]) == 60 and 0 <= cr["cipher_pos"] <= com["tiers"]["1"]["printed_runes"] - 60)
    else:
        print("  (no challenges/c24/COMMITMENTS.json yet: tier-file checks skipped)")
    print("SELF-TEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tier", type=int, choices=(1, 2, 3, 4))
    ap.add_argument("--state", help="state JSON (schema in the module docstring)")
    ap.add_argument("--dev-tier", type=int, choices=(1, 2, 3, 4))
    ap.add_argument("--seed", type=int, default=None, help="dev-tier seed")
    ap.add_argument("--write", help="with --dev-tier: write the dev tier and its answer to this directory")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        if a.self_test:
            sys.exit(self_test())
        if a.dev_tier:
            seed = a.seed if a.seed is not None else int.from_bytes(os.urandom(4), "big")
            sys.exit(dev(a.dev_tier, seed, a.state, a.write, a.json))
        if not (a.tier and a.state):
            ap.error("need --tier and --state, --dev-tier, or --self-test")
        sys.exit(sealed(a.tier, a.state, a.json))
    except T.SchemaError as e:
        msg = f"state file rejected: {e}"
        print(json.dumps({"error": msg}) if a.json else msg)
        sys.exit(3)


if __name__ == "__main__":
    main()
