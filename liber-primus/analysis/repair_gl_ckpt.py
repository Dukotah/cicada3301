"""Repair the glibc checkpoint after the GPU wedged: roll back the poisoned chunk instead of believing it.

At 80 814 080 seeds the sweep's own log reports best 0.0000 with an all-cells null sd of 0.2518 - fifteen times the
0.0167 every healthy chunk gives - and 41 494 cells above z = 6 where a healthy chunk gives 22.  A score of
exactly zero is not a decryption, it is the kernel returning nothing: the GPU process had already stopped
advancing (log mtime twenty-two minutes stale, nvidia-smi at 0% utilisation), which is exactly the silent death
K-INST-14 describes.

So this restores the checkpoint to the last healthy chunk: next back to 80 683 008 so the poisoned chunk is
re-scanned, best and best_seed back to the last real values, the false flag dropped, and the bar recomputed from
the healthy null.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CK = os.path.join(HERE, "gl_vdelete.json")

with open(CK, encoding="utf-8") as fh:
    st = json.load(fh)

print("before:", {k: st.get(k) for k in ("next", "best", "best_seed", "bar", "null_sd")},
      "flags", len(st.get("flags") or []))

GOOD_NEXT = 80683008
GOOD_BEST = -3.4634
GOOD_SEED = 67687085

st["next"] = GOOD_NEXT
st["best"] = GOOD_BEST
st["best_seed"] = GOOD_SEED
# the false flag is the one at a seed inside the poisoned chunk
st["flags"] = [f for f in (st.get("flags") or []) if abs(f.get("score", 0)) > 1e-9]
gmed, gsd = st.get("null_median_all"), st.get("null_sd_all")
# the poisoned chunk overwrote these too: every healthy chunk of this family gives -3.5827 +- 0.0167, and a null sd
# of 0.2518 is the wedge itself, so the healthy values are restored rather than inherited
gmed, gsd = -3.5827, 0.0167
zN = 3.2 + math.log(max(2, GOOD_NEXT)) / 3.0
st["null_median_all"], st["null_sd_all"] = gmed, gsd
st["bar"] = gmed + gsd * zN
st["corrupted_chunk_rolled_back"] = {"at": 80814080, "signature": "best exactly 0.0000, null sd 0.2518, z>6 cells 41494"}
json.dump(st, open(CK, "w", encoding="utf-8"))
print("after :", {k: st.get(k) for k in ("next", "best", "best_seed", "bar", "null_sd")},
      "flags", len(st.get("flags") or []))
sys.exit(0)
