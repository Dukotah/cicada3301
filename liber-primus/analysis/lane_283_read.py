import json
import os
import sys

d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lane_283_repeats.json")))
ex = [(p, r) for p, r in d["pages"].items() if r.get("excess")]
print("pages with excess repeats:", [p for p, _ in ex])
for p, r in ex:
    print("page %s: runes %s longest %s null_mean %s p95 %s" % (p, r["runes"], r["longest"], r["null_mean"], r["null_p95"]))
    for x in r["repeats"][:3]:
        print("    gap %s len %s %s" % (x["gap"], x["len"], x["text"]))
print()
for p in ("13", "14"):
    r = d["pages"][p]
    print("page %s: runes %s longest %s null_mean %s p95 %s excess %s" % (p, r["runes"], r["longest"], r["null_mean"], r["null_p95"], r["excess"]))
    for x in r["repeats"]:
        print("    a=%s b=%s gap=%s len=%s %s" % (x["a"], x["b"], x["gap"], x["len"], x["text"]))
