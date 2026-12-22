"""Bundle every lane output into results.json (run aggregate.py first).   python -X utf8 finalize.py"""
import json
import os

H = os.path.dirname(os.path.abspath(__file__))


def ld(f):
    p = os.path.join(H, f)
    return json.load(open(p)) if os.path.exists(p) else None


sw = ld("sweep_results.json") or {}
res = dict(
    lane="round50/L1-spacegen", date="2026-12-21",
    phaseA=ld("phaseA.json"), phaseA_prose_calibration=ld("phaseA2.json"),
    generator_validation=ld("validate_gens.json"),
    positive_control_iid=ld("plant_results.json")["total"],
    positive_control_unshuffle=ld("shuffle_plant.json"),
    sweep=sw,
    crossers=sw.get("crossers", []),
)
json.dump(res, open(os.path.join(H, "results.json"), "w"), indent=1)
print("crossers:", len(res["crossers"]))
