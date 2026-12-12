"""One command that says where every lane stands: pages, keys, seeds, gates and the GPU.

Nothing here is evidence; it is the thing I read before deciding what to do next, so that "is it still moving" is a
command rather than an impression.  Reads the lanes' own checkpoints and logs, plus nvidia-smi, and prints one line
per lane with the health signals the map insists on (log mtime, checkpoint movement) rather than process aliveness.
"""
import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}


def load(path):
    p = os.path.join(LP, path)
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def age(path):
    p = os.path.join(LP, path)
    if not os.path.exists(p):
        return None
    return time.time() - os.path.getmtime(p)


def lane_319():
    st = load("analysis/lane_319_five_keys.json") or {}
    pages = st.get("pages") or {}
    total = len([n for n, t in enumerate(_master(), start=1) if n not in CLEARTEXT and len(t) >= 40])
    ctl = ((st.get("controls") or {}).get("five_key_round_trip") or {})
    pairs = st.get("pair_hits")
    a = age("analysis/lane_319.log")
    print("lane 319  L=5  pages %d/%d  control rank %s overlap %s  pairs %s  log age %s"
          % (len(pages), total, ctl.get("rank_of_true_key"), ctl.get("best_overlap"),
             pairs if pairs is not None else "(not written yet)", _fmt_age(a)))


def _master():
    import lane_277_master_gpos as m277
    return m277.parse_master()


def lane_340():
    files = sorted(glob.glob(os.path.join(HERE, "lane_340_six_keys_shard*.json")))
    done, pages = set(), []
    for f in files:
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        for k, v in (d.get("pages") or {}).items():
            if k not in done:
                done.add(k)
                pages.append((k, v))
    total = len([n for n, t in enumerate(_master(), start=1) if n not in CLEARTEXT and len(t) >= 40])
    ages = [age("analysis/lane_340_shard%d.log" % i) for i in range(7)]
    worst = max([a for a in ages if a is not None], default=None)
    best = min(pages, key=lambda kv: kv[1]["score"], default=None)
    hits = [(k, v["cert"]["pairs"]) for k, v in pages if v["cert"]["pairs"] > 0]
    print("lane 340  L=6  pages %d/%d  shards %d  worst log age %s  best %s  pair hits %s"
          % (len(done), total, len(files), _fmt_age(worst),
             ("page %s key %s score %.4f" % (best[0], best[1]["key"], best[1]["score"])) if best else "none yet",
             hits if hits else "none"))


def queue():
    for family, ck, log in (("glibc", "analysis/gl_vdelete.json", "analysis/gl_vdelete.log"),
                            ("tex", "analysis/tex_vdelete_era.json", "analysis/tex_vdelete_era.log")):
        st = load(ck) or {}
        if not st:
            print("queue %-6s not started" % family)
            continue
        lo, hi, nxt = st.get("lo", 0), st.get("hi", 1), st.get("next", 0)
        print("queue %-6s %5.2f%%  best %.4f  bar %.4f  %s  log age %s"
              % (family, 100.0 * (nxt - lo) / max(1, hi - lo), st.get("best", float("nan")),
                 st.get("bar", float("nan")),
                 "below bar" if (st.get("bar") is not None and st.get("best", 0) <= st["bar"]) else "ABOVE BAR",
                 _fmt_age(age(log))))


def gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader"],
                             capture_output=True, text=True).stdout.strip()
    except Exception as e:
        out = "nvidia-smi unavailable: %s" % e
    print("gpu      %s" % out)


def _fmt_age(a):
    if a is None:
        return "no log"
    if a < 120:
        return "%ds" % a
    if a < 7200:
        return "%dm" % (a / 60)
    return "%.1fh" % (a / 3600)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    lane_319()
    lane_340()
    queue()
    gpu()
