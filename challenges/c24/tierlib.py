"""C24 tier machinery shared by the checker, the dev tiers, the in-house attacks and the private sealer.

Construction (every tier, sealed or dev):
    P   English plaintext as Gematria Primus rune indices (words kept for the printed layout only)
    K   keystream = generator outputs reduced to 0..28 (generators.py), from the secret state
    C   skipdecode.encipher_keyskip(P, K, sign=-1, supp=EXACT_SUPP, seed=filter_seed):
        c = p + k (mod 29); when the rune about to be printed equals the previous printed rune, the key symbol is
        skipped (the encipherer advances the key and tries the next one) with probability EXACT_SUPP ~ 0.807,
        else the doublet is printed. Printed rune i always carries plaintext rune i: only KEY symbols are skipped.

Exactness. Given C and the right K, the plaintext is NOT a function of (C, K) alone: at a printed rune the
decoder cannot always tell "key j accepted" from "key j skipped (it would have doubled), key j+1 accepted"
(the second reading is consistent about 1 time in 29). The filter coin does not resolve this either, so it stays
private and plays no part in checking. The checker resolves it with the committed 100-rune block hashes instead:
`exact_decipher` enumerates every skip pattern consistent with (C, K) inside a block (about e^(100/28) ~ 35 paths
per block, all of them, no scoring, no beam), keeps the end states whose plaintext hashes to the committed block
hash, and moves on. With the right K exactly one plaintext survives every block; with a wrong K nothing survives
block 0 (a false block match needs a 2^-256 hash collision). No language model is involved anywhere.
"""
import hashlib
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import _common as CM  # noqa: E402,F401  (sys.path for lp / skipdecode / plant)
import skipdecode as sk  # noqa: E402
import plant as PL  # noqa: E402
from lp import gematria as gp  # noqa: E402
import generators as G  # noqa: E402

N = 29
BLOCK = 100
EXACT_SUPP = PL.EXACT_SUPP
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
MAX_DISCARD = 1 << 20

TIERS = {
    1: {"generator": "java.util.Random", "call": "new java.util.Random(seed).nextInt(29)", "runes": 2000,
        "crib": 60},
    2: {"generator": "java.util.Random", "call": "new java.util.Random(seed).nextInt(29)", "runes": 4000,
        "word_marks": False},          # with word marks a long-word dictionary crib crosses it in seconds (measured)
    3: {"generator": "glibc.random", "call": "setstate(buf) on a 128-byte TYPE_3 buffer of random words, "
        "then random() % 29", "runes": 4000},
    4: {"generator": "python2.7.random", "call": "random.choice(RUNES) (29 runes, Gematria order) after "
        "random.seed() from os.urandom", "runes": 12956},
}


# ---------------------------------------------------------------- hashing (C20's serialization)
def serialize(idx):
    return "".join(f"{int(i):02d}" for i in idx)


def sha(s):
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def block_hashes(P):
    return [sha(serialize(P[i:i + BLOCK])) for i in range(0, len(P), BLOCK)]


def canonical_state(st):
    """The state dict as canonical JSON (sorted keys, no spaces, ints as ints)."""
    return json.dumps(st, sort_keys=True, separators=(",", ":"))


def salted_state_sha(st, nonce_hex):
    return hashlib.sha256((nonce_hex + "|" + canonical_state(st)).encode("ascii")).hexdigest()


def file_sha(path):
    return hashlib.sha256(open(path, "rb").read().replace(b"\r\n", b"\n")).hexdigest()


# ---------------------------------------------------------------- state schema
class SchemaError(ValueError):
    pass


def _int(v, name, lo, hi):
    if isinstance(v, bool):
        raise SchemaError(f"{name}: expected an integer, got a boolean")
    if isinstance(v, str):
        try:
            v = int(v, 0)
        except ValueError:
            raise SchemaError(f"{name}: {v!r} is not an integer (decimal or 0x-hex)") from None
    if not isinstance(v, int):
        raise SchemaError(f"{name}: expected an integer, got {type(v).__name__}")
    if not lo <= v <= hi:
        raise SchemaError(f"{name}: {v} is outside [{lo}, {hi}]")
    return v


