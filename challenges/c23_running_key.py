"""C23 checker: read a running key you don't have (CHALLENGES.md, C23).

    python challenges/c23_running_key.py --tier B --plaintext my_reading.txt      # sealed tier, hash gate
    python challenges/c23_running_key.py --dev-tier B --seed 7                    # unsealed practice tier -> file
    python challenges/c23_running_key.py --dev-tier B --seed 7 --plaintext r.txt  # score a dev reading locally
    python challenges/c23_running_key.py --dev-tier B --seed 7 --truth outdir     # write the dev truth (it is public)
    python challenges/c23_running_key.py --self-test                              # needs no private file

Five sealed ciphertexts (challenges/c23/tier{A..E}.txt) are running-key ciphers c = p + k (mod 29) in which the
plaintext and the key are two different natural-language texts, neither in this repository:

  A  English / English            no filter (classical running key; the calibration tier)
  B  English / English            keyskip: a would-be doublet makes the encipherer skip the key symbol with
                                  probability EXACT_SUPP (0.807), as skipdecode.encipher_keyskip
  C  English / English            V-DELETE: strict filter (a would-be doublet always skips the key symbol), then
                                  each cipher rune is deleted with probability 0.187 together with its plaintext
                                  and key symbol (c11_alt_constructions.enc_delete)
  D  English / Latin              keyskip as B (resealed 2026-12-20; the first tier D is VOID, kept as
                                  c23/tierD-v1-VOID.txt under COMMITMENTS.json "void_tiers")
  E  English / KJV-register Eng.  keyskip as B, plus null F-interrupters (see INTERRUPTERS below)

Transcription format: Gematria Primus runes, '-' after a word, '.' after a sentence-final word, '/' + newline at a
line end, '%' on its own line between pages. Word and sentence marks are the PLAINTEXT's word boundaries (as on the
solved LP1 pages); the key is read off letters only, so it has no boundaries.

INTERRUPTERS (tier E). As on LP1 (liber-primus/docs/SOLVED-PAGES-AND-INTERRUPTERS.md, "the interrupter rule"):
an interrupter is an extra rune F (ᚠ) printed inside a word; it is NOT enciphered, consumes NO key symbol and
carries NO plaintext. It is not part of the committed plaintext. Each printed rune is preceded by one with
probability 0.02 (so 1-3 per 100 runes), never next to a printed ᚠ (it would print a doublet). Not every ᚠ is
an interrupter: an enciphered rune can also come out as ᚠ.

THE PLAINTEXT (what is hashed) is the rune string that was actually enciphered and printed: the full plaintext
for A, B, D; for C the survivors of the deletion; for E the plaintext without the interrupters. In every tier it
has exactly one rune per enciphered printed rune, so a decoder that outputs one plaintext rune per cipher rune
(skipping interrupters) is already aligned.

Canonical serialization (as C20): rune indices 0-28, two ASCII digits each, concatenated. plaintext_sha256 is
SHA-256 of the whole string. Block b is runes [25b, 25b+25) (the last may be shorter) and its hash is
SHA-256 of the ASCII string  "C23|<tier>|<b>|" + serialization  -- the block index is inside the hash, so a block
only counts at its own position and cannot be credited twice. Real block hashes sit among random decoys in a
sorted set of SLOTS=180 per tier.

Length and the finish line. The plaintext length is NOT secret: it equals the printed rune count for A-D and is
at most the printed count for E. The checker therefore reports matched blocks over ceil(printed/25), which is the
exact real block count for A-D and an upper bound for E (your fraction is then a lower bound). The exact real
block count of each tier is committed as a salted hash (real_blocks_commitment) that the maintainers open when
they verify a claim.

Exit 0 = full plaintext hash matches. 2 = >= 60 % of the blocks match (finish-line candidate: the maintainers then
re-run your code on a freshly sealed tier of the same construction). 3 = at least one block, below 60 %.
1 = nothing matches. Submitting the KEY stream earns nothing: only plaintext blocks are committed.
"""
import argparse
import hashlib
import json
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _heavy as H  # noqa: E402  (sets sys.path for lp / skipdecode)
import c11_alt_constructions as C11  # noqa: E402  (exact _strict and DELTA)
import skipdecode as sk  # noqa: E402
from lp import gematria as gp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
COMMIT = os.path.join(HERE, "c23", "COMMITMENTS.json")
N = 29
BLOCK = 25
SLOTS = 180
FINISH = 0.60
DELTA = C11.DELTA                 # 0.187
SUPP = H.EXACT_SUPP               # 0.807...
IRATE = 0.02                      # interrupter probability per printed rune (tier E)
DROP, SWAP = 0.10, 1.0 / 12       # light edits, as C20
TIERS = {"A": "none", "B": "keyskip", "C": "delete", "D": "keyskip", "E": "keyskip+interrupters"}
DEV_LATIN = "data/keys/armada19/virgil_aeneid_latin.txt"
DEV_KJV = "data/kjv.txt"
_WORD = re.compile(r"[a-z]+(?:'[a-z]+)*")
_SENT = re.compile(r"[a-z]+(?:'[a-z]+)*|[.!?]")


