import json
import os
import sys

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(LP, "analysis", "lane_245_pageindex.json"), encoding="utf-8"))
rows = d["mapping"]
dev = [r for r in rows if r["label"] != r["pdf_index"]]
print("pages:", len(rows), "identity:", len(rows) - len(dev), "deviating:", len(dev))
for r in dev:
    print("  pdf %3d -> %s  sim %.3f margin %+.3f"
          % (r["pdf_page"], r["label_file"], r["sim"], r["margin"]))
print()
print("rows with margin < 0.12:")
for r in rows:
    if r["margin"] < 0.12:
        print("  pdf %3d -> %s  sim %.3f margin %+.3f"
              % (r["pdf_page"], r["label_file"], r["sim"], r["margin"]))
