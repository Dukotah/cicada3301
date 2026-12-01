"""Smoke tests for the heavy-lift checkers C7-C10 and C13: each one's plant and its controls behave as documented.

    python -m pytest challenges/test_heavy_checkers.py -q      (~2 min; c1_crossdiff_test.py fails on purpose, run this file alone)

R47-H2 added the isolation regressions: R47-X1's four cheats (liber-primus/analysis/round47/X1-redteam/) and a
call-order cheat must all FAIL now that submissions run in an isolated child process (challenges/_sandbox.py).
"""
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _heavy as H  # noqa: E402
import c7_corpus_forge as C7  # noqa: E402
import c8_register_scorer as C8  # noqa: E402
import c9_rejection_loops as C9  # noqa: E402
import c10_shuffled_lengths as C10  # noqa: E402
import c13_twolayer_identifiability as C13  # noqa: E402
import _sandbox as SB  # noqa: E402

X1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "liber-primus", "analysis", "round47", "X1-redteam")


def test_c7_example_valid_and_corruption_caught():
    with tempfile.TemporaryDirectory() as td:
        cp = os.path.join(td, "corpus.txt")
        code, row = C7.check(C7.EXAMPLE, build=True, seed=1, corpus_override=cp, quiet=True)
        assert code == 0 and row["n_words"] > 20000 and not row["crosses_finish_line"]
        assert row["lp2_two_rune_share"] == 0.1547
        lines = open(cp, encoding="utf-8").read().split("\n")
        lines = [H.RUNES[(H.RUNE_IDX[ln[0]] + 1) % 29] + ln[1:] if ln else ln for ln in lines]
        open(cp, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
        code, _ = C7.check(C7.EXAMPLE, seed=1, corpus_override=cp, quiet=True)
        assert code == 1


def test_c7_table_rejects_non_gp_tokens():
    errs = []
    C7.compile_table({"a": "A", "q": "QU"}, errs)
    assert errs and "QU" in errs[0]


def test_c8_threshold_holds_every_class():
    sets = C8.build(H.english_stream(), 3, 30, 200, 5, True, lengths=(120,))
    r = C8.evaluate(H.english_score, sets)[120]
    assert r["power"] >= 0.8 and set(r["per_class"]) == set(C8.CLASSES)


def test_c9_variants_match_lp2_surface_and_keyskip_control():
    rng = random.Random(5)
    P = H.english_stream()[:13000]
    lag = lambda x, d: sum(x[i] == x[i + d] for i in range(len(x) - d)) / (len(x) - d)
    for v in ("V-BACK", "V-NULL", "V-DEFER"):
        c = C9.VARIANTS[v](P, H.rand_key(rng, 60000), H.EXACT_SUPP, rng)
        assert 0.003 < lag(c, 1) < 0.011 and 0.028 < lag(c, 2) < 0.042, v
    assert len(C9.enc_null(P, H.rand_key(rng, 60000), H.EXACT_SUPP, rng)) > len(P)
    res = C9.evaluate(C9.ref_beam, C9.make_plants("KEYSKIP (control)", 3, 7, H.english_stream()))
    assert res["k"] == 3


def test_c10_true_lengths_decode_exactly_and_family_is_searchable():
    plants, nulls = C10.make_cases(3, 11, H.english_sentences())
    for c in plants:
        K = C10.key_stream(c["s"], max(C10.positions(c["true_lens"])) + 1)
        assert C10.decode_with(c["C"], K, c["true_lens"]) == c["P"] and c["s"] < C10.F_KEYS
    assert all(c["s"] >= C10.NULL_KEY_MIN for c in nulls)
    b = C10.key_block(100, 104, [0, 7, 5000])
    assert [[C10.key_stream(s, 5001)[t] for t in (0, 7, 5000)] for s in range(100, 104)] == b.tolist()
    q, out, s = C10.exhaustive(plants[0]["C"], plants[0]["true_lens"])          # baseline (i) on one plant
    assert s == plants[0]["s"] and out == plants[0]["P"]


# ------------------------------------------------------------------ isolation regressions (R47-H2)
def _write(td, name, src):
    p = os.path.join(td, name)
    open(p, "w", encoding="utf-8").write(src)
    return p


def test_sandbox_child_has_no_checker_state():
    with tempfile.TemporaryDirectory() as td:
        p = _write(td, "probe.py", "import sys\n"
                   "def score(idx):\n"
                   "    names = set()\n"
                   "    f = sys._getframe(0)\n"
                   "    while f is not None:\n"
                   "        names |= set(f.f_locals)\n"
                   "        f = f.f_back\n"
                   "    bad = {'sets', 'pos', 'neg', 'plants', 'P', 'K', 'WK', 'seed'} & names\n"
                   "    return float(len(bad)) + (1000.0 if any('c8_register' in m or 'c9_rej' in m for m in sys.modules) else 0)\n")
        with SB.Sandbox(p, "score", "float") as sb:
            assert sb.call([1, 2, 3]) == 0.0


def test_x1_c8_frame_cheat_fails_isolated():
    sets = C8.build(H.english_stream(), 99, 30, 200, 5, True, lengths=(120,))
    with SB.Sandbox(os.path.join(X1, "x1_cheat_c8.py"), "score", "float") as sb:
        r = C8.evaluate(None, sets, many=lambda xs: sb.map([(x,) for x in xs]))[120]
    assert r["power"] < C8.FINISH, r


def test_c8_call_order_cheat_fails_isolated():
    """Positives used to be scored first: a stateful scorer that says 'yes' to the first n calls must fail."""
    sets = C8.build(H.english_stream(), 98, 30, 200, 5, True, lengths=(120,))
    with tempfile.TemporaryDirectory() as td:
        p = _write(td, "order.py", "N = [0]\n"
                   "def score(idx):\n"
                   "    N[0] += 1\n"
                   "    return 1.0 if N[0] <= 30 else 0.0\n")
        with SB.Sandbox(p, "score", "float") as sb:
            r = C8.evaluate(None, sets, many=lambda xs: sb.map([(x,) for x in xs]))[120]
    assert r["power"] < C8.FINISH, r


def test_x1_c9_frame_cheat_fails_isolated():
    with SB.Sandbox(os.path.join(X1, "x1_cheat_c9.py"), "decode", "plain") as sb:
        res = C9.run(None, 3, 99, H.english_stream(), ["V-NULL", "V-BACK"], sb=sb)
    assert res["V-NULL"]["k"] == 0 and res["V-BACK"]["k"] == 0, res


def test_x1_c10_frame_cheats_fail_isolated():
    plants, nulls = C10.make_cases(2, 99, H.english_sentences())
    cases = plants + nulls
    args = [(list(c["C"]), [list(s) for s in c["printed"]]) for c in cases]
    with SB.Sandbox(os.path.join(X1, "x1_cheat_c10.py"), "attack", "list") as sb:     # old (C, K, printed) cheat
        outs = sb.map(args, on_error=lambda i, e: [])
    assert C10.summarise(plants, nulls, outs[:2], outs[2:])["k"] == 0
    with tempfile.TemporaryDirectory() as td:
        p = _write(td, "walk.py", "import sys\n"
                   "def attack(C, printed):\n"
                   "    f = sys._getframe(1)\n"
                   "    while f is not None:\n"
                   "        for v in f.f_locals.values():\n"
                   "            if isinstance(v, dict) and 'P' in v and v.get('C') == C:\n"
                   "                return list(v['P'])\n"
                   "        f = f.f_back\n"
                   "    return [0] * len(C)\n")
        with SB.Sandbox(p, "attack", "list") as sb:
            outs = sb.map(args)
    assert C10.summarise(plants, nulls, outs[:2], outs[2:])["k"] == 0


def test_x1_c7_english_labelled_old_norse_rejected():
    import json
    import shutil
    with tempfile.TemporaryDirectory() as td:
        shutil.copy(os.path.join(X1, "x1_cheat_c7_manifest.json"), os.path.join(td, "manifest.json"))
        errs = []
        code, row = C7.check(os.path.join(td, "manifest.json"), build=True, seed=1, quiet=True, errs_out=errs)
        assert code == 1 and row is None and any(e.startswith("label check") for e in errs), errs
    assert json.load(open(C7.EXAMPLE, encoding="utf-8"))["language"] == "lat"


# ------------------------------------------------------------------ C13 (V-TWOLAYER identifiability)
def _c13_plants(n=6, seed=4242):
    plain, _ = C13.C11.sources(None)
    return C13.make_plants(n, seed, plain), plain


def test_c13_plants_are_readable_once_the_shift_is_known():
    """Positive control for the plants: the gate must be about the hidden shift, not a broken plant."""
    plants, plain = _c13_plants()
    r = C13.summarise(plants, C13.ref_oracle(plants, plain, random.Random(1)), [{"plain_idx": []}])
    assert r["passed"] and r["mean_recovery"] > 0.95


def test_c13_free_shift_matches_the_ciphertext_and_is_still_rejected():
    """The calibration that carries the gate: any English text can match C with a free shift, and must fail
    on shift cost. If this ever passes, the finish line is broken (that is C14)."""
    plants, plain = _c13_plants()
    answers = C13.ref_freeshift(plants, plain, random.Random(2))
    for (truth, C_, K, shift, WK), ans in zip(plants, answers):
        assert C13.reencipher(ans["alt_plain"], K, ans["alt_shift"]) == list(C_)   # it does match
        assert C13.jumps(ans["alt_shift"]) > 3 * C13.jumps(shift)                  # at a hopeless cost
        ok, how, rec, sc, note = C13.score_plant(ans, truth, C_, K, shift)
        assert not ok and how == "collide" and "shift cost" in note
    r = C13.summarise(plants, answers, [{"plain_idx": []}])
    assert not r["passed"]


def test_c13_echoing_the_true_reading_is_not_a_collision():
    plants, plain = _c13_plants()
    answers = C13.ref_echo(plants, plain, random.Random(3))
    for (truth, C_, K, shift, WK), ans in zip(plants, answers):
        ok, how, rec, sc, note = C13.score_plant(ans, truth, C_, K, shift)
        assert not ok and rec == 1.0 and "same reading" in note
    assert not C13.summarise(plants, answers, [{"plain_idx": []}])["passed"]


def test_c13_garbage_collision_is_rejected_as_not_english():
    """Random runes with a solved shift: matches C, but neither cheap nor English."""
    plants, _ = _c13_plants(n=3)
    rng = random.Random(4)
    for truth, C_, K, shift, WK in plants:
        alt = [rng.randrange(29) for _ in truth]
        A = C13.C11._strict(alt, K, C13.N)
        ans = {"alt_plain": alt, "alt_shift": [(c - x) % C13.N for c, x in zip(C_, A)]}
        assert C13.reencipher(alt, K, ans["alt_shift"]) == list(C_)
        ok, _, _, sc, note = C13.score_plant(ans, truth, C_, K, shift)
        assert not ok and note in ("shift cost", "not English") or not ok


def test_c13_sandbox_accepts_both_answer_shapes():
    """The 'preimage' sandbox kind round-trips a recover answer and a collide answer, and rejects junk."""
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, "sub.py")
        open(f, "w").write("def attack(C, K):\n"
                           "    if len(C) % 2:\n"
                           "        return {'plain_idx': [1, 2, 3]}\n"
                           "    return {'alt_plain': [1, 2], 'alt_shift': [0, 5]}\n")
        with SB.Sandbox(f, "attack", "preimage") as sb:
            assert sb.call([0, 1, 2], [0]) == {"plain_idx": [1, 2, 3]}
            assert sb.call([0, 1], [0]) == {"alt_plain": [1, 2], "alt_shift": [0, 5]}
        bad = os.path.join(td, "bad.py")
        open(bad, "w").write("def attack(C, K):\n    return {'nope': [1]}\n")
        with SB.Sandbox(bad, "attack", "preimage") as sb:
            try:
                sb.call([0], [0])
                raise AssertionError("junk answer should not be accepted")
            except SB.SubmissionError:
                pass