# ------------------------------------------------------------------ text -> runes (one code path for all)
def fold(text):
    """Lower-case plain a-z (accents stripped, þ/ð -> th, æ -> ae, curly apostrophes -> ')."""
    return H.fold_latin(text.replace("’", "'").replace("‘", "'"))


def word_idx(w):
    return sk.eng_to_idx(w.replace("'", ""))


def normalize(text):
    """Runes if the text has any, otherwise Latin letters, to rune indices 0-28. Latin is transliterated one
    word at a time (a TH/EO/NG/OE/AE/IA/EA digraph never straddles a word); punctuation and case are ignored."""
    r = gp.runes_to_indices(text)
    if r:
        return r
    out = []
    for w in _WORD.findall(fold(text)):
        out.extend(word_idx(w))
    return out


def sentences(text):
    """Text -> sentences, each a list of words (folded strings)."""
    out, cur = [], []
    for m in _SENT.finditer(fold(text)):
        g = m.group()
        if g in ".!?":
            if cur:
                out.append(cur)
                cur = []
        elif word_idx(g):
            cur.append(g)
    if cur:
        out.append(cur)
    return out


def light_edit(sents, rng, drop=DROP, swap=SWAP):
    """Drop ~1 word in 10, swap ~1 adjacent pair in 12 (within a sentence), as C20 does."""
    out = []
    for s in sents:
        w = [x for x in s if rng.random() >= drop]
        i = 0
        while i < len(w) - 1:
            if rng.random() < swap:
                w[i], w[i + 1] = w[i + 1], w[i]
                i += 2
            else:
                i += 1
        if w:
            out.append(w)
    return out


def key_stream(sents):
    """Letters-only transliteration of an (edited) key text: word boundaries ignored, as a running key is read."""
    return sk.eng_to_idx("".join(w.replace("'", "") for s in sents for w in s))


# ------------------------------------------------------------------ constructions
def encipher(construction, P_words, K, rng):
    """P_words: sentences of words of plaintext rune indices. K: key rune indices (long enough).
    Returns printed (sentences of words of printed rune indices), plain (committed plaintext), key_aligned (the key
    symbol used for each committed plaintext rune) and the number of interrupters."""
    flat = [x for s in P_words for w in s for x in w]
    if construction == "none":
        cip = [(p + k) % N for p, k in zip(flat, K)]
        assert len(cip) == len(flat), "key too short"
        keep = [True] * len(flat)
        kal = list(K[:len(flat)])
    elif construction.startswith("keyskip"):
        cip, _, used = sk.encipher_keyskip(flat, K, sign=-1, supp=SUPP, seed=rng.getrandbits(32))
        keep = [True] * len(flat)
        kal = [K[j] for j in used]
    elif construction == "delete":
        A = C11._strict(flat, K, N)
        keep = [rng.random() >= DELTA for _ in A]
        kal_all = [(a - p) % N for a, p in zip(A, flat)]
        cip = A
        kal = [k for k, kp in zip(kal_all, keep) if kp]
    else:
        raise ValueError(construction)
    printed, plain, i, n_null, prev = [], [], 0, 0, None
    for s in P_words:
        ps = []
        for w in s:
            pw = []
            for x in w:
                if keep[i]:
                    c = cip[i]
                    if (construction.endswith("interrupters") and prev is not None and prev != 0 and c != 0
                            and rng.random() < IRATE):
                        pw.append(0)
                        n_null += 1
                    pw.append(c)
                    plain.append(x)
                    prev = c
                i += 1
            if pw:
                ps.append(pw)
        if ps:
            printed.append(ps)
    return printed, plain, kal, n_null


