"""Preimage hunt for the three onion 256-byte strings (Campaign IX did this only for the pp49-51 payload)."""
import hashlib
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

SEEDS = [
    "AN END", "A WARNING", "SOME WISDOM", "A KOAN", "WELCOME", "PILGRIM", "DIVINITY",
    "FIRFUMFERENFE", "LIBER PRIMUS", "LIBER PRIMVS", "CICADA 3301", "3301", "INSTAR",
    "EMERGENCE", "THE PRIMES ARE SACRED", "THE GREAT JOURNEY", "welcomepilgrimtothegreat",
    "BELIEVE", "CONSUMPTION", "PRESERVATION", "ADHERENCE", "CREATION", "PARABLE",
    "THE WAY", "SOME WISDOM IS LOST", "CONSUMPTION IS SACRED", "THEY ARE THEMSELVES NOTHING",
    "WE ARE THE SHADOWS", "THE TREE OF LIFE", "CIRCUMFERENCE", "THE SACRED BOOK",
    "845145127", "761", "1033", "2014", "ONION", "THE SEVEN", "SELF", "SACRIFICE",
]
ALGOS = {
    "sha512": lambda b: hashlib.sha512(b).digest(),
    "sha3_512": lambda b: hashlib.sha3_512(b).digest(),
    "blake2b64": lambda b: hashlib.blake2b(b, digest_size=64).digest(),
    "sha256": lambda b: hashlib.sha256(b).digest(),
    "sha3_256": lambda b: hashlib.sha3_256(b).digest(),
    "blake2b32": lambda b: hashlib.blake2b(b, digest_size=32).digest(),
    "sha1": lambda b: hashlib.sha1(b).digest(),
    "md5": lambda b: hashlib.md5(b).digest(),
}

hits = []
tested = 0
for s in SEEDS:
    variants = {s, s.upper(), s.lower(), s.replace(" ", ""), s.lower().replace(" ", ""),
                s.title(), s + "\n", s.upper() + "\n"}
    for v in variants:
        b = v.encode()
        for name, f in ALGOS.items():
            d = f(b)
            tested += 1
            for k, blob in fam.items():
                if d in blob:
                    hits.append((k, v, name, d.hex()[:16]))
print(f"{len(SEEDS)} seeds x {len(ALGOS)} algorithms x variants = {tested} digests, tested against 4 strings")
print("hits:", hits if hits else "none")
print("half of them are 32-byte digests, so a 32-byte substring match anywhere would also have been caught")
