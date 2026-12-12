"""Re-base the six-rune shard checkpoints on the two-stage screen.

The seven shards had finished seven pages under the bigram-only screen with keep=300.  That pool cannot hold a true key
at L = 6 (the bar is z 4.9 over 5.9e8 draws and a real key measures 5.4-6.0 on a hundred-rune prefix), so those pages
are not evidence.  This backs the checkpoints up and clears their page results so the re-based run covers all sixty
pages under the pool-plus-quadgram pipeline.
"""
import glob
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    moved = 0
    for path in sorted(glob.glob(os.path.join(HERE, "lane_340_six_keys_shard*.json"))):
        if path.endswith("bigram.json"):
            continue
        state = json.load(open(path, encoding="utf-8"))
        pages = state.get("pages", {})
        if not pages:
            print("empty", os.path.basename(path))
            continue
        backup = path.replace(".json", ".bigram.json")
        if not os.path.exists(backup):
            shutil.copy2(path, backup)
        moved += len(pages)
        state["pages"] = {}
        state["screen"] = "bigram_pool_200k + rune_quadgram_rerank"
        state["rebased"] = True
        json.dump(state, open(path, "w", encoding="utf-8"), ensure_ascii=False)
        print("%s: cleared %d pages (backup %s)" % (os.path.basename(path), len(pages), os.path.basename(backup)))
    print("cleared", moved, "page results")
    return 0


if __name__ == "__main__":
    sys.exit(main())
