"""The four 2014 256-byte strings (onions 2,3,4 and pp49-51): are they related to each other?"""
import collections
import hashlib
import itertools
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

strings = {}
for name, rows in blocks:
    strings["onion" + name] = bytes(v & 0xFF for r in rows for v in r)
strings["pp49-51"] = open(REPO + "/canon_256.bin", "rb").read()
strings["pp49-51 decpref"] = open(REPO + "/canon_256_decpref.bin", "rb").read()


def H(b):
    c = collections.Counter(b)
    return -sum(v / len(b) * math.log2(v / len(b)) for v in c.values())


for k, v in strings.items():
    print(f"{k:18s} {len(v)} B  entropy {H(v):.3f}  sha {hashlib.sha256(v).hexdigest()[:16]}")

print("\npairwise XOR:")
for a, b in itertools.combinations(strings, 2):
    x = bytes(p ^ q for p, q in zip(strings[a], strings[b]))
    printable = sum(1 for c in x if 32 <= c < 127) / len(x)
    zeros = x.count(0)
    print(f"  {a:18s} ^ {b:18s} entropy {H(x):.3f}  zeros {zeros:3d}  printable {printable:.3f}  "
          f"head {x[:12].hex()}")

print("\npositional structure:")
for k, v in strings.items():
    print(f"  {k:18s} distinct {len(set(v))}/256, min {min(v)}, max {max(v)}, "
          f"mod29 entropy {H(bytes(c % 29 for c in v)):.3f}")
