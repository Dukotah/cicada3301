import ast

p = "analysis/lane_484_zero_corpus.py"
s = open(p).read()
old = '''    mode = sys.argv[1] if len(sys.argv) > 1 else "corpus"
    if mode == "validate":'''
new = '''    mode = sys.argv[1] if len(sys.argv) > 1 else "corpus"
    rows = out.setdefault("rows", {})
    if mode == "validate":'''
assert old in s
s = s.replace(old, new, 1)
old2 = '''        return 0

    rows = out.setdefault("rows", {})
    pages = l384.m277.parse_master()
    for page in l417.unsolved():'''
new2 = '''        return 0

    pages = l384.m277.parse_master()
    for page in l417.unsolved():'''
assert old2 in s
s = s.replace(old2, new2, 1)
open(p, "w").write(s)
ast.parse(s)
print("ok")
