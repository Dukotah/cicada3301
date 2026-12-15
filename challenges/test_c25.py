"""Fast tests for C25 (challenges/c25_shortest_key.py, challenges/c25/*). Target < 60 s.

    python -m pytest -q challenges/test_c25.py
"""
import itertools
import math
import os
import random
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "c25"))
import _common  # noqa: E402,F401
import keylang as KL  # noqa: E402
import codelength as CL  # noqa: E402
import encipher as EN  # noqa: E402


# ------------------------------------------------------------------ parser / interpreter
def test_parse_roundtrip_and_price():
    p = KL.parse_program("keyskip - 1234 : phi(prime(n))")
    assert (p.construction, p.sign, p.offset) == ("keyskip", -1, 1234)
    assert p.bits() == 1 + 1 + KL.gamma_bits(1235) + 4 + 4 + 2 == 33
    q = KL.parse_program(str(p))
    assert str(q) == str(p) and q.bits() == p.bits()
    e = KL.parse_expr("1 + 2 * 3 xor 4")            # (1 + (2*3)) xor 4
    assert KL.evaluate(e, 1) == [(1 + 6) ^ 4]
    assert KL.parse_expr("at(n, 3*n+2)").val == (3, 2)
    assert KL.parse_expr("at(n, n)").val == (1, 0)
    assert KL.parse_expr("at(n, 5)").val == (0, 5)


def test_parse_errors():
    for bad in ["keyskip - : n", "foo - 0 : n", "keyskip * 0 : n", "keyskip - 0 : n +", "keyskip - 0 : bar(n)",
                "keyskip - 0 : at(n, n*2)", "keyskip - 0 : (n"]:
        with pytest.raises(KL.KeylangError):
            KL.parse_program(bad)
    big = "n" + " + n" * 8                                   # 17 nodes
    with pytest.raises(KL.KeylangError):
        KL.parse_program("keyskip - 0 : " + big)


def test_semantics():
    ev = lambda s, L=8: KL.evaluate(KL.parse_expr(s), L)  # noqa: E731
    assert ev("prime(n)") == [2, 3, 5, 7, 11, 13, 17, 19]
    assert ev("phi(n)") == [0, 1, 1, 2, 2, 4, 2, 6]
    assert ev("sigma(n)") == [0, 1, 3, 4, 7, 6, 12, 8]
    assert ev("pi(n)") == [0, 0, 1, 2, 2, 3, 3, 4]
    assert ev("fib(n)") == [0, 1, 1, 2, 3, 5, 8, 13]
    assert ev("gem(n + 28)") == [109, 2, 3, 5, 7, 11, 13, 17]
    assert ev("S(n)") == [0, 1, 3, 6, 10, 15, 21, 28]
    assert ev("interleave(n, n + 100)") == [0, 100, 1, 101, 2, 102, 3, 103]
    assert ev("at(n * n, 2*n+1)") == [1, 9, 25, 49, 81, 121, 169, 225]
    assert ev("digitsum(n * 13)") == [0, 4, 8, 12, 7, 11, 15, 10]
    assert ev("popcount(n) xor 1") == [1, 0, 0, 3, 0, 3, 3, 2]
    assert ev("(n - 3) // 2") == [-2, -1, -1, 0, 0, 1, 1, 2]
    assert ev("(n - 3) % 5") == [2, 3, 4, 0, 1, 2, 3, 4]
    p = KL.parse_program("V-SILENT + 2 : n * 7")
    assert p.keystream(4).tolist() == [14 % 36, 21 % 36, 28 % 36, 35 % 36]


def test_bounds_make_invalid():
    for s in ["n // (n - n)", "fib(n * 1000)", "prime(n * 1000000)", "phi(n * 100000000)"]:
        with pytest.raises(KL.KeylangError):
            KL.evaluate(KL.parse_expr(s), 100)


