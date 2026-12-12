"""Pin 03.jpg's interrupter rule exactly: full-page alignment under key DIVINITY, key index carried as state.

Lane 358 shows the corpus's solution is genuine - the first 48 runes read "WELCOME WELCOME PILGRIM TO THE GREAT
JOURNEY TOWARD THE ENDO" with no key drift - and then the alignment breaks at the page's first F.  A greedy walk treats
that as noise; the rule is recoverable only if the key index is carried as state, because a wrong choice of what to do
at one rune shifts every later prediction.  So: dynamic program over (ciphertext position, plaintext position, key
index), where a ciphertext rune may be emitted (predicting plaintext, then advancing the key) or skipped as an
interrupter, under the two candidate key-advance rules.  The rule that aligns the whole 394-rune page exactly is the
page's rule, and its skip set says whether the interrupters are F or something else.  That rule is what the
reconstruction lanes need, and it is currently only known from 14.jpg.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

IDX = m277.IDX
NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
L2I = {n: i for i, n in enumerate(NAMES)}


def to_idx(text):
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(L2I, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(L2I[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def align(ct, pt, kv, f_no_key_advance, sign=-1):
    """dp over (ciphertext index c, plaintext index p, key index j).  skip = interrupter, emit = plaintext rune."""
    n, m, K = len(ct), len(pt), len(kv)
    NEG = -1
    # score[j] is a (n+1) x (m+1) table per key index; we keep one table and the key index in the state triple
    best = {}
    step = {}
    best[(0, 0, 0)] = 0
    order = []
    # process by increasing c+p
    frontier = [(0, 0, 0)]
    seen = {(0, 0, 0)}
    import heapq
    heap = [(0, 0, 0, 0)]
    while heap:
        negs, c, p, j = heapq.heappop(heap)
        s = -negs
        key = (c, p, j)
        if s < best.get(key, NEG):
            continue
        if c < n:
            # skip
            nk = (c + 1, p, j)
            if s > best.get(nk, NEG):
                best[nk] = s
                step[nk] = ("skip", key)
                heapq.heappush(heap, (-s, nk[0], nk[1], nk[2]))
        if c < n and p < m:
            pred = (ct[c] + sign * kv[j]) % 29
            nk = (c + 1, p + 1, (j if (f_no_key_advance and ct[c] == 0) else (j + 1) % K))
            val = s + (1 if pred == pt[p] else 0)
            if val > best.get(nk, NEG):
                best[nk] = val
                step[nk] = ("emit", key, pred)
                heapq.heappush(heap, (-val, nk[0], nk[1], nk[2]))
    ends = [(v, k) for k, v in best.items() if k[0] == n and k[1] == m]
    if not ends:
        return None
    val, key = max(ends)
    path = []
    while key in step:
        s = step[key]
        if s[0] == "skip":
            path.append(("skip", key[0]))
        else:
            path.append(("emit", key[0], s[2]))
        key = s[1]
    path.reverse()
    return val, path


def main():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    page = corpus.page_by_label("03.jpg")
    ct = [IDX[ch] for ch in page["runes"] if ch in IDX]
    solved = json.load(open(os.path.join(m264.LP, "SOLVED-PAGES.json"), encoding="utf-8"))
    rec = next(p for p in solved["pages"] if p["page_label"] == "03.jpg")
    pt = to_idx(rec["plaintext_transliteration"])
    kv = [L2I[ch] for ch in "DIUINITY"]
    out = {"ct": len(ct), "pt": len(pt), "key_values": kv}
    for f_rule in (True, False):
        got = align(ct, pt, kv, f_no_key_advance=f_rule)
        if not got:
            out["rule_f_no_advance=%s" % f_rule] = "no full alignment"
            print("rule f_no_advance=%s: no alignment covering both strings" % f_rule, flush=True)
            continue
        val, path = got
        skips = [i for k, i in [(a[0], a[1]) for a in path] if k == "skip"]
        skip_runes = sorted({NAMES[ct[i]] for i in skips})
        rec_row = {"matched": val, "of_plaintext": len(pt), "interrupters": len(skips),
                   "interrupter_runes": skip_runes, "first_interrupters": skips[:12]}
        out["rule_f_no_advance=%s" % f_rule] = rec_row
        print("rule f_no_advance=%s: matched %d/%d, interrupters %d, runes %s, first %s"
              % (f_rule, val, len(pt), len(skips), skip_runes, skips[:12]), flush=True)
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_359_03_rule.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
