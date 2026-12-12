"""One-off repair for the escaped newline the heredoc mangled in lane 470."""
P = "analysis/lane_470_fixture_audit.py"
src = open(P, encoding="utf-8").read()
broken = 'fh.write("\n")'
fixed = 'fh.write("\\n")'
n = src.count(broken)
open(P, "w", encoding="utf-8").write(src.replace(broken, fixed))
print("repaired", n)
