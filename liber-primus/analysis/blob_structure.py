"""Are the unidentified paste blobs output of a generator we sweep?  Cheap structural tests."""
import binascii, re, sys
PB = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/corpus/C-community/forums/pastebin"
HEXRUN = re.compile(r"[0-9a-fA-F\s]{400,}")

def words32(b, off=0):
    return [int.from_bytes(b[off+i:off+i+4], "big") for i in range(0, len(b)-off-3, 4)]

def lcg_fit(w, M=1<<32):
    """Test whether consecutive words satisfy x_{n+1} = a*x_n + c (mod 2^32) for some fixed a, c."""
    for i in range(len(w)-3):
        d1 = (w[i+1]-w[i]) % M; d2 = (w[i+2]-w[i+1]) % M
        if d1 == 0:
            continue
        # solve a from d2 = a*d1 (d1 must be invertible mod 2^32, i.e. odd)
        if d1 % 2 == 0:
            continue
        inv = pow(d1, -1, M)
        a = (d2*inv) % M
        c = (w[i+1] - a*w[i]) % M
        ok = all((a*w[k]+c) % M == w[k+1] for k in range(max(0,i-2), min(len(w)-1, i+40)))
        if ok:
            return a, c, i
    return None

for pid in ("jg43u3SD","PyK69UXg","HujYhwFJ","drrnsPqw","pTTaeKGF","1sz7KL64","W74yJ2Gd"):
    try:
        txt = open("%s/%s.body" % (PB, pid), "rb").read().decode("utf-8","replace")
    except FileNotFoundError:
        continue
    m = HEXRUN.search(txt)
    if not m:
        continue
    h = "".join(c for c in m.group(0) if c in "0123456789abcdefABCDEF")
    if len(h) % 2: h = h[:-1]
    b = binascii.unhexlify(h)
    w = words32(b)
    fit = lcg_fit(w) if len(w) > 10 else None
    w16 = [int.from_bytes(b[i:i+2],"big") for i in range(0,len(b)-1,2)]
    print("%-10s %6d B  words32 %5d  LCG fit: %s" % (pid, len(b), len(w), fit))
    print("           first 8 words32 %s" % [hex(x) for x in w[:8]])
    print("           first 8 words16 %s" % w16[:8])
    diffs = sorted(set((w[i+1]-w[i]) % (1<<32) for i in range(min(200,len(w)-1))))
    print("           distinct consecutive differences in the first 200: %d" % len(diffs))