def render(printed, rng):
    """LP2 transcription: '-' word mark, '.' sentence mark, '/' line end, '%' page break."""
    lines, cur, n_line, n_page = [], "", 0, 0
    target = rng.randint(28, 42)
    page_target = rng.randint(200, 260)
    for s in printed:
        for wi, w in enumerate(s):
            cur += gp.indices_to_runes(w) + ("." if wi == len(s) - 1 else "-")
            n_line += len(w)
            if n_line >= target:
                lines.append(cur + "/")
                n_page += n_line
                cur, n_line, target = "", 0, rng.randint(28, 42)
                if n_page >= page_target:
                    lines.append("%")
                    n_page, page_target = 0, rng.randint(200, 260)
    if cur:
        lines.append(cur + "/")
    return "\n".join(lines) + "\n"


def build(tier, p_text, k_text, rng, target):
    """One tier from a plaintext text and a key text (both whole documents). target = plaintext runes wanted.
    The sealed tiers and the --dev-tier tiers are both made by this function."""
    construction = TIERS[tier]
    ps = light_edit(sentences(p_text), rng)
    ks = light_edit(sentences(k_text), rng)
    need = int(target / (1 - DELTA)) if construction == "delete" else target
    lens = [sum(len(word_idx(w)) for w in s) for s in ps]
    total = sum(lens)
    assert total > 2 * need, "plaintext source too short"
    a = rng.randrange(len(ps) // 10, len(ps) // 2)
    sel, n = [], 0
    while n < need:
        sel.append(ps[a])
        n += lens[a]
        a += 1
    P_words = [[word_idx(w) for w in s] for s in sel]
    kidx = key_stream(ks)
    klen = int(1.6 * need) + 200
    assert len(kidx) > 2 * klen, "key source too short"
    k0 = rng.randrange(len(kidx) // 10, len(kidx) - klen - 1)
    K = kidx[k0:k0 + klen]
    printed, plain, kal, n_null = encipher(construction, P_words, K, rng)
    text = render(printed, rng)
    meta = {"tier": tier, "construction": construction, "plain_runes": len(plain),
            "printed_runes": len(gp.runes_to_indices(text)), "interrupters": n_null, "key_offset": k0}
    return text, plain, kal, meta


# ------------------------------------------------------------------ commitments
def sha(s):
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def serialize(idx):
    return "".join(f"{int(i):02d}" for i in idx)


def full_hash(idx):
    return sha(serialize(idx))


def block_hashes(idx, tier):
    return [sha(f"C23|{tier}|{b}|" + serialize(idx[i:i + BLOCK])) for b, i in enumerate(range(0, len(idx), BLOCK))]


def n_blocks(n):
    return math.ceil(n / BLOCK)


def real_blocks_commitment(tier, nb, salt_hex):
    return sha(f"C23|{tier}|real_blocks|{nb}|{salt_hex}")


def make_commit(idx, tier, printed_runes, salt="selftest"):
    """Commitment record for one tier: full hash, positional block hashes padded with decoys to SLOTS, sorted,
    and the salted real-block count. The private generator calls this same function."""
    rr = random.Random(f"decoys|{tier}|{salt}")
    real = block_hashes(idx, tier)
    assert len(real) <= SLOTS
    dec = ["%064x" % rr.getrandbits(256) for _ in range(SLOTS - len(real))]
    salt_hex = hashlib.sha256(f"salt|{tier}|{salt}".encode()).hexdigest()[:32]
    return {"printed_runes": printed_runes, "plaintext_sha256": full_hash(idx),
            "block_hashes_padded": sorted(real + dec),
            "real_blocks_commitment": real_blocks_commitment(tier, len(real), salt_hex)}, salt_hex


def score(idx, tc, tier):
    """(full_match, matched_block_indices, denominator) against one tier record. The denominator is
    ceil(printed/25): the real block count for A-D, an upper bound for E."""
    slots = set(tc["block_hashes_padded"])
    hit = [b for b, h in enumerate(block_hashes(idx, tier)) if h in slots]
    return full_hash(idx) == tc["plaintext_sha256"], hit, n_blocks(tc["printed_runes"])


def verdict(full, nhit, den):
    if full:
        return 0
    if nhit and nhit / den >= FINISH:
        return 2
    return 3 if nhit else 1


def load_commit(path=COMMIT):
    return json.load(open(path, encoding="utf-8"))


# ------------------------------------------------------------------ dev tiers (unsealed, public texts)
def dev_sources(tier, rng):
    eng = list(H.DEV_ENGLISH)
    p = eng.pop(rng.randrange(len(eng)))
    if tier == "D":
        k = DEV_LATIN
    elif tier == "E":
        k = DEV_KJV
    else:
        k = eng[rng.randrange(len(eng))]
    return p, k


def dev_tier(tier, seed):
    rng = random.Random(f"C23-dev|{tier}|{seed}")
    p, k = dev_sources(tier, rng)
    target = rng.randint(2600, 3600)
    text, plain, kal, meta = build(tier, H.read_text(p), H.read_text(k), rng, target)
    meta.update(plain_source=p, key_source=k, seed=seed)
    return text, plain, kal, meta


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b):
            cur.append(prev[j] + 1 if x == y else (cur[j] if cur[j] > prev[j + 1] else prev[j + 1]))
        prev = cur
    return prev[-1]


def dev_score(sub, plain, tier):
    """Local scoring of a dev reading: positional accuracy, LCS / len(truth), positional 25-rune blocks."""
    pos = sum(a == b for a, b in zip(sub, plain)) / len(plain)
    lc = lcs(sub, plain) / len(plain)
    tb, sb = block_hashes(plain, "dev-" + tier), block_hashes(sub, "dev-" + tier)
    nb = sum(1 for x, y in zip(tb, sb) if x == y)
    return {"positional": pos, "lcs": lc, "blocks": nb, "blocks_total": len(tb)}


# ------------------------------------------------------------------ self-test (no private files)
def self_test():
    ok = True

    def check(name, cond):
        nonlocal ok
        print(f"  {'ok  ' if cond else 'FAIL'} {name}")
        ok &= bool(cond)

    # 1 serialization + positional block hash pinned to independently computed vectors
    check("serialization vector", serialize([0, 1, 28, 7]) == "00012807")
    check("block hash includes tier and position",
          block_hashes([0, 1, 28, 7], "A")[0] == hashlib.sha256(b"C23|A|0|00012807").hexdigest())
    # 2 normalization
    t = "At home, the Lord’s THING; was it?  Æther -- café."
    idx = normalize(t)
    check("Latin: case/punctuation/curly-apostrophe/accent insensitive",
          idx == normalize("at home the lords thing was it aether cafe"))
    check("a digraph does not straddle a word (AT HOME -> A T H O M E)",
          normalize("at home")[:3] == sk.eng_to_idx("a") + sk.eng_to_idx("t") + sk.eng_to_idx("h"))
    rt = "-".join(gp.indices_to_runes(idx[i:i + 4]) for i in range(0, len(idx), 4)) + "./\n%\n"
    check("runes with word/sentence/line/page marks normalize to the same indices", normalize(rt) == idx)
    # 3 every construction satisfies c = p + k on the enciphered runes, and E's interrupters are pure nulls
    for tier in "ABCDE":
        text, plain, kal, meta = dev_tier(tier, 0)
        C = gp.runes_to_indices(text)
        if tier == "E":
            # rebuild the alignment: interrupters are the F runes whose removal leaves c = p + k everywhere
            j, nulls, okE = 0, 0, True
            for c in C:
                if j < len(plain) and (plain[j] + kal[j]) % N == c:
                    j += 1
                elif c == 0:
                    nulls += 1
                else:
                    okE = False
            check(f"dev E seed 0: {len(C)} printed, {nulls} interrupters ({100 * nulls / len(C):.1f}/100), "
                  f"c = p + k on the rest", okE and j == len(plain) and nulls == meta["interrupters"]
                  and 1.0 <= 100 * nulls / len(C) <= 3.0)
        else:
            check(f"dev {tier} seed 0 ({meta['construction']}): {len(C)} printed runes, c = p + k at every one, "
                  f"plaintext = printed count", len(C) == len(plain) and
                  all((p + k) % N == c for p, k, c in zip(plain, kal, C)))
        if tier in "BC":
            d = sum(a == b for a, b in zip(C, C[1:])) / (len(C) - 1)
            check(f"dev {tier}: doublet rate {100 * d:.2f} % (filter active; unfiltered ~3.4 %)", d < 0.02)
    check("dev tiers are deterministic in the seed", dev_tier("B", 3)[0] == dev_tier("B", 3)[0]
          and dev_tier("B", 3)[0] != dev_tier("B", 4)[0])
    # 4 the hash gate on a synthetic tier (dev A seed 0)
    text, plain, kal, meta = dev_tier("A", 0)
    rec, _ = make_commit(plain, "X", meta["printed_runes"])
    full, hit, den = score(plain, rec, "X")
    check(f"full match: {len(hit)}/{den} blocks, exit {verdict(full, len(hit), den)} == 0",
          full and len(hit) == den and verdict(full, len(hit), den) == 0)
    bad = list(plain)
    bad[BLOCK * 3 + 4] = (bad[BLOCK * 3 + 4] + 1) % N
    full, hit, den = score(bad, rec, "X")
    check(f"one wrong rune: {len(hit)}/{den} (expect {den - 1}), exit {verdict(full, len(hit), den)} == 2",
          not full and len(hit) == den - 1 and verdict(full, len(hit), den) == 2)
    ins = plain[:110] + [5] + plain[110:]
    full, hit, den = score(ins, rec, "X")
    check(f"one inserted rune at 110: only blocks 0-3 survive ({len(hit)}/{den}), exit 3",
          not full and hit == [0, 1, 2, 3] and verdict(full, len(hit), den) == 3)
    half = plain[:BLOCK * (int(0.6 * den) - 1)]
    full, hit, den = score(half, rec, "X")
    check(f"a prefix of {len(hit)} correct blocks ({len(hit) / den:.2f} < 0.60) exits 3",
          verdict(full, len(hit), den) == 3)
    rep = plain[:BLOCK] * den
    full, hit, den = score(rep, rec, "X")
    check(f"one correct block repeated {den} times is credited once ({len(hit)})", hit == [0])
    other = normalize(H.read_text(H.DEV_ENGLISH[0]))[:len(plain)]
    full, hit, den = score(other, rec, "X")
    check(f"unrelated text: {len(hit)} blocks, exit 1", not hit and verdict(full, len(hit), den) == 1)
    full, hit, den = score(kal, rec, "X")
    check(f"swapped streams: the KEY submitted as plaintext earns {len(hit)} blocks, exit 1",
          not full and not hit and verdict(full, len(hit), den) == 1)
    sw = plain[:BLOCK * 10] + kal[BLOCK * 10:]
    full, hit, den = score(sw, rec, "X")
    check(f"streams swapped after block 10: only the 10 plaintext blocks count ({len(hit)})", hit == list(range(10)))
    check("other tier label does not match (block hashes are tier-bound)", not score(plain, rec, "Y")[1])
    check(f"padded slot set: {SLOTS} sorted 64-hex entries",
          len(rec["block_hashes_padded"]) == SLOTS and rec["block_hashes_padded"] == sorted(rec["block_hashes_padded"])
          and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in rec["block_hashes_padded"]))
    # 5 published files vs commitments
    if os.path.exists(COMMIT):
        com = load_commit()
        for t in "ABCDE":
            tc = com["tiers"][t]
            p = os.path.join(HERE, "c23", tc["cipher_file"])
            data = open(p, "rb").read() if os.path.exists(p) else b""
            runes = gp.runes_to_indices(data.decode("utf-8", errors="replace"))
            check(f"tier {t}: file sha256 and {tc['printed_runes']} printed runes match COMMITMENTS.json "
                  f"({tc['construction']})",
                  hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() == tc["cipher_file_sha256"]
                  and len(runes) == tc["printed_runes"] and tc["construction"] == TIERS[t])
            check(f"tier {t}: {SLOTS} sorted slots, 64-hex plaintext hash and real-block commitment",
                  len(tc["block_hashes_padded"]) == SLOTS and tc["block_hashes_padded"] == sorted(tc["block_hashes_padded"])
                  and re.fullmatch(r"[0-9a-f]{64}", tc["plaintext_sha256"]) is not None
                  and re.fullmatch(r"[0-9a-f]{64}", tc["real_blocks_commitment"]) is not None)
            check(f"tier {t}: 2,000-4,000 runes", 2000 <= tc["printed_runes"] <= 4000)
        check("generator_sha256, date and reveal policy present",
              bool(com.get("generator_sha256")) and com.get("date") == "2026-12-14" and bool(com.get("reveal_policy")))
        # 6 resealed tiers carry their own seal record; voided tiers stay published, hash-checked and marked VOID
        for t, tc in com["tiers"].items():
            if "sealed" in tc:
                check(f"tier {t} (resealed {tc['sealed']}): own generator/construction sha and params hash present",
                      all(re.fullmatch(r"[0-9a-f]{64}", tc.get(k, "")) for k in
                          ("generator_sha256", "construction_module_sha256", "params_sha256"))
                      and tc.get("supersedes") in com.get("void_tiers", {}))
        for vid, vc in com.get("void_tiers", {}).items():
            p = os.path.join(HERE, "c23", vc["cipher_file"])
            data = open(p, "rb").read() if os.path.exists(p) else b""
            check(f"void tier {vid}: status VOID with date and reason, file kept and sha256 matches",
                  vc.get("status") == "VOID" and bool(vc.get("voided")) and bool(vc.get("reason"))
                  and hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() == vc["cipher_file_sha256"])
    else:
        print("  (no challenges/c23/COMMITMENTS.json yet: tier-file checks skipped)")
    print("SELF-TEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tier", choices=list(TIERS))
    ap.add_argument("--dev-tier", choices=list(TIERS))
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--plaintext", help="runes or Latin letters")
    ap.add_argument("--out", help="--dev-tier: where to write the ciphertext (default c23_dev_<T>_<seed>.txt)")
    ap.add_argument("--truth", help="--dev-tier: directory to write plain.txt / key.txt (rune indices) and meta")
    ap.add_argument("--commitments", default=COMMIT)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())
    if a.dev_tier:
        seed = H.resolve_seed(a.seed)
        text, plain, kal, meta = dev_tier(a.dev_tier, seed)
        print(f"C23 dev tier {a.dev_tier} seed={seed}: {meta['construction']}, {meta['printed_runes']} printed runes, "
              f"plaintext {meta['plain_source']}, key {meta['key_source']}")
        if a.plaintext:
            sub = normalize(open(a.plaintext, encoding="utf-8", errors="replace").read())
            r = dev_score(sub, plain, a.dev_tier)
            print(f"  positional accuracy {r['positional']:.3f}   LCS/len {r['lcs']:.3f}   "
                  f"blocks {r['blocks']}/{r['blocks_total']} ({r['blocks'] / r['blocks_total']:.2f}; finish line "
                  f"{FINISH:.2f})")
            sys.exit(0)
        out = a.out or f"c23_dev_{a.dev_tier}_{seed}.txt"
        open(out, "w", encoding="utf-8").write(text)
        print(f"  ciphertext -> {out}")
        if a.truth:
            os.makedirs(a.truth, exist_ok=True)
            open(os.path.join(a.truth, "plain.txt"), "w").write(" ".join(map(str, plain)) + "\n")
            open(os.path.join(a.truth, "key.txt"), "w").write(" ".join(map(str, kal)) + "\n")
            json.dump(meta, open(os.path.join(a.truth, "meta.json"), "w"), indent=1)
            print(f"  truth -> {a.truth}/plain.txt, key.txt (aligned key symbol per plaintext rune), meta.json")
        sys.exit(0)
    if not (a.tier and a.plaintext):
        ap.error("need --tier and --plaintext, --dev-tier, or --self-test")
    idx = normalize(open(a.plaintext, encoding="utf-8", errors="replace").read())
    if not idx:
        print("no runes or letters found in the plaintext file")
        sys.exit(1)
    com = load_commit(a.commitments)
    tc = com["tiers"][a.tier]
    if "sealed" in tc:
        print(f"tier {a.tier} was resealed {tc['sealed']}; the earlier tier {tc['supersedes']} is VOID "
              f"({com['void_tiers'][tc['supersedes']]['reason']}) and is not graded")
    full, hit, den = score(idx, tc, a.tier)
    print(f"tier {a.tier} ({tc['construction']}): {len(idx)} runes read; sha256 {full_hash(idx)[:16]}...")
    print(f"  {len(hit)} of ceil({tc['printed_runes']}/25) = {den} blocks match "
          f"({len(hit) / den:.3f}{'; exact for this tier' if a.tier != 'E' else '; a lower bound: E has interrupters'})")
    v = verdict(full, len(hit), den)
    if v == 0:
        print("FULL MATCH. Open an issue with your method and the recovered key text.")
    elif v == 2:
        print(f"FINISH-LINE CANDIDATE (>= {FINISH:.0%} of blocks). Open an issue with code, models and the recovered "
              "key; we open the real-block commitment and re-run your code on a freshly sealed tier.")
    elif v == 3:
        print("PARTIAL: aligned blocks matched. Post it on the board.")
    else:
        print("no block matches")
    sys.exit(v)


if __name__ == "__main__":
    main()
