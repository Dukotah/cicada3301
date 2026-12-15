"""Fast tests for the C27 checker (challenges/c27_repo_shape.py). No network, no repo scan, < 30 s.

    python3 -m pytest challenges/test_c27.py -q
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c27_repo_shape as C  # noqa: E402


@pytest.fixture
def fixture_dir():
    d = tempfile.mkdtemp(prefix="c27_test_")
    yield d
    shutil.rmtree(d, ignore_errors=True)


def _run(root, gate):
    return C.GATES[gate](C.Repo(root), {"questions": os.path.join(root, C.QUESTIONS_REL)})


def test_clean_fixture_passes_every_gate(fixture_dir):
    C.build_fixture(fixture_dir)
    for g in C.GATES:
        r = _run(fixture_dir, g)
        assert r["pass"], (g, r["summary"], r["details"])


@pytest.mark.parametrize("gate", sorted(C.DEFECTS))
def test_each_planted_defect_fails_its_gate(fixture_dir, gate):
    C.build_fixture(fixture_dir)
    C.DEFECTS[gate][1](fixture_dir)
    r = _run(fixture_dir, gate)
    assert not r["pass"], (gate, r["summary"])


def test_moved_json_resolves_links_and_ledger(fixture_dir):
    C.build_fixture(fixture_dir)
    old = "liber-primus/analysis/round1/L1/RESULTS.md"
    new = "liber-primus/analysis/round1/results/RESULTS.md"
    os.makedirs(os.path.dirname(os.path.join(fixture_dir, new)))
    os.rename(os.path.join(fixture_dir, old), os.path.join(fixture_dir, new))
    # without MOVED.json the link in round1/README.md is dead
    assert not _run(fixture_dir, "G1")["pass"]
    C._w(fixture_dir, "MOVED.json", json.dumps({old: new}))
    for g in C.GATES:
        assert _run(fixture_dir, g)["pass"], g
    # the resolver follows the entry
    assert C.Repo(fixture_dir).resolve(old) == new


def test_g3_ignores_struck_dated_and_historical(fixture_dir):
    C.build_fixture(fixture_dir)
    _t, _ch, stale, _ok, exempt = C.g3_claims(C.Repo(fixture_dir))
    assert not stale
    reasons = {e["exempt"] for e in exempt}
    assert any("struck" in r for r in reasons)
    assert any("dated" in r or "marked" in r for r in reasons)
    assert any("heading" in r for r in reasons)


def test_links_classify():
    assert C.classify("docs/a.md", "../README.md#x") == ("relative", "README.md")
    assert C.classify("a/b.md", "https://github.com/Dukotah/cicada3301/blob/master/AGENTS.md") == ("selfurl", "AGENTS.md")
    assert C.classify("a/b.md", "https://example.com/x")[0] is None
    assert C.classify("a/b.md", "#anchor")[0] is None
    assert C.classify("a/b.md", "c%20d.md")[1] == "a/c d.md"


def test_links_skip_code():
    text = "x [a](a.md)\n```\n[b](b.md)\n```\n`[c](c.md)` [d](d.md)\n[e]: e.md\n"
    got = [t for _l, t in C.extract_links("x.md", text)]
    assert got == ["a.md", "d.md", "e.md"]


def test_questions_file_shape():
    q = json.load(open(os.path.join(HERE, "c27", "questions.json"), encoding="utf-8"))
    assert len(q["questions"]) == 20
    for x in q["questions"]:
        assert {"id", "question", "anchor", "answer_words", "answer_sha256"} <= set(x)
        assert len(x["answer_sha256"]) == 64


def test_answer_window_hash(fixture_dir):
    C._w(fixture_dir, "a.md", "Some **Text**: the answer-is HERE, ok.")
    ans = C.norm_answer("the answer is here")
    q = {"answer_words": 4, "answer_sha256": hashlib.sha256(ans.encode()).hexdigest()}
    assert C.anchor_has_answer(C.Repo(fixture_dir), "a.md", q)
    q["answer_sha256"] = hashlib.sha256(b"nope").hexdigest()
    assert not C.anchor_has_answer(C.Repo(fixture_dir), "a.md", q)
