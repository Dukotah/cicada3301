import ast

p = "analysis/lane_496_fbare_lengths.py"
lines = open(p).read().split("\n")
if not lines[0].startswith('"""'):
    lines[0] = '"""' + lines[0]
s = "\n".join(lines)
open(p, "w").write(s)
ast.parse(s)
print("ok, first line:", s.split("\n")[0][:40])