def _words(v, name, n):
    if not isinstance(v, list):
        raise SchemaError(f"{name}: expected a list of {n} unsigned 32-bit integers")
    if len(v) != n:
        raise SchemaError(f"{name}: expected exactly {n} words, got {len(v)}")
    return [_int(w, f"{name}[{i}]", 0, 0xFFFFFFFF) for i, w in enumerate(v)]


SCHEMA_DOC = {
    "java.util.Random": '{"generator": "java.util.Random", "state48": <0..2^48-1>, "discard": 0}   '
                        'or "seed": <signed 64-bit constructor seed> instead of state48',
    "glibc.random": '{"generator": "glibc.random", "words31": [31 x uint32], "discard": <0..2^20>}   '
                    '(buffer words 1..31 with rptr=0, fptr=3) or "seed": <uint32 for srandom> instead of words31',
    "python2.7.random": '{"generator": "python2.7.random", "mt": [624 x uint32], "pos": <0..624>, "discard": <0..2^20>}'
                        '   (= random.getstate()[1] in Python 2.7) or "seed": <int> instead of mt+pos',
}


def validate_state(st, generator=None):
    """Return a cleaned state dict, or raise SchemaError with a message that says exactly what is wrong."""
    if not isinstance(st, dict):
        raise SchemaError("the state file must hold one JSON object")
    g = st.get("generator")
    if g not in G.GENERATORS:
        raise SchemaError(f"generator: {g!r} is not one of {list(G.GENERATORS)}")
    if generator is not None and g != generator:
        raise SchemaError(f"generator: this tier uses {generator!r}, the state says {g!r}")
    out = {"generator": g, "discard": _int(st.get("discard", 0), "discard", 0, MAX_DISCARD)}
    allowed = {"generator", "discard", "seed", "note"}
    if g == "java.util.Random":
        allowed |= {"state48"}
        if ("state48" in st) == ("seed" in st):
            raise SchemaError("java.util.Random: give exactly one of state48, seed")
        if "state48" in st:
            out["state48"] = _int(st["state48"], "state48", 0, G.J_MASK)
        else:
            out["seed"] = _int(st["seed"], "seed", -(1 << 63), (1 << 64) - 1)
    elif g == "glibc.random":
        allowed |= {"words31"}
        if ("words31" in st) == ("seed" in st):
            raise SchemaError("glibc.random: give exactly one of words31, seed")
        if "words31" in st:
            out["words31"] = _words(st["words31"], "words31", 31)
        else:
            out["seed"] = _int(st["seed"], "seed", 0, 0xFFFFFFFF)
    else:
        allowed |= {"mt", "pos"}
        if ("mt" in st) == ("seed" in st):
            raise SchemaError("python2.7.random: give exactly one of mt (+pos), seed")
        if "mt" in st:
            out["mt"] = _words(st["mt"], "mt", 624)
            if "pos" not in st:
                raise SchemaError("python2.7.random: mt needs pos (the 625th entry of getstate()[1])")
            out["pos"] = _int(st["pos"], "pos", 0, 624)
            if not any(out["mt"]):
                raise SchemaError("mt: the all-zero MT state is degenerate")
        else:
            out["seed"] = _int(st["seed"], "seed", -(1 << 20000), 1 << 20000)
    extra = set(st) - allowed
    if extra:
        raise SchemaError(f"unknown field(s) {sorted(extra)}; schema: {SCHEMA_DOC[g]}")
    return out


def keystream(st, n):
    return G.keystream_from_state(st, n)


def key_budget(n):
    """Key symbols generated for an n-rune tier (the keyskip filter uses ~2.8 % extra; this leaves 20 %+)."""
    return n + n // 5 + 64


# ---------------------------------------------------------------- the construction
def encipher(P, K, filter_seed):
    C, skips, used = sk.encipher_keyskip(P, K, sign=-1, supp=EXACT_SUPP, seed=filter_seed)
    return C, skips, used


