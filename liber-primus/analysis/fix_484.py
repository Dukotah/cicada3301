import ast

p = "analysis/lane_484_zero_corpus.py"
s = open(p).read()

old = '''    rows = out.setdefault("rows", {})
    pages = l384.m277.parse_master()
    for page in l417.unsolved():'''

new = '''    if mode == "nulls":
        nulls = out.setdefault("nulls", {})
        pages = l384.m277.parse_master()
        top = sorted(rows.items(), key=lambda kv: -kv[1]["per_window"])[:8]
        for tag, row in top:
            if tag in nulls:
                continue
            page = row["page"]
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            vals = []
            for i in range(3):
                sh = ct.copy()
                np.random.default_rng(8400 + 31 * page + i).shuffle(sh)
                _s, k0 = climb(sh, screen, L, restarts=512)
                _v, _k1 = refine(sh, k0, QLOG, screen)
                vals.append(float(drift_steps(sh, _k1, QLOG, STEPS)[1]) / max(1, len(sh) - 3))
            nulls[tag] = dict(page=int(page), per_window=row["per_window"],
                              null_mean=round(float(np.mean(vals)), 4),
                              null_max=round(float(max(vals)), 4),
                              excess=round(row["per_window"] - max(vals), 4))
            print("nulls page %-3d %7.4f vs shuffle best %7.4f -> excess %+7.4f"
                  % (page, row["per_window"], max(vals), nulls[tag]["excess"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\\n")
        return 0

    rows = out.setdefault("rows", {})
    pages = l384.m277.parse_master()
    for page in l417.unsolved():'''

assert old in s
s = s.replace(old, new, 1)
open(p, "w").write(s)
ast.parse(s)
print("ok")
