"""Lane 408 queue: work through the unsolved blocks one after another, so a shard never idles.

The corrected sweep costs about two and a half hours a page, so a fixed assignment of seven pages to seven shards finishes in
one long stretch while a round-robin queue keeps every shard busy until the list is empty.  This driver takes a shard index
and a total, walks the unsolved blocks in that shard's share, and runs lane_408's sweep for each - resuming any page whose
state file is already part written, and skipping the ones already complete.

Run: python3 analysis/lane_408_queue.py --shard 0 --of 8
"""
import argparse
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
    ap.add_argument("--of", type=int, default=8)
    ap.add_argument("--pool", type=int, default=4000)
    args = ap.parse_args()
    pages = unsolved()[args.shard::args.of]
    print("shard %d of %d: %d pages %s" % (args.shard, args.of, len(pages), pages), flush=True)
    import lane_408_pscreen_sweep as l408
    for p in pages:
        state = os.path.join(HERE, "lane_408_page%d_shard%d.json" % (p, args.shard))
        if os.path.exists(state):
            import json
            st = json.load(open(state))
            if st.get("complete"):
                print("page %d already complete" % p, flush=True)
                continue
        print("=== page %d ===" % p, flush=True)
        sys.argv = ["lane_408", "--page", str(p), "--shard", str(args.shard), "--pool", str(args.pool), "--log-every", "50"]
        try:
            l408.main()
        except Exception as exc:                      # keep the queue alive
            print("page %d failed: %r" % (p, exc), flush=True)
    print("shard %d done" % args.shard, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
