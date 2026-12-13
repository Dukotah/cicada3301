"""C20 checker: the sealed mock book (CHALLENGES.md, C20).

    python challenges/c20_mock_book.py --tier 2 --plaintext my_reading.txt
    python challenges/c20_mock_book.py --self-test            # needs no private file and no tier file

Three LP2-shaped ciphertexts (challenges/c20/tier{1,2,3}.txt) were made by constructions we are not telling you
from plaintext you cannot find, and the maintainers committed to sha256 hashes of that plaintext
(challenges/c20/COMMITMENTS.json). This checker hashes YOUR plaintext the same way and says how much of it
matches. It cannot tell you anything about a wrong reading except that it is wrong.

--plaintext is a text file holding either runes (Gematria Primus; word marks and punctuation are ignored) or
Latin letters (any case, spaces and punctuation ignored; each space-delimited word is transliterated on its own
with the repo's own helper, skipdecode.eng_to_idx, so TH/EO/NG/OE/AE/IA/EA digraphs never straddle a word).

Canonical serialization: the plaintext as Gematria Primus rune indices 0-28, each written as exactly two ASCII
decimal digits, concatenated, no separators; SHA-256 of that ASCII string. A 100-rune block is the same
serialization of runes [100b, 100b+100) (the last block may be shorter). Per-tier block hashes are published in
a padded, sorted set of 30 (real hashes plus random decoys) so the plaintext length is not disclosed; your
block counts when its hash is in that set.

Exit 0 = full plaintext hash matches. Exit 2 = at least one 100-rune block matches (partial credit; post it on
the board). Exit 1 = nothing matches.
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as C  # noqa: E402,F401  (sets sys.path for lp / skipdecode)
import skipdecode as sk  # noqa: E402
from lp import gematria as gp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
COMMIT = os.path.join(HERE, "c20", "COMMITMENTS.json")
BLOCK = 100
SLOTS = 30
_WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)*")
_FOLD = {"Ã¾": "th", "Ã°": "th", "Ã¦": "ae", "Å“": "oe", "Ã¸": "oe", "ÃŸ": "ss"}


def sha(s):
    return hashlib.sha256(s.encode("ascii")).hexdigest()


def serialize(idx):
    return "".join(f"{int(i):02d}" for i in idx)


def blocks(idx):
    return [idx[i:i + BLOCK] for i in range(0, len(idx), BLOCK)]


def normalize(text):
    """Runes if the text has any, otherwise Latin letters, to a list of rune indices 0-28."""
    r = gp.runes_to_indices(text)
    if r:
        return r
    out = []
    for w in _WORD.findall("".join(_FOLD.get(ch, ch) for ch in text.lower())):
        out.extend(sk.eng_to_idx(w.replace("'", "")))
    return out


def full_hash(idx):
    return sha(serialize(idx))


def block_hashes(idx):
    return [sha(serialize(b)) for b in blocks(idx)]


def score(idx, tier_commit):
    """(full_match, matching_blocks, blocks_submitted) against one tier's commitment record."""
    slots = set(tier_commit["block_hashes_padded"])
    hs = block_hashes(idx)
    return full_hash(idx) == tier_commit["plaintext_sha256"], sum(h in slots for h in hs), len(hs)


def verdict(full, nblocks):
    return 0 if full else (2 if nblocks >= 1 else 1)


def make_commit(idx, nonce="selftest"):
    """Build a commitment record for a plaintext, padded to SLOTS with deterministic decoys. The private generator
    does the same by hand; this copy is what --self-test exercises."""
    import random
    real = block_hashes(idx)
    rr = random.Random(nonce)
    slots = sorted(real + [sha(serialize([rr.randrange(29) for _ in range(40)])) for _ in range(SLOTS - len(real))])
    return {"plaintext_sha256": full_hash(idx), "block_hashes_padded": slots}


def load_commit(path=COMMIT):
    return json.load(open(path, encoding="utf-8"))


# ------------------------------------------------------------------ self-test (no private files)
_TEXT = ("It was the best of times and the thing about a long winter is that the mountain keeps its own counsel. "
         "Nobody who walked the ridge road that autumn could say why the lanterns were lit at noon, but every "
         "household on the water had been told to trust the signal and to ask no questions of the keeper. "
         "Three brothers set out together; two came back, and the third was never mentioned in the village again. "
         "A cold wind came down off the hills at dusk and found every unlatched shutter in the valley, and by "
         "morning the ferryman had gone, leaving his boat tied fast and a single coin on the table of the inn. "
         "The younger of the two who returned kept a ledger of that year, and it is from that ledger, written "
         "in a small and anxious hand, that these pages are taken without any alteration.")


