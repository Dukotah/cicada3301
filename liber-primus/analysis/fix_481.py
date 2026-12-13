import ast

p = "analysis/lane_481_real_control.py"
s = open(p).read()
old = '    ctrl = list(np.random.default_rng(481).integers(0, 29, size=len(key)))'
new = '''    base = {}
    for rot in range(len(key)):
        seq = (ct - np.asarray([key[(i + rot) % len(key)] for i in range(len(ct))])) % 29
        got = "".join(NAMES[int(x)] for x in seq)
        sm = SequenceMatcher(None, got, true_txt, autojunk=False)
        base[rot] = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(true_txt))
    best_rot = max(base, key=base.get)
    out["fixed_phase"] = dict(rot=int(best_rot), overlap_of_true=round(base[best_rot], 3))
    print("%s fixed phase rot %d: overlap %.3f" % (label, best_rot, base[best_rot]), flush=True)

    ctrl = list(np.random.default_rng(481).integers(0, 29, size=len(key)))'''
assert old in s
s = s.replace(old, new, 1)
open(p, "w").write(s)
ast.parse(s)
print("ok")
