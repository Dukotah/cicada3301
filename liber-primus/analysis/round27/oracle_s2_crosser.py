#!/usr/bin/env python3
"""Round 27 S2 lane -- ORACLE adjudication driver for an S2 (`exact` relation) claim-bar crosser.

Adapted from oracle_crosser.py (the S1 driver, itself the parameterized oracle_35563892.py).
The protocol is the same three steps (MONITORING.md "If HIT-CANDIDATE.json appears"); what
changes is only what the S2 lane is:

  relation  `exact` (driftbeam preset "exact" = keyskip1, max_skip 3) instead of `pair`;
  claim bar 7.6341931878728095 (hitfn20 / panelmax20 `exact` cell, N=1e6, alpha=0.01);
  screen    panel-R36 (12 registers, data/panels/panel-r36.npz), which is what the volunteer
            C engine scores with -- so step 1 (parity) re-scores under panel-R36.

  1. Re-score the seed at L=120 with the Python R25 reference decode (driftbeam `exact`,
     beam_w 64, word_stream from runner) and adjudicate under panel-R36; require
     C-vs-Python pmax agreement <= 1e-6 (else K4: PARITY-VOID).
  2. hitfn20 three-clause gate on the L=240 hit window, exactly as the S1 template ran it
     (preset `exact`, N=1e6). hitfn20's panel-max bar is fitted on the Round 19 9-register
     panel and REFUSES any other panel (panelmax20.check_panel_matches_bar), so the gate of
     record runs on that panel -- the same adjudicator the three S1 crossers were judged by.
  3. Supplementary panel-R36 L=240 check (not the gate of record): the same L=240 hit-window
     decode adjudicated under panel-R36, plus the beam_v3 panel_max re-screen used for the
     Round 38 near-miss diagnostics (rescreen_l240.py), compared against the panel-R36 bar of
     record bars_v3(N, 240, "keyskip1", family="survivor12") and against the calibration seed
     35563892 (7.511 at L=240 in round38 rescreen_l240.json).
  4. Decoded sample (first ~200 transliterated chars) + firing register.

Read-only; writes nothing but stdout JSON.
Run:  nice -n 15 python3 oracle_s2_crosser.py <seed> <c_pmax>
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P2 = os.path.join(HERE, "P2-harness")
if P2 not in sys.path:
    sys.path.insert(0, P2)

import pyref                       # noqa: E402  imports the R25 pipeline VERBATIM
from pyref import runner, AD, H, DB  # noqa: E402

LP = pyref.LP
PANEL_R36 = os.path.join(LP, "data", "panels", "panel-r36.npz")
CLAIM_BAR_S2 = 7.6341931878728095
PARITY_TOL = 1e-6
PRESET = "exact"


def _z(adj):
    return [round(float(v), 3) for v in adj["z"]]


def main(seed, c_pmax):
    pan36 = AD.Panel(PANEL_R36)
    out = {"seed": seed, "lane": "S2", "relation": PRESET, "c_pmax": c_pmax,
           "claim_bar": CLAIM_BAR_S2, "panel_r36_registers": pan36.registers,
           "panel_r19_registers": AD.panel().registers}

    # ---- 1. Python reference stage A (L=120, exact, beam 64) under panel-R36 -- parity
    C120 = runner.C_SCREEN
    K = runner.word_stream(seed, runner.L_SCREEN * 6 + 64)
    d = DB.beam_decode(C120, K, sign=-1, o=0, beam_w=runner.SCREEN_BEAM_W, **DB.PRESETS[PRESET])
    a36 = AD.adjudicate(d["plain_idx"], translit=d.get("translit"), pan=pan36)
    a19 = AD.adjudicate(d["plain_idx"], translit=d.get("translit"))
    py_pmax = float(a36["pmax"])
    delta = abs(py_pmax - c_pmax)
    out["py_stage_a_pmax_r36"] = repr(py_pmax)
    out["parity_abs_delta"] = repr(delta)
    out["parity_ok"] = delta <= PARITY_TOL
    out["stage_a"] = {
        "n": a36["n"], "n_skips": d["n_skips"], "ptr_end": d["ptr_end"],
        "r36": {"pmax": a36["pmax"], "preg_name": pan36.registers[a36["preg"]], "z": _z(a36)},
        "r19": {"pmax": a19["pmax"], "preg_name": AD.panel().registers[a19["preg"]], "z": _z(a19)},
        "en": a36["en"], "ioc": a36["ioc"], "mds": a36["mds"], "h2": a36["h2"], "zl": a36["zl"],
        "translit_full": AD.idx_to_trans(d["plain_idx"]),
    }
    if not out["parity_ok"]:
        out["verdict"] = "PARITY-VOID"   # K4: halt, parity is void
        print(json.dumps(out, indent=1))
        return 4

    # ---- 2. hitfn20 three-clause gate on the L=240 hit window (gate of record)
    K = runner.word_stream(seed, runner.L_HIT * 6 + 64)
    dec = H.HitDecode(C=runner.C_HIT, K=K, o=0, preset=PRESET, n_round_adjudicated=10 ** 6)
    v = H.evaluate(dec)
    db = dec._decoded
    adj_b = AD.adjudicate(db["plain_idx"], translit=db.get("translit"))
    out["stage_b"] = {
        "hit": bool(v.hit), "reason": v.reason,
        "clause1_pmax": v.pmax, "clause1_bar": v.bar, "clause1_clears_null": bool(v.clears_null),
        "clause2_recovery": v.recovery, "clause2_ok": bool(v.recovery_ok),
        "clause2_source": v.recovery_source,
        "clause3_heldout": v.heldout_recovery, "clause3_ok": bool(v.heldout_ok),
        "preg": v.preg, "preg_name": v.preg_name,
        "beam_score": v.score, "n": v.n,
        "ioc": adj_b["ioc"], "mds": adj_b["mds"], "h2": adj_b["h2"], "zl": adj_b["zl"],
        "z": _z(adj_b),
    }

    # ---- 3. supplementary panel-R36 at L=240
    b36 = AD.adjudicate(db["plain_idx"], translit=db.get("translit"), pan=pan36)
    sup = {"hitwin_decode_r36": {"pmax": b36["pmax"], "preg_name": pan36.registers[b36["preg"]],
                                 "z": _z(b36)}}
    for p in ("round25/compute-tail", "round33/I1-register-aware-beam", "round34/I1-v3-null"):
        sys.path.insert(0, os.path.join(LP, "analysis", p))
    import beam_v3 as V    # noqa: E402
    import bars_v3 as B    # noqa: E402
    V.set_panel(PANEL_R36)
    pv = V.panel()
    for s in (seed, 35563892):
        Ks = runner.word_stream(s, 240 * 6 + 64)
        dv = V.beam_decode_v3(list(runner.C_HIT), Ks, 1, "panel_max", sign=-1, o=0, beam_w=64,
                              tau=0.0, max_skip=3)
        x = np.asarray(dv["plain_idx"], dtype=np.int64)
        mu, sd, _, _ = pv.cal(len(x))
        z = (pv.raw(x) - mu) / sd
        i = int(z.argmax())
        sup["beam_v3_L240_seed%d" % s] = {"z_max": float(z[i]), "register": pv.registers[i],
                                          "n_skips": dv.get("n_skips")}
    sup["bar_v3_survivor12_L240_keyskip1"] = {
        "N=1e6": B.bar_v3(1e6, 240, "keyskip1", family="survivor12"),
        "N=2^32": B.bar_v3(2 ** 32, 240, "keyskip1", family="survivor12")}
    sup["bar_v3_lp2_L240_keyskip1"] = {
        "N=1e6": B.bar_v3(1e6, 240, "keyskip1"), "N=2^32": B.bar_v3(2 ** 32, 240, "keyskip1")}
    out["supplementary_r36_L240"] = sup

    # ---- 4. decoded sample
    out["decoded_sample_240win_first200"] = AD.idx_to_trans(db["plain_idx"])[:200]
    out["verdict"] = "HIT-TRUE-FLAGGED-FOR-ORACLE" if v.hit else "NOISE-CROSSER"
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), float(sys.argv[2])))