def self_test():
    ok = True

    def check(name, cond):
        nonlocal ok
        print(f"  {'ok  ' if cond else 'FAIL'} {name}")
        ok &= bool(cond)

    # 1 serialization is pinned to a vector that was computed independently of this file
    vec = [0, 1, 28, 7]
    check("serialization vector", serialize(vec) == "00012807" and
          sha(serialize(vec)) == hashlib.sha256(b"00012807").hexdigest())
    # 2 normalization: Latin, runes, case, spacing and punctuation are all the same plaintext
    idx = normalize(_TEXT)
    check(f"synthetic plaintext is {len(idx)} runes (>= 400)", len(idx) >= 400)
    rune_text = "-".join(gp.indices_to_runes(idx[i:i + 5]) for i in range(0, len(idx), 5)) + "."
    check("runes with word marks normalize to the same indices", normalize(rune_text) == idx)
    check("Latin is case- and punctuation-insensitive",
          normalize(_TEXT.upper().replace(",", " ;; ").replace(".", " ... ")) == idx)
    check("a digraph does not straddle a word (AT HOME -> A T H O M E, not A TH OM E)",
          normalize("at home") == sk.eng_to_idx("at") + sk.eng_to_idx("home") and
          normalize("at home") != sk.eng_to_idx("athome"))
    # 3 full match
    rec = make_commit(idx)
    full, nb, ns = score(normalize(_TEXT), rec)
    check(f"full match: hash match, {nb}/{ns} blocks, exit {verdict(full, nb)} == 0",
          full and nb == ns and verdict(full, nb) == 0)
    # 4 partial: break one rune in block 1 -> full fails, every other block still matches, exit 2
    bad = list(idx)
    bad[BLOCK + 3] = (bad[BLOCK + 3] + 1) % 29
    full, nb, ns = score(bad, rec)
    check(f"one wrong rune: no full match, {nb}/{ns} blocks (expect {ns - 1}), exit {verdict(full, nb)} == 2",
          (not full) and nb == ns - 1 and verdict(full, nb) == 2)
    # 5 an inserted rune shifts every later block: partial credit survives only for blocks before it
    ins = list(idx[:150]) + [5] + list(idx[150:])
    full, nb, ns = score(ins, rec)
    check(f"one inserted rune at 150: only block 0 survives ({nb}/{ns}), exit {verdict(full, nb)} == 2",
          (not full) and nb == 1 and verdict(full, nb) == 2)
    # 6 nothing
    other = normalize("the quick brown fox jumps over the lazy dog " * 30)
    full, nb, ns = score(other, rec)
    check(f"unrelated text: exit {verdict(full, nb)} == 1", (not full) and nb == 0 and verdict(full, nb) == 1)
    # 7 the padded slot set discloses no length: it is always SLOTS entries, sorted, hex
    check("padded block set has 30 sorted 64-hex entries",
          len(rec["block_hashes_padded"]) == SLOTS and rec["block_hashes_padded"] == sorted(rec["block_hashes_padded"])
          and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in rec["block_hashes_padded"]))
    # 8 the published commitments, if present (public data only), are well formed and match the published files
    if os.path.exists(COMMIT):
        com = load_commit()
        for t in ("1", "2", "3"):
            tc = com["tiers"][t]
            p = os.path.join(HERE, "c20", tc["cipher_file"])
            data = open(p, "rb").read() if os.path.exists(p) else b""
            runes = gp.runes_to_indices(data.decode("utf-8", errors="replace"))
            check(f"tier {t}: file sha256 and {tc['printed_runes']} printed runes match COMMITMENTS.json",
                  hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() == tc["cipher_file_sha256"] and len(runes) == tc["printed_runes"])
            check(f"tier {t}: {SLOTS} sorted slots, 64-hex plaintext hash",
                  len(tc["block_hashes_padded"]) == SLOTS and tc["block_hashes_padded"] == sorted(tc["block_hashes_padded"])
                  and re.fullmatch(r"[0-9a-f]{64}", tc["plaintext_sha256"]) is not None)
        check("generator_sha256 and date present", bool(com.get("generator_sha256")) and bool(com.get("date")))
    else:
        print("  (no challenges/c20/COMMITMENTS.json yet: tier-file checks skipped)")
    print("SELF-TEST " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--tier", type=int, choices=(1, 2, 3))
    ap.add_argument("--plaintext", help="runes or Latin letters")
    ap.add_argument("--commitments", default=COMMIT)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())
    if not (a.tier and a.plaintext):
        ap.error("need --tier and --plaintext (or --self-test)")
    text = open(a.plaintext, encoding="utf-8", errors="replace").read()
    idx = normalize(text)
    if not idx:
        print("no runes or letters found in the plaintext file")
        sys.exit(1)
    tc = load_commit(a.commitments)["tiers"][str(a.tier)]
    full, nb, ns = score(idx, tc)
    print(f"tier {a.tier}: {len(idx)} runes read, {ns} blocks of {BLOCK}; sha256 {full_hash(idx)[:16]}...")
    if full:
        print("FULL MATCH: the plaintext hash equals the committed hash. Open an issue with your method; "
              "the tier is revealed once the maintainers have reviewed it.")
    elif nb:
        print(f"PARTIAL: {nb} of your {ns} blocks match a committed block hash. Post the method on the board; "
              "partial blocks are credited, the finish line is the full hash.")
    else:
        print("no block matches")
    sys.exit(verdict(full, nb))


if __name__ == "__main__":
    main()

