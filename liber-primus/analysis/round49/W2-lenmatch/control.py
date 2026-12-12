"""R49-W2 positive control: LP1's printed word lengths must be found, as a long exact run, inside the known English
of the solved 'A WARNING' page embedded in unrelated filler text (Self-Reliance), using run.py's tokenizer."""
import json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "analysis", "round45", "W1-spaces")); import w1lib as W
WARN = ("A WARNING BELIEVE NOTHING FROM THIS BOOK EXCEPT WHAT YOU KNOW TO BE TRUE TEST THE KNOWLEDGE FIND YOUR TRUTH "
        "EXPERIENCE YOUR DEATH DO NOT EDIT OR CHANGE THIS BOOK OR THE MESSAGE CONTAINED WITHIN EITHER THE WORDS OR "
        "THEIR NUMBERS FOR ALL IS SACRED")
filler = W.clean_text(open(os.path.join(LP, "data", "keys", "self_reliance.txt"), encoding="utf-8", errors="ignore").read())
t = filler[:20000] + " " + WARN + " " + filler[20000:40000]
b = [len(W.to_runes(m.group().replace("'", ""))) for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*", t)]
b = [x for x in b if x]
a = [w["len"] for w in W.load_lp1()[1]]
K = 14
best = 0
for i in range(len(a) - K + 1):
    for j in range(len(b) - K + 1):
        if a[i:i + K] == b[j:j + K]:
            e = K
            while i + e < len(a) and j + e < len(b) and a[i + e] == b[j + e]:
                e += 1
            best = max(best, e)
res = dict(control="LP1 printed lengths vs known A-WARNING English embedded in filler", longest_run=best,
           warning_words=len(WARN.split()), passed=best >= 30)
json.dump(res, open(os.path.join(HERE, "control.json"), "w"), indent=1); print(res)
