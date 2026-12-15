"""Fast tests for C24 (python -m pytest -q challenges/test_c24.py; well under 60 s)."""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "c24"))
sys.path.insert(0, os.path.join(HERE, "examples"))
import generators as G  # noqa: E402
import tierlib as T  # noqa: E402

V = json.load(open(os.path.join(HERE, "c24", "vectors.json")))


@pytest.mark.parametrize("c", V["java"], ids=lambda c: f"seed{c['seed']}")
def test_java_vectors(c):
    assert G.java_keystream(V["n"], seed=c["seed"], discard=c["discard"]) == c["nextInt29"]


@pytest.mark.parametrize("c", V["glibc"], ids=lambda c: f"seed{c.get('seed', 'words')}-d{c['discard']}")
def test_glibc_vectors(c):
    kw = {"words31": c["words31"]} if "words31" in c else {"seed": c["seed"]}
    assert G.glibc_raw(V["n"], discard=c["discard"], **kw) == c["random"]


@pytest.mark.parametrize("c", V["python2.7"], ids=lambda c: f"seed{c.get('seed', 'mt')}-p{c.get('pos', '')}")
def test_py27_vectors(c):
    kw = {"mt": c["mt"], "pos": c["pos"]} if "mt" in c else {"seed": c["seed"]}
    assert G.py27_keystream(V["n"], discard=c["discard"], **kw) == c["choice"]
    m = G.MT19937(**kw)
    for _ in range(c["discard"]):
        m.random()
    assert [repr(m.random()) for _ in range(8)] == c["random_repr"]


def test_glibc_lag_relation_mod29():
    k = G.glibc_keystream(20000, words31=list(range(1, 32)))
    assert {(k[i] - k[i - 3] - k[i - 31]) % 29 for i in range(31, len(k))} <= {0, 1, 21, 22}


@pytest.mark.parametrize("tier", [1, 3, 4])
def test_dev_round_trip_and_wrong_state(tier):
    rec = T.dev_tier(tier, 5)
    com = T.commitment(rec)
    K = T.keystream(rec["state"], T.key_budget(len(rec["cipher"])))
    P, nb, _ = T.exact_decipher(rec["cipher"], K, com["block_hashes"])
    assert P == rec["plaintext"] and nb == len(com["block_hashes"])
    st = json.loads(json.dumps(rec["state"]))
    key = {"java.util.Random": "state48", "glibc.random": "words31", "python2.7.random": "mt"}[rec["generator"]]
    if key == "state48":
        st[key] ^= 1 << 47
    else:
        st[key][3] ^= 1
    K2 = T.keystream(st, T.key_budget(len(rec["cipher"])))
    P2, nb2, _ = T.exact_decipher(rec["cipher"], K2, com["block_hashes"])
    assert P2 is None


def test_schema_errors_are_clear():
    with pytest.raises(T.SchemaError, match="exactly 31 words"):
        T.validate_state({"generator": "glibc.random", "words31": [0] * 5})
    with pytest.raises(T.SchemaError, match="this tier uses"):
        T.validate_state({"generator": "glibc.random", "seed": 3}, "python2.7.random")


def test_cli_exit_codes(tmp_path):
    exe = [sys.executable, os.path.join(HERE, "c24_prng_state.py")]
    rec = T.dev_tier(1, 3)
    good = tmp_path / "good.json"
    good.write_text(json.dumps(rec["state"]))
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(dict(rec["state"], state48=rec["state"]["state48"] ^ 2)))
    junk = tmp_path / "junk.json"
    junk.write_text('{"generator": "java.util.Random"}')
    run = lambda p: subprocess.run(exe + ["--dev-tier", "1", "--seed", "3", "--state", str(p)],  # noqa: E731
                                   capture_output=True, text=True).returncode
    assert (run(good), run(bad), run(junk)) == (0, 1, 3)


def test_tier1_attack_crosses_a_dev_tier():
    import c24_tier1_attack as A
    rec = T.dev_tier(1, 12)
    st, secs = A.attack(rec["cipher"], rec["crib"], T.block_hashes(rec["plaintext"]), log=lambda *a: None)
    assert st is not None and st["state48"] == rec["state"]["state48"]