def exact_decipher(C, K, hashes, max_paths=200000):
    """Recover the plaintext from (C, K) and the committed ordered 100-rune block hashes, exactly.
    Returns (plaintext list or None, number of leading blocks matched, paths enumerated)."""
    n = len(C)
    nk = len(K)
    frontier = {(0, None)}                 # (next key index, previous printed rune)
    plain = []
    total = 0
    for b, h in enumerate(hashes):
        lo, hi = b * BLOCK, min(n, (b + 1) * BLOCK)
        if lo >= n:
            return None, b, total
        hits = {}                          # end state -> block plaintext
        path = []
        budget = [max_paths]

        def dfs(i, j, cp):
            if budget[0] <= 0:
                return
            if i == hi:
                budget[0] -= 1
                if sha(serialize(path)) == h:
                    hits[(j, cp)] = list(path)
                return
            ci = C[i]
            s = 0
            while j + s < nk:
                p = (ci - K[j + s]) % N
                if s == 0 or (cp is not None and all((p + K[j + t]) % N == cp for t in range(s))):
                    path.append(p)
                    dfs(i + 1, j + s + 1, ci)
                    path.pop()
                if cp is None or (s >= 1 and K[j + s] != K[j + s - 1]):
                    break                  # s+1 skips need K[j..j+s] all equal (each = c_prev - p)
                s += 1

        for (j0, cp0) in sorted(frontier, key=lambda x: (x[0], -1 if x[1] is None else x[1])):
            dfs(lo, j0, cp0)
        total += max_paths - budget[0]
        if not hits:
            return None, b, total
        blocks = {tuple(v) for v in hits.values()}
        assert len(blocks) == 1            # one hash, one plaintext
        plain.extend(next(iter(blocks)))
        frontier = set(hits)
    return (plain if len(plain) == n else None), len(hashes), total


# ---------------------------------------------------------------- plaintext
_WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)*|[.!?]")


def text_sentences(text):
    """Text -> sentences, each a list of words, each word a list of rune indices (skipdecode.eng_to_idx)."""
    import _heavy as H
    out, cur = [], []
    for m in _WORD.finditer(H.fold_latin(text)):
        g = m.group()
        if g in ".!?":
            if cur:
                out.append(cur)
                cur = []
            continue
        r = sk.eng_to_idx(g.replace("'", ""))
        if r:
            cur.append(r)
    if cur:
        out.append(cur)
    return out


def light_edit(sents, rng, drop=0.10, swap=1 / 12):
    """C20's light edit: about one word in ten dropped and one adjacent pair in twelve swapped."""
    out = []
    for s in sents:
        w = [x for x in s if rng.random() >= drop] or s[:1]
        i = 0
        while i < len(w) - 1:
            if rng.random() < swap:
                w[i], w[i + 1] = w[i + 1], w[i]
                i += 2
            else:
                i += 1
        out.append(w)
    return out


def take_passage(sents, n, start_sentence):
    """Sentences from start_sentence until n runes; the last word is cut so the plaintext is exactly n runes."""
    words, got = [], 0
    for s in sents[start_sentence:]:
        for k, w in enumerate(s):
            if got + len(w) >= n:
                words.append((w[:n - got], True))
                return words
            words.append((w, k == len(s) - 1))
            got += len(w)
    raise ValueError("not enough text for the passage")


