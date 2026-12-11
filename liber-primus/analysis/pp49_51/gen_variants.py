"""Enumerate the pp49-51 payload variants left by the irreducible I/l ambiguity.

Each contested cell is a bare vertical stroke: the page font renders capital I and
lowercase l with identical ink (h=67-68 px, w=8 px, no dot, no foot), so the printed
page cannot separate them.  I=18 and l=47 differ by exactly 29, so every variant has
the SAME residue stream mod 29 -- the payload is exact as a rune stream.
"""
import os, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
base = bytearray(open(os.path.join(HERE, 'canon_256.bin'), 'rb').read())
# idx -> (value if 'I', value if 'l')
AMB = {25: (198, 227), 165: (18, 47), 175: (18, 47), 182: (167, 138), 199: (47, 18)}
idx = sorted(AMB)
variants = []
for combo in itertools.product(*[AMB[i] for i in idx]):
    b = bytearray(base)
    for i, v in zip(idx, combo): b[i] = v
    variants.append(bytes(b))
for i in idx:
    assert len({v[i] % 29 for v in variants}) == 1, f'mod-29 invariance broken at {i}'
os.makedirs(os.path.join(HERE, 'variants'), exist_ok=True)
for k, v in enumerate(variants):
    open(os.path.join(HERE, 'variants', f'p256_{k:02d}.bin'), 'wb').write(v)
rune = ''.join(chr(0x16A0 + (x % 29)) for x in variants[0])
open(os.path.join(HERE, 'canon_256_mod29_runes.txt'), 'w', encoding='utf-8').write(rune + '\n')
print('variants', len(variants))
print('mod-29 invariant: yes, residue of every contested cell identical across all variants')
print('base hex  ', base.hex()[:48])
print('rune head ', rune[:32])
print('amb cells', {i: AMB[i] for i in idx})