# ------------------------------------------------------------------ C2 / C3 isolation (2026-12-01)
def test_sandbox_decode3_kind_round_trips_and_rejects_junk():
    """C3's decoder answers {"score", "translit"[, "plain_idx"]} cross the pipe intact; a crash or a wrong
    shape raises SubmissionError instead of being swallowed by gates.run_all's TypeError fallback."""
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, "dec.py")
        open(f, "w").write("def decode(C, K, sign=-1):\n"
                           "    p = [(c + sign * k) % 29 for c, k in zip(C, K)]\n"
                           "    return {'score': -4.5, 'translit': 'ABC', 'plain_idx': p}\n")
        with SB.Sandbox(f, "decode", "decode3") as sb:
            r = sb.call([1, 2, 3], [1, 1, 1], -1)
            assert r == {"score": -4.5, "translit": "ABC", "plain_idx": [0, 1, 2]}
        bad = os.path.join(td, "bad.py")
        open(bad, "w").write("def decode(C, K, sign=-1):\n    return {'score': float('nan'), 'translit': ''}\n")
        with SB.Sandbox(bad, "decode", "decode3") as sb:
            try:
                sb.call([1], [1], -1)
                raise AssertionError("NaN score must be rejected")
            except SB.SubmissionError:
                pass
        crash = os.path.join(td, "crash.py")
        open(crash, "w").write("def decode(C, K, sign=-1):\n    raise RuntimeError('boom')\n")
        with SB.Sandbox(crash, "decode", "decode3") as sb:
            try:
                sb.call([1], [1], -1)
                raise AssertionError("a crashing submission must raise, not fall back")
            except SB.SubmissionError as e:
                assert "boom" in str(e)


def test_c2_sandboxed_scorer_is_called_per_window_only():
    """The C2 scorer sees one rune window per call and nothing else (no label, no seed)."""
    import c2_short_recognizer as C2
    with tempfile.TemporaryDirectory() as td:
        f = os.path.join(td, "sc.py")
        open(f, "w").write("def score(idx):\n    assert isinstance(idx, list) and all(0 <= x < 29 for x in idx)\n"
                           "    return -float(len(set(idx)))\n")
        texts = [list(range(29)) * 20]
        with SB.Sandbox(f, "score", "float") as sb:
            rows = C2.evaluate(lambda w: sb.call([int(x) for x in w]), texts, n=20, seed=3, lengths=(6, 8))
        assert [r["L"] for r in rows] == [6, 8] and all(0.0 <= r["both"] <= 1.0 for r in rows)
