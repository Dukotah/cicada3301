"""R51 I1 part 3 rerun: Round 8 SKELETON (C-01; R46-L1-SKELETON-RERUN) with LETTER-COUNT semantics.
Corpus word lengths = Latin-letter counts (tokens [A-Z]+('[A-Z]+)*, apostrophes dropped) instead of wordlen_search's
GP rune counts.  Pattern = LP2's printed lengths from words.py (2,896).  Same corpus glob as R46 arm_skeleton.real(),
same FFT scan (wordlen_search.scan, unchanged), windows full/400/120, slack 0/1, one shuffled-pattern control per text.
Planted control (simplified, in-order regime a only): 20 plants per W in {120, 400}: W consecutive letter-count
lengths of pride.txt from a random word offset; detected = argmax over pride+moby is the planted offset in pride AND
count > max of 5 shuffled-pattern scans.  -> rerun_skeleton.json"""
import os, sys, re, json, time, random, glob
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "round46", "L1-word-loader"))
import numpy as np
import l1lib as G
import words as W
import arm_skeleton as AS
WS = AS.WS
TOK = re.compile(r"[A-Z]+(?:'[A-Z]+)*")


def letter_lengths(text):
    return np.array([len(w.replace("'", "")) for w in TOK.findall(text.upper())], np.int16)


def main():
    t0 = time.time()
    texts = AS.corpus_texts()
    LENS = {n: letter_lengths(t) for n, t in sorted(texts.items())}
    pat_full = np.array(W.lp2().lengths, np.int16)
    out = {"corpus_texts": len(LENS), "corpus_words": int(sum(len(v) for v in LENS.values())), "semantics": "letter counts", "control": {}, "results": []}
    # planted control first
    L2 = {n: LENS[n] for n in ("pride.txt", "moby.txt")}
    for Wn in (120, 400):
        det = 0
        for s in range(20):
            rng = random.Random(5104 + 31 * Wn + s); o = rng.randrange(1000, len(L2["pride.txt"]) - Wn - 1000)
            pat = L2["pride.txt"][o:o + Wn].copy()
            top = (-1, None, None)
            for name, arr in L2.items():
                r = WS.scan(pat, arr, 0); i = int(np.argmax(r))
                if r[i] > top[0]: top = (float(r[i]), name, i)
            nulls = []
            for q in range(5):
                sh = pat.copy(); np.random.default_rng(1000 * s + q).shuffle(sh)
                nulls.append(max(float(WS.scan(sh, arr, 0).max()) for arr in L2.values()))
            det += int(top[1] == "pride.txt" and top[2] == o and top[0] > max(nulls))
        out["control"]["W%d" % Wn] = {"detected": det, "n": 20, "wilson": G.wilson(det, 20)}
        print("control", Wn, det, flush=True)
    rng = np.random.default_rng(3301)
    for W_ in (None, 400, 120):
        pat = pat_full if W_ is None else pat_full[:W_]
        shuf = pat.copy(); rng.shuffle(shuf)
        for slack in (0, 1):
            best, nulls = [], []
            for tn, C in LENS.items():
                s = WS.scan(pat, C, slack)
                if s is None: continue
                sn = WS.scan(shuf, C, slack)
                best.append((float(s.max()), tn, int(s.argmax()))); nulls.append(float(sn.max()))
            best.sort(reverse=True)
            z = (best[0][0] - np.mean(nulls)) / (np.std(nulls) + 1e-9)
            out["results"].append({"window": len(pat), "slack": slack, "best": best[0][0], "text": best[0][1], "offset": best[0][2],
                                   "pct": round(100 * best[0][0] / len(pat), 2), "null_mean": round(float(np.mean(nulls)), 2),
                                   "null_max": max(nulls), "z": round(float(z), 3), "real_beats_all_shuffled": best[0][0] > max(nulls)})
            print(out["results"][-1], "%.0fs" % (time.time() - t0), flush=True)
    out["elapsed_s"] = round(time.time() - t0, 1)
    json.dump(out, open(os.path.join(HERE, "rerun_skeleton.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
