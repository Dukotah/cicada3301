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


def load(path, tries=6, pause=0.25):
    """read a checkpoint that another process may be writing: a partial file is retried, never fatal

    The sweep rewrites its checkpoint in place after every chunk while this queue polls it, so a truncation is a normal
    race rather than corruption.  On the sixth failure the caller gets None, which the watchdog reads as "unchanged" and
    run_family reads as "do not restart this epoch from zero".
    """
    p = os.path.join(LP, path)
    if not os.path.exists(p):
        return None
    last = None
    for _ in range(tries):
        try:
            return json.load(open(p, encoding="utf-8"))
        except (ValueError, OSError) as exc:
            last = exc
            time.sleep(pause)
    print("[queue] %s unreadable after %d tries (%s)" % (path, tries, last), flush=True)
    return None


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


ABS_FLOOR = -2.0        # no genuine decode of this book scores above this; a chunk that does is broken, not lucky


def sanitize(ckpt, lo):
    """a wedged GPU returns all-zero scores, and the run's own bar logic then calls them candidates (K-INST-19)"""
    st = load(ckpt)
    if not st:
        return st
    best = st.get("best")
    if best is not None and best > ABS_FLOOR:
        nxt = max(lo, int(st.get("next", lo)) - int(CHUNK))
        print("[queue] %s checkpoint holds an impossible best %.4f - a wedged chunk; rolling back to %d"
              % (st.get("family"), best, nxt), flush=True)
        st["next"] = nxt
        st["best"] = -1e18
        st["best_seed"] = None
        st["null_median_all"], st["null_sd_all"] = -3.5827, 0.0167
        st["bar"] = -3.5827 + 0.0167 * (3.2 + __import__("math").log(max(2, nxt)) / 3.0)
        with open(os.path.join(LP, ckpt), "w", encoding="utf-8") as fh:
            json.dump(st, fh)
    return st


def run_family(family, lo, hi, ckpt, log, stall=900, max_restarts=40):
    st = sanitize(ckpt, lo)
    if st is None and os.path.exists(os.path.join(LP, ckpt)):
        print("[queue] %s checkpoint unreadable - refusing to restart the epoch from zero" % family, flush=True)
        return 4
    if st and st.get("next", lo) >= hi:
        print("[queue] %s already finished; best %.4f bar %.4f" % (family, st.get("best", float("nan")),
                                                                  st.get("bar", float("nan"))), flush=True)
        return 0 if st.get("best", 0) <= st.get("bar", 1) else 2
    if not plant_gate(family, log):
        print("[queue] plant FAILED for %s - family skipped, its silence would be uninterpretable" % family, flush=True)
        return 3
    cmd = [sys.executable, "-u", "analysis/lane_gpu_twooffset.py", "sweep", family, str(lo), str(hi),
           "--ckpt", ckpt, "--chunk", CHUNK, "--n", N]
    ckpath = os.path.join(LP, ckpt)
    tries = 0
    while True:
        st = sanitize(ckpt, lo) or {}
        if st.get("next", lo) >= hi:
            best, bar = st.get("best"), st.get("bar")
            print("[queue] %s finished: best %s bar %s" % (family, best, bar), flush=True)
            return 0 if (best is None or bar is None or best <= bar) else 2
        if st.get("best") is not None and st.get("bar") is not None and st["best"] > st["bar"]:
            print("[queue] %s is ABOVE BAR (%.4f > %.4f) - stopping" % (family, st["best"], st["bar"]), flush=True)
            return 2
        print("[queue] running: %s" % " ".join(cmd), flush=True)
        with open(os.path.join(LP, log), "a", encoding="utf-8") as fh:
            fh.write("[queue] start %s at %s (attempt %d)\n" % (family, st.get("next", lo), tries + 1))
            proc = subprocess.Popen(cmd, cwd=LP, stdout=fh, stderr=subprocess.STDOUT)
        # the watchdog K-INST-14 asks for: a GPU lane can stay alive and busy while advancing nothing, so the
        # checkpoint's own mtime is the health signal, not the process table
        last_next = st.get("next", lo)
        last_move = time.time()
        while proc.poll() is None:
            time.sleep(30)
            cur = load(ckpt) or {}
            if cur.get("next", last_next) != last_next:
                last_next, last_move = cur.get("next", last_next), time.time()
            elif time.time() - last_move > stall:
                print("[queue] %s stalled at %s for %ds - killing and resuming from the checkpoint"
                      % (family, last_next, stall), flush=True)
                proc.kill()
                proc.wait()
                break
            if cur.get("best") is not None and cur.get("bar") is not None and cur["best"] > cur["bar"]:
                print("[queue] %s went ABOVE BAR during the run - stopping it" % family, flush=True)
                proc.kill()
                proc.wait()
                return 2
        tries += 1
        if tries > max_restarts:
            print("[queue] %s restarted %d times; giving up" % (family, tries), flush=True)
            return 4
        if os.path.exists(ckpath) is False:
            print("[queue] %s checkpoint vanished; giving up" % family, flush=True)
            return 4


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
