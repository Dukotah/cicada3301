"""One-off: repair the newline literal that a shell heredoc mangled in lane 465."""
import io

P = "analysis/lane_465_transposition_refined.py"
src = open(P, encoding="utf-8").read()
broken = 'fh.write("\n")'
fixed = 'fh.write("\\n")'
n = src.count(broken)
src = src.replace(broken, fixed)
open(P, "w", encoding="utf-8").write(src)
print("repaired", n, "occurrence(s)")
