"""E-02's window-permutation scan, applied to the whole 256-byte payload family (onions 2, 3, 4 and pp49-51)."""
import math
import re

DOC = r"C:/Users/Admin/AppData/Local/Temp/titan/docs/The 256 byte strings aren't magic squares.txt"
REPO = r"C:/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis/pp49_51"

txt = open(DOC, encoding="utf-8", errors="replace").read()
blocks, current = [], None
for ln in txt.splitlines():
    m = re.match(r"^\s*onion\s*(\d+)\s*$", ln, re.I)
    if m:
        current = (m.group(1), [])
        blocks.append(current)
        continue
    if current is None:
        continue
    vals = re.findall(r"\b(\d{1,3})\b", ln)
    if len(vals) >= 16:
        current[1].append([int(v) for v in vals[:16]])

fam = {"onion" + n: bytes(v & 0xFF for r in rows for v in r) for n, rows in blocks}
fam["pp49-51"] = open(REPO + "/canon_256.bin", "rb").read()


def scans(b):
    hits = []
    for w in (29, 55, 56):
        target = list(range(w))
        for off in range(len(b) - w + 1):
            win = b[off:off + w]
            if sorted(win) == target:
                hits.append((w, off, "raw"))
            if sorted(x % 29 for x in win) == target:
                hits.append((w, off, "mod29"))
            if sorted(x & 63 for x in win) == target and w == 56:
                hits.append((w, off, "low6"))
        nwin = len(b) - w + 1
        per = math.exp(math.lgamma(w + 1) - w * math.log(w))
        print(f"   width {w:2d}: {nwin:3d} windows x 3 readings, expected hits {nwin * per * 3:.1e}")
    return hits


for name, b in fam.items():
    print(f"{name}: {len(b)} bytes")
    hits = scans(b)
    print("   permutations found:", hits if hits else "none")
