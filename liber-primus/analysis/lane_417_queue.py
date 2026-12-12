"""Lane 417 queue: walk the unsolved blocks through the compiled sweep, one page at a time.

Same round-robin shape as lane 408's queue, but the sweep is lane 417's (cscreen), so a page costs minutes instead of hours.
Pages already finished are skipped through their state file, and a failure on one page does not stop the shard.

The screen itself is configurable, because K-INST-54 measured what it is worth: with --windows 8 the sweep keeps a key
visible at ten per cent dropped runes where the four-window screen loses it, at two and a half times the cost.  A second
campaign therefore runs with its own --tag, so its results sit beside the first instead of on top of them.

Run: python3 analysis/lane_417_queue.py --shard 0 --of 1 --threads 14 [--windows 8 --tag _w8]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_384_phrase_keys as l384  # noqa: E402


def unsolved():
    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    return [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 40]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, required=True)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--threads", type=int, default=3)
    ap.add_argument("--pool", type=int, default=4000)
    ap.add_argument("--chunk", type=int, default=1_000_000)
    ap.add_argument("--windows", type=int, default=4)
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    pages = unsolved()[args.shard::args.of]
    print("shard %d of %d: %d pages %s (windows %d, tag %r)"
          % (args.shard, args.of, len(pages), pages, args.windows, args.tag), flush=True)
    import lane_417_csweep as l417
    for p in pages:
        state = os.path.join(HERE, "lane_417_page%d_shard%d%s.json" % (p, args.shard, args.tag))
        if os.path.exists(state):
            st = json.load(open(state))
            if st.get("complete"):
                print("page %d already complete" % p, flush=True)
                continue
        print("=== page %d ===" % p, flush=True)
        sys.argv = ["lane_417", "--page", str(p), "--shard", str(args.shard), "--of", str(args.of),
                    "--threads", str(args.threads), "--chunk", str(args.chunk), "--pool", str(args.pool),
                    "--windows", str(args.windows), "--tag", args.tag, "--log-every", "20"]
        try:
            l417.main()
        except Exception as exc:                       # keep the queue alive
            print("page %d failed: %r" % (p, exc), flush=True)
    print("shard %d done" % args.shard, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
