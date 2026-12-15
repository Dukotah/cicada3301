"""Fast tests for the C23 checker (challenges/c23_running_key.py). No private files needed."""
import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c23_running_key as C23  # noqa: E402
from lp import gematria as gp  # noqa: E402


@pytest.fixture(scope="module")
def dev_a():
    return C23.dev_tier("A", 11)


def test_normalizer_latin_and_runes_agree():
    t = "It was the Lord’s THING, at home; café -- æther!"
    idx = C23.normalize(t)
    assert idx == C23.normalize("it was the lords thing at home cafe aether")
    runes = "-".join(gp.indices_to_runes(idx[i:i + 3]) for i in range(0, len(idx), 3)) + ".\n%\n"
    assert C23.normalize(runes) == idx
    assert C23.normalize("at home") != C23.sk.eng_to_idx("athome")      # no digraph across a word


def test_serialization_and_block_hash_vectors():
    assert C23.serialize([0, 1, 28, 7]) == "00012807"
    assert C23.block_hashes([0, 1, 28, 7], "B") == [hashlib.sha256(b"C23|B|0|00012807").hexdigest()]


def test_commitment_round_trip(dev_a):
    text, plain, kal, meta = dev_a
    rec, salt = C23.make_commit(plain, "A", meta["printed_runes"], salt="t")
    json.loads(json.dumps(rec))
    full, hit, den = C23.score(plain, rec, "A")
    assert full and len(hit) == den == C23.n_blocks(len(plain)) and C23.verdict(full, len(hit), den) == 0
    assert rec["real_blocks_commitment"] == C23.real_blocks_commitment("A", den, salt)
    assert len(rec["block_hashes_padded"]) == C23.SLOTS
    bad = list(plain)
    bad[0] = (bad[0] + 1) % 29
    full, hit, den = C23.score(bad, rec, "A")
    assert not full and len(hit) == den - 1 and C23.verdict(full, len(hit), den) == 2


def test_dev_tier_deterministic_and_well_formed():
    for t in "ABCDE":
        a, b = C23.dev_tier(t, 5), C23.dev_tier(t, 5)
        assert a[0] == b[0] and a[1] == b[1]
        text, plain, kal, meta = a
        C = gp.runes_to_indices(text)
        assert 2000 <= len(C) <= 4000
        if t != "E":
            assert all((p + k) % 29 == c for p, k, c in zip(plain, kal, C)) and len(C) == len(plain)
        else:
            assert len(C) == len(plain) + meta["interrupters"] and meta["interrupters"] > 0
    assert C23.dev_tier("C", 5)[0] != C23.dev_tier("C", 6)[0]


def test_swap_rule(dev_a):
    """The key stream submitted as plaintext earns nothing; a partial swap keeps only the plaintext blocks."""
    text, plain, kal, meta = dev_a
    rec, _ = C23.make_commit(plain, "A", meta["printed_runes"])
    full, hit, den = C23.score(kal, rec, "A")
    assert not full and hit == [] and C23.verdict(full, len(hit), den) == 1
    mixed = plain[:C23.BLOCK * 7] + kal[C23.BLOCK * 7:]
    assert C23.score(mixed, rec, "A")[1] == list(range(7))


def test_repeated_block_credited_once(dev_a):
    text, plain, kal, meta = dev_a
    rec, _ = C23.make_commit(plain, "A", meta["printed_runes"])
    assert C23.score(plain[:C23.BLOCK] * 50, rec, "A")[1] == [0]


def test_published_commitments_consistent():
    if not os.path.exists(C23.COMMIT):
        pytest.skip("no published tiers yet")
    com = C23.load_commit()
    for t in "ABCDE":
        tc = com["tiers"][t]
        data = open(os.path.join(C23.HERE, "c23", tc["cipher_file"]), "rb").read().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == tc["cipher_file_sha256"]
        assert len(gp.runes_to_indices(data.decode("utf-8"))) == tc["printed_runes"]
        assert len(tc["block_hashes_padded"]) == C23.SLOTS == len(set(tc["block_hashes_padded"]))
