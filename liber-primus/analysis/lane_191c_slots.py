import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
RS = set("ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ")
txt = open(os.path.join(HERE, '..', 'data', 'krisyotam_runes.txt'), encoding='utf-8').read()
for i, chunk in enumerate(txt.split('%')):
    lines = [''.join(ch for ch in l if ch in RS) for l in chunk.strip().splitlines()]
    lines = [l for l in lines if l]
    n = sum(len(l) for l in lines)
    first = lines[0][:14] if lines else ''
    print(f"slot {i:2d}: {len(lines):2d} lines {n:5d} runes  head {first}")
