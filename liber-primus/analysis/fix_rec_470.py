"""Fix rec_470: no conditional artefact, the real result file, and the += bug that keeps creeping in."""
import ast

P = "analysis/rec_470.py"
s = open(P, encoding="utf-8").read()
s = s.replace(
    'verdict="negative", artifact="analysis/lane_512b_payload_stability.json"\n         if False else "analysis/lane_512b_payload_stability.py"),',
    'verdict="negative", artifact="analysis/lane_512b_payload_stability.py"),')
s = s.replace('            cmd + [', '            cmd += [')
open(P, "w", encoding="utf-8").write(s)
json_lines = None
ast.parse(open(P, encoding="utf-8").read())
print("patched")
