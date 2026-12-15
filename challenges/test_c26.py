"""Fast tests for the C26 checker (challenges/c26_depth.py). < 60 s."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "examples"))
import c26_depth as D  # noqa: E402
import c26_oracle as O  # noqa: E402

SEED = 424242


def _book(k=0, reuse=True, construction="keyskip"):
    return D.make_book(SEED, k, reuse, construction)


def test_generator_deterministic_and_sized():
    a, b = _book(), _book()
    assert a["C"] == b["C"] and a["plants"] == b["plants"]
    assert len(a["C"]) == D.NRUNES
    c = D.make_book(SEED + 1, 0, True)
    assert c["C"] != a["C"]
    flags = D.reuse_flags(SEED, 40)
    assert sum(flags) == 20 and flags == D.reuse_flags(SEED, 40)


def test_reuse_free_book_is_the_same_geometry_without_the_copy():
    r, f = _book(reuse=True), _book(reuse=False)
    assert [(p["a"], p["b"], p["L"]) for p in r["plants"]] == [(p["a"], p["b"], p["L"]) for p in f["plants"]]
    assert r["C"] != f["C"]


def test_ground_truth_mapping_under_skips():
    """cipher_span is the printed range of the key range; aligned pairs really share key; lengths shrink by skips."""
    import _heavy as H
    import random
    import skipdecode as sk
    rng = random.Random(1)
    P = H.english_stream()[:3000]
    K = H.rand_key(rng, 4000)
    a, b, L = 200, 1500, 400
    K[b:b + L] = K[a:a + L]
    C_, _, used = sk.encipher_keyskip(P, K, sign=-1, supp=H.EXACT_SUPP, seed=7)
    i0, i1 = D.cipher_span(used, a, L)
    assert all(a <= used[t] < a + L for t in range(i0, i1))
    assert (i0 == 0 or used[i0 - 1] < a) and (i1 == len(used) or used[i1] >= a + L)
    assert i1 - i0 == L - sum(1 for k in range(a, a + L) if k not in set(used))
    pairs = D.aligned_pairs(used, a, b, L)
    assert pairs and all(used[s] - used[t] == b - a for t, s in pairs)
    for t, s in pairs:                       # same key -> cipher difference = plaintext difference
        assert (C_[t] - C_[s]) % 29 == (P[t] - P[s]) % 29
    # the walk slides: the lag s - t is not constant
    assert len({s - t for t, s in pairs}) > 3


def test_delete_construction_truth():
    bk = _book(construction="delete")
    assert len(bk["C"]) == D.NRUNES
    dbl = sum(bk["C"][t] == bk["C"][t - 1] for t in range(1, D.NRUNES)) / D.NRUNES
    assert 0.003 < dbl < 0.011                                                   # LP2's rate, as in C11
    for p in bk["plants"]:
        assert p["i_end"] - p["i"] < p["L"]                                     # deletions + skips shrink it


def test_matching_rule():
    p = {"i": 1000, "i_end": 1300, "j": 5000, "j_end": 5290}
    exact = {"i": 1000, "j": 5000, "len": 300, "len_j": 290, "score": 1.0}
    assert D.matches(exact, p)
    assert D.matches({"i": 1010, "j": 4990, "len": 290, "len_j": 305, "score": 1}, p)       # all ends within 10
    assert not D.matches({"i": 1011, "j": 5000, "len": 289, "len_j": 290, "score": 1}, p)   # start off by 11
    assert D.matches({"i": 1000, "j": 5000, "len": 300, "score": 1}, p)                      # len_j defaults to len (|5300-5290| = 10)
    assert not D.matches({"i": 1000, "j": 5000, "len": 300, "len_j": 301, "score": 1}, p)   # j end off by 11
    swapped = {"i": 5000, "j": 1000, "len": 290, "len_j": 300, "score": 1.0}
    assert D.matches(swapped, p)                                                             # order-free
    assert not D.matches({"i": 1000, "j": 5000, "len": 150, "len_j": 150, "score": 1}, p)  # half a plant is not a find
    assert D.detects({"i": 1000, "j": 5000, "len": 150, "len_j": 150, "score": 1}, p)       # ...but is a detection


def test_empty_claims_score_zero_and_spam_is_a_false_win():
    books = [_book(0, True), _book(1, False)]
    r = D.score(books, [[], []])
    assert r["false_win"]["wins"] == 0 and all(b["found"] == 0 for b in r["bands"].values())
    assert not r["finish_met"]
    r = D.score(books, [[], [{"i": 0, "j": 9000, "len": 400, "score": 0.0}]])
    assert r["false_win"]["wins"] == 1


def test_oracle_finds_a_long_plant_and_one_claim_finds_one_plant():
    for k in range(20):
        bk = _book(k, True)
        longp = [p for p in bk["plants"] if p["L"] >= 700]
        if longp:
            break
    assert longp
    z, n = O.z_of(bk["C"], longp[0]["pairs"])
    assert z > O.Z_SINGLE and n > 600
    cl = O.claims(bk["C"], bk["plants"])
    r = D.score([bk], [cl])
    assert sum(v["found"] for v in r["bands"].values()) == len(cl) >= 1
    r2 = D.score([bk], [[cl[0]] * 5])
    assert sum(v["found"] for v in r2["bands"].values()) == 1


def test_coerce_claims_rejects_junk():
    import pytest
    with pytest.raises(ValueError):
        D.coerce_claims({"i": 1})
    with pytest.raises(ValueError):
        D.coerce_claims([{"i": 1, "j": 2}])
    assert D.coerce_claims([{"i": 1, "j": 2, "len": 3, "score": 4}])[0]["len_j"] == 3
