"""Are the circulating 'page masters' single JPEGs, or JPEG containers with more images after the first EOI?

The community file `The complete story of onion 6.txt` reports onion6.bin as 4 240 957 bytes containing several
JPEGs ("Detected jpg. Begin 0 End 754662 / Begin 754662 End 1467395 ...").  relikd's `pages/0_loss_of_divinity_1.jpg`
has exactly that size.  So at least one file in the circulating page set may be a container, not a page.
"""
import glob
import hashlib
import os

D = r"C:/Users/Admin/AppData/Local/Temp/rel"
SOI = b"\xff\xd8\xff"
EOI = b"\xff\xd9"

rows = []
for p in sorted(glob.glob(os.path.join(D, "*.jpg"))):
    b = open(p, "rb").read()
    n_soi = b.count(SOI)
    first_eoi = b.find(EOI, 2)
    tail = len(b) - (first_eoi + 2) if first_eoi >= 0 else -1
    rows.append((n_soi, tail, len(b), os.path.basename(p), b.count(b"\xff\xd8")))

rows.sort(reverse=True)
print(f"{'soi':>4} {'afterEOI':>9} {'bytes':>9}  file")
for n_soi, tail, size, name, n_raw in rows:
    flag = ""
    if n_soi > 1 or tail > 64:
        flag = "  <-- container / trailing data"
    print(f"{n_soi:>4} {tail:>9} {size:>9}  {name}{flag}")
