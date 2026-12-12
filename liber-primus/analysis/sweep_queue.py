"""The GPU sweep queue: the three families the deletion-class instrument covers, in order, with gates.

Each family gets the same treatment before its silence is allowed to count: the plant must come back at rank 1 of
4 096, the sweep must resume from its own checkpoint, and the result must be judged against the bar that
instrument computes from its own cells (lane 144's tail correction, not a Gaussian five).  The queue stops the
whole run the moment any family ends above its bar, because that is no longer a negative but a candidate.

Usage:
  python3 analysis/sweep_queue.py --families tex
  python3 analysis/sweep_queue.py --families tex --wait      # idle until no glibc sweep is running
  python3 analysis/sweep_queue.py --status

Resume points are read from each family's checkpoint, so a run interrupted at any point costs only the chunk it
was inside.

The queue as agreed is glibc followed by tex.  py27 is deliberately not in it: the marginal information of a
second full 2^32 sweep of the same hypothesis class is small against about 67 more hours of GPU, while tex is
93.7 per cent done and costs hours.  To add py27 later, run `--families py27`.
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CHUNK = "131072"
N = "1200"

QUEUE = [
    ("glibc", 0, 4294967296, "analysis/gl_vdelete.json", "analysis/gl_vdelete.log"),
    ("tex", 1293840000, 1483228800, "analysis/tex_vdelete_era.json", "analysis/tex_vdelete_era.log"),
    ("py27", 0, 4294967296, "analysis/py27_vdelete.json", "analysis/py27_vdelete.log"),
]


def load(path):
    p = os.path.join(LP, path)
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8"))


def status_line(family, lo, hi, ckpt, log):
    st = load(ckpt)
    if not st:
        return "%-6s not started (%d cells)" % (family, hi - lo)
    done = st.get("next", lo) - lo
    frac = done / max(1, hi - lo)
    bar = st.get("bar")
    best = st.get("best")
    verdict = "running" if frac < 1 else "finished"
    rel = ""
    if bar is not None and best is not None:
        rel = "ABOVE BAR" if best > bar else "below bar"
    return "%-6s %5.2f%%  best %.4f  bar %s  %s  %s" % (
        family, 100.0 * frac, best if best is not None else float("nan"),
        "%.4f" % bar if bar is not None else "n/a", verdict, rel)


def plant_gate(family, log):
    print("[queue] plant gate for %s" % family, flush=True)
    r = subprocess.run([sys.executable, "analysis/lane_gpu_twooffset.py", "plant", family, N],
                       cwd=LP, capture_output=True, text=True)
    tail = (r.stdout or "").strip().splitlines()[-1:] or [""]
    print("[queue] %s" % tail[0], flush=True)
    with open(os.path.join(LP, log), "a", encoding="utf-8") as fh:
        fh.write("[queue] plant %s: %s\n" % (family, tail[0]))
    return "RECOVERED" in tail[0]


def run_family(family, lo, hi, ckpt, log):
    st = load(ckpt)
    if st and st.get("next", lo) >= hi:
        print("[queue] %s already finished; best %.4f bar %.4f" % (family, st.get("best", float("nan")),
                                                                  st.get("bar", float("nan"))), flush=True)
        return 0 if st.get("best", 0) <= st.get("bar", 1) else 2
    if not plant_gate(family, log):
        print("[queue] plant FAILED for %s - family skipped, its silence would be uninterpretable" % family, flush=True)
        return 3
    cmd = [sys.executable, "-u", "analysis/lane_gpu_twooffset.py", "sweep", family, str(lo), str(hi),
           "--ckpt", ckpt, "--chunk", CHUNK, "--n", N]
    print("[queue] running: %s" % " ".join(cmd), flush=True)
    with open(os.path.join(LP, log), "a", encoding="utf-8") as fh:
        fh.write("[queue] start %s %d..%d at %s\n" % (family, lo, hi, st.get("next", lo) if st else lo))
        proc = subprocess.Popen(cmd, cwd=LP, stdout=fh, stderr=subprocess.STDOUT)
        rc = proc.wait()
    print("[queue] %s exited %d" % (family, rc), flush=True)
    return rc


def glibc_sweep_alive():
    r = subprocess.run(["pgrep", "-f", "lane_gpu_twooffset.py sweep glibc"], capture_output=True, text=True)
    return bool(r.stdout.strip())


def wait_for_glibc():
    """idle until the family running now finishes - and stop outright if it ends above its bar"""
    while glibc_sweep_alive():
        st = load("analysis/gl_vdelete.json") or {}
        best, bar = st.get("best"), st.get("bar")
        if best is not None and bar is not None and best > bar:
            print("[queue] glibc is ABOVE BAR (%.4f > %.4f) - stopping instead of queueing tex" % (best, bar),
                  flush=True)
            return 2
        print("[queue] waiting: glibc at %s of %s" % (st.get("next"), st.get("hi")), flush=True)
        time.sleep(120)
    print("[queue] no glibc sweep running any more; continuing with the queue", flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", default="", help="comma separated subset to run, in queue order")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--wait", action="store_true", help="wait until no glibc sweep is running")
    args = ap.parse_args()
    if args.wait and args.families:
        rc = wait_for_glibc()
        if rc:
            return rc
    rows = [q for q in QUEUE if not args.families or q[0] in args.families.split(",")]
    if args.status or not args.families:
        for family, lo, hi, ckpt, log in QUEUE:
            print(status_line(family, lo, hi, ckpt, log), flush=True)
        return 0
    for family, lo, hi, ckpt, log in rows:
        print("[queue] --- %s: %s" % (family, status_line(family, lo, hi, ckpt, log)), flush=True)
        rc = run_family(family, lo, hi, ckpt, log)
        if rc == 2:
            print("[queue] CANDIDATE ABOVE BAR in %s - stopping the queue, nothing else matters" % family, flush=True)
            return 2
        if rc not in (0,):
            print("[queue] %s gave rc %d; continuing" % (family, rc), flush=True)
    for family, lo, hi, ckpt, log in QUEUE:
        print(status_line(family, lo, hi, ckpt, log), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