# ------------------------------------------------------------------ the program code
def test_program_code_prefix_free_and_kraft():
    exprs = KL.enumerate_exprs(3)
    progs = [KL.Program(c, s, o, e) for e in exprs for c in KL.CONSTRUCTIONS for s in (-1, 1) for o in range(3)]
    codes = sorted(p.code() for p in progs)
    assert len(set(codes)) == len(codes)
    assert all(not codes[i + 1].startswith(codes[i]) for i in range(len(codes) - 1))
    assert all(len(p.code()) == p.bits() for p in progs)
    assert sum(2.0 ** -p.bits() for p in progs) <= 1.0
    assert sum(2.0 ** -b for b in KL.TYPE_BITS.values()) <= 1.0
    cw = KL.type_codewords()
    w = sorted(cw.values())
    assert all(not w[i + 1].startswith(w[i]) for i in range(len(w) - 1))


# ------------------------------------------------------------------ null and conditional code
def test_null_codelength_sanity():
    # ML null never exceeds the fixed-p0 null for any p0 (that is the property the bound needs)
    rng = random.Random(1)
    for _ in range(20):
        C = [rng.randrange(29) for _ in range(300)]
        for i in range(1, 300):
            if rng.random() < 0.01:
                C[i] = C[i - 1]
        for p0 in (0.001, CL.p0_of("keyskip"), CL.p0_of("V-DELETE"), CL.p0_of("V-SILENT"), 1 / 29, 0.2):
            assert CL.null_bits(C) <= CL.null_bits_fixed(C, p0) + 1e-9
    assert abs(CL.null_bits_fixed([0, 1, 2], 1 / 29) - 3 * math.log2(29)) < 1e-9   # p0 = 1/29 is uniform
    assert abs(CL.p0_of("V-SILENT") - 7 / (35 * 29)) < 1e-12


@pytest.mark.parametrize("cons", ["keyskip", "V-SILENT"])
def test_conditional_code_is_subprobability_n2(cons):
    """sum over all 841 two-rune ciphertexts of 2^-L(C|f) <= 1 (forward and Viterbi), and forward is near 1."""
    rng = random.Random(7)
    M = EN.MOD[cons]
    K = [rng.randrange(M) for _ in range(CL.key_length(2))]
    tf = tv = 0.0
    for C in itertools.product(range(29), repeat=2):
        tf += 2.0 ** -CL.code_given_key(list(C), K, cons, -1)["bits"]
        tv += 2.0 ** -CL.code_given_key(list(C), K, cons, -1, forward=False)["bits"]
    assert tv <= tf <= 1.0 + 1e-9
    assert tf > 0.95


def test_conditional_code_is_subprobability_vdelete_shallow():
    """V-DELETE with one hidden step allowed (the pinned two-step version is checked by --self-test)."""
    rng = random.Random(8)
    K = [rng.randrange(29) for _ in range(CL.key_length(2))]
    tf = sum(2.0 ** -CL.code_given_key(list(C), K, "V-DELETE", 1, hidden_depth=1)["bits"]
             for C in itertools.product(range(29), repeat=2))
    assert 0.7 < tf <= 1.0 + 1e-9                   # pruning + the depth cap drop some mass, never add


# ------------------------------------------------------------------ a tiny plant
def test_tiny_plant_clears_and_wrong_key_does_not():
    import _heavy as H
    plain = H.english_stream()[20000:21500]
    prog = KL.parse_program("keyskip - 777 : phi(prime(n))")
    n = 400
    K = prog.keystream(CL.key_length(n) + 100).tolist()
    C, _, _ = EN.encipher(plain, K, "keyskip", -1, random.Random(3), n)
    assert CL.excess(C, prog)["excess"] >= 20
    assert CL.excess(C, KL.parse_program("keyskip - 900 : phi(prime(n))"))["excess"] < 0
    assert CL.excess(C, KL.parse_program("keyskip - 0 : n // (n - n)"))["excess"] == -math.inf