def layout(C, words, rng, line_min=34, line_max=48, page=236, word_marks=True):
    """Printed layout as in challenges/c20: '-' after a word, '.' after a sentence, '/' line end, '%' page break.
    word_marks=False prints runes only, broken into lines at positions that ignore word boundaries."""
    if not word_marks:
        out, pos, page_n = [], 0, 0
        while pos < len(C):
            k = rng.randint(line_min, line_max)
            out.append("".join(RUNES[c] for c in C[pos:pos + k]) + "/")
            pos += k
            page_n += k
            if page_n >= page and pos < len(C):
                out.append("%")
                page_n = 0
        return "\n".join(out) + "\n"
    lines, cur, cur_n, page_n, pos, out = [], "", 0, 0, 0, []
    target = rng.randint(line_min, line_max)
    for w, end in words:
        cur += "".join(RUNES[c] for c in C[pos:pos + len(w)]) + ("." if end else "-")
        pos += len(w)
        cur_n += len(w)
        if cur_n >= target:
            out.append(cur + "/")
            page_n += cur_n
            cur, cur_n, target = "", 0, rng.randint(line_min, line_max)
            if page_n >= page:
                out.append("%")
                page_n = 0
    if cur:
        out.append(cur + "/")
    assert pos == len(C)
    return "\n".join(out) + "\n"


def runes_of(text):
    return gp.runes_to_indices(text)


def latin(P):
    return sk.idx_to_trans(P)


# ---------------------------------------------------------------- states for dev tiers / sealing
def py27_urandom_seed_state(seed_bytes):
    """Python 2.7 random.seed() with no argument: long(hexlify(urandom(2500)), 16) -> init_by_array."""
    m = G.MT19937(seed=int.from_bytes(seed_bytes, "big"))
    mt, pos = m.getstate()
    return {"generator": "python2.7.random", "mt": mt, "pos": pos, "discard": 0}


def random_state(generator, rng):
    """A full-size secret state drawn from rng (random.Random for dev tiers, SystemRandom for sealed ones)."""
    if generator == "java.util.Random":
        return {"generator": generator, "state48": rng.getrandbits(48), "discard": 0}
    if generator == "glibc.random":
        return {"generator": generator, "words31": [rng.getrandbits(32) for _ in range(31)], "discard": 0}
    return py27_urandom_seed_state(bytes(rng.getrandbits(8) for _ in range(2500)))


def build_tier(tier, state, sents, rng, filter_seed):
    """Make one tier from a state and edited sentences. Returns a dict with everything (secrets included)."""
    spec = TIERS[tier]
    n = spec["runes"]
    start = rng.randrange(0, max(1, len(sents) // 3))
    words = take_passage(sents, n, start)
    P = [x for w, _ in words for x in w]
    K = keystream(state, key_budget(n))
    C, skips, used = encipher(P, K, filter_seed)
    rec = {"tier": tier, "generator": spec["generator"], "state": state, "filter_seed": filter_seed,
           "plaintext": P, "cipher": C, "text": layout(C, words, rng, word_marks=spec.get("word_marks", True)), "keys_used": used[-1] + 1,
           "skips": sum(skips), "doublets": sum(C[i] == C[i - 1] for i in range(1, len(C))),
           "start_sentence": start}
    if spec.get("crib"):
        a = rng.randrange(n // 4, n // 4 * 3)
        rec["crib"] = {"cipher_pos": a, "plaintext": P[a:a + spec["crib"]]}
    return rec


def commitment(rec, cipher_file_sha=None, nonce_hex=None):
    c = {"generator": rec["generator"], "call": TIERS[rec["tier"]]["call"], "printed_runes": len(rec["cipher"]),
         "plaintext_sha256": sha(serialize(rec["plaintext"])), "block_size_runes": BLOCK,
         "block_hashes": block_hashes(rec["plaintext"])}
    if cipher_file_sha:
        c["cipher_file_sha256"] = cipher_file_sha
    if nonce_hex:
        c["state_sha256_salted"] = salted_state_sha(rec["state"], nonce_hex)
    return c


def dev_sentences():
    """Dev English: the repo's committed self_reliance.txt (sealed tiers use held-out text instead)."""
    import _heavy as H
    return text_sentences(H.read_text(H.DEV_ENGLISH[0]))


def dev_tier(tier, seed):
    """The unsealed practice tier for (tier, seed): same construction, dev English, state from the seed."""
    rng = random.Random(f"c24-dev|{tier}|{seed}")
    sents = light_edit(dev_sentences(), rng)
    state = random_state(TIERS[tier]["generator"], rng)
    return build_tier(tier, state, sents, rng, filter_seed=rng.getrandbits(32))
