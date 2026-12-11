import json, sys, os
sys.path.insert(0, os.path.abspath('.'))
from gen28 import PhpMT
ref = json.load(open('../../php_ref.json'))
print(f"{'seed':>11} {'mode':<18} {'first mismatch':>14} {'n_ok':>6}")
bad = 0
for blk in ref:
    seed, mode, draws = blk['seed'], blk['mode'], blk['draws']
    m = 'php' if mode == 'MT_RAND_PHP' else 'mt'
    g = PhpMT(seed, m)
    got = [g.mt_rand() for _ in range(len(draws))]
    mm = next((i for i, (a, b) in enumerate(zip(got, draws)) if a != b), None)
    ok = sum(1 for a, b in zip(got, draws) if a == b)
    bad += 0 if mm is None else 1
    print(f"{seed:>11} {mode:<18} {('-' if mm is None else mm):>14} {ok:>6}")
print("\nGATE:", "PASS -- PhpMT matches the real binary bit-exactly for both modes"
      if bad == 0 else f"FAIL in {bad} blocks")
