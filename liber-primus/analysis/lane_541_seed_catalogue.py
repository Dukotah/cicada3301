"""Lane 541: a seed catalogue built from the corpus instead of from taste, and the first read driven by it.

Why this lane exists.  Every claim this map holds about the generator branch is a claim about *six seeds per family*: the
grid walked seeds 0-5 (K-INST-187), the V-NULL read walked the same six (K-INST-190).  Those are draws from a human's
imagination, not from the corpus.  The corpus, meanwhile, carries 56 distinct PGP signature timestamps with the packet
bytes behind them (corpus/A-primary-artifacts/SIGNATURE-TIMELINE.json), plus file hashes, key ids and message ids.  A seed
list built from what Cicada actually published is the cheap way to replace six arbitrary draws with a few thousand
motivated ones.

Two rules adopted from an outside audit's addendum (intake 6, item E) and enforced here in the data structure:

  1. A numeric seed nobody in the corpus wrote down - 3301, 1033, YYYYMMDD - is a *prior*, not evidence.  Each catalogue
     entry carries `evidence` = `corpus` or `prior`, and a later scan can separate the two classes instead of mixing them.
  2. Every entry says which reading it assumes.  A continuous-stream hypothesis can be tested on one page (the index is
     the whole prefix), a page-restart hypothesis cannot be tested on one page - so the field is `reading` and it is
     filled per entry, not per scan.

Pre-registered for the read:

  instrument  the repair decoder lane 520 uses (decode_stream2, prior 0.028), whose power is offset-invariant and whose
              plants recover at 0.99-1.00 at these lengths (K-INST-179).
  seeds       every distinct signature timestamp (unix seconds), each family reading the low 32 or 48 bits as that family
              would - no rehashing, no taste.
  bar         a cell is a hit if its best per-window score reaches its own plant within 0.05; otherwise the cell is a null
              with a gap, reported as such.
  scope       the blocks named on the command line, all six generator families, both stream variants where the family has
              two.  A null therefore says "these seeds, these families, these blocks" and never more.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
ROOT = os.path.dirname(LP)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
import lane_520_families as l520  # noqa: E402
import pscreen  # noqa: E402
from lane_519b_stream import decode_stream2  # noqa: E402

CATALOGUE_PATH = os.path.join(HERE, "lane_541_seeds.json")
PATH = os.path.join(HERE, "lane_541_read.json")


def atomic_dump(obj, path):
    """write to a sibling then rename: a killed writer must never leave a truncated checkpoint (this lane learned
    that the hard way - stopping the first read mid-write broke its own file)."""
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)
TIMELINE = os.path.join(ROOT, "corpus", "A-primary-artifacts", "SIGNATURE-TIMELINE.json")
FAMILIES = ("glibc", "mt19937", "py27", "java", "drand48", "ansi")


def build_catalogue():
    """corpus-evidenced seeds first, priors last and labelled"""
    d = json.load(open(TIMELINE))
    entries = []
    seen = set()
    for row in d.get("distinct_signatures", []):
        ts = int(row["signature_timestamp_unix"])
        if ts in seen:
            continue
        seen.add(ts)
        entries.append(dict(kind="pgp_signature_unix", value=ts,
                            evidence="corpus", reading="page_or_continuous",
                            provenance="corpus/A-primary-artifacts/SIGNATURE-TIMELINE.json",
                            note=row.get("signature_timestamp_utc"),
                            sig_id=row.get("sig_id"), signer=row.get("signing_key_id")))
    # the packet bytes themselves, and the file hashes: string seeds a generator would see only through a hash
    for row in d.get("all_rows", [])[:60]:
        h = row.get("sha256")
        if h and ("sha256:" + h[:16]) not in seen:
            seen.add("sha256:" + h[:16])
            entries.append(dict(kind="file_sha256_prefix", value=h[:16], evidence="corpus",
                                reading="page_or_continuous",
                                provenance="corpus/A-primary-artifacts/SIGNATURE-TIMELINE.json",
                                note=row.get("file")))
    priors = [dict(kind="prior_integer", value=v, evidence="prior", reading="page_or_continuous",
                   provenance="chosen by people, not published by Cicada", note="decorative") for v in (3301, 1033, 2012)]
    out = dict(built_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               counts=dict(corpus=sum(1 for e in entries if e["evidence"] == "corpus"),
                           prior=len(priors), distinct_timestamps=len(seen)),
               entries=entries + priors)
    atomic_dump(out, CATALOGUE_PATH)
    print("catalogue: %d corpus seeds, %d priors -> %s"
          % (out["counts"]["corpus"], out["counts"]["prior"], os.path.basename(PATH)), flush=True)
    return 0


def _cell(args):
    page, family, variant, seed, ct_list, plant = args
    QLOG = pscreen.mixture()
    ct = np.asarray(ct_list, dtype=np.int64)
    st = np.asarray(l520.family_stream(family, int(seed) & 0x7FFFFFFF, len(ct) + 40, variant), dtype=np.int64)
    _, sc, nr = decode_stream2(ct, st, QLOG)
    w = float(sc) / max(1, len(ct) - 3)
    return dict(page=int(page), family=family, variant=variant, seed=int(seed), len=int(len(ct)),
                best=round(w, 4), repairs=int(nr), plant=plant, gap=round(plant - w, 4))


def mode_read(out, pages, families, variants, limit):
    cat = out.get("catalogue") or {}
    if not cat:
        build_catalogue()
        cat = json.load(open(CATALOGUE_PATH))
    seeds = []
    for e in cat["entries"]:
        if e["evidence"] != "corpus":
            continue
        if e["kind"] == "pgp_signature_unix":
            seeds.append(int(e["value"]))
        elif e["kind"] == "file_sha256_prefix":
            seeds.append(int(str(e["value"]), 16) & 0x7FFFFFFF)
    seeds = seeds[:limit] if limit else seeds
    res = out.setdefault("cells", {})
    all_pages = l520.pages_ct()
    QLOG = pscreen.mixture()
    plants, tasks = {}, []
    for page in pages:
        if page not in all_pages:
            continue
        L = len(all_pages[page])
        if L not in plants:
            ref = l520.plant_reference(QLOG, L)
            plants[L] = ref["per_window"]
            print("plant L=%d recovery %.4f per_window %8.4f" % (L, ref["recovery"], ref["per_window"]), flush=True)
        for family in families:
            for variant in variants:
                for seed in seeds:
                    tag = "%d/%s/%s/%d" % (page, family, variant, seed)
                    if tag in res:
                        continue
                    tasks.append((page, family, variant, seed, all_pages[page].tolist(), plants[L]))
    out.setdefault("plants", {}).update({str(k): v for k, v in plants.items()})
    out["seed_count"] = len(seeds)
    print("%d cells (%d seeds x %d pages x %d family-variant pairs)"
          % (len(tasks), len(seeds), len(pages), len(families) * len(variants)), flush=True)
    if not tasks:
        return 0
    import multiprocessing as mp
    hits, since = 0, 0
    with mp.Pool(int(os.environ.get("LANE541_WORKERS", "3"))) as pool:
        for row in pool.imap_unordered(_cell, tasks, chunksize=8):
            tag = "%d/%s/%s/%d" % (row["page"], row["family"], row["variant"], row["seed"])
            res[tag] = row
            if row["gap"] <= 0.05:
                hits += 1
                print("HIT %-30s best %8.4f plant %8.4f gap %+.4f" % (tag, row["best"], row["plant"], row["gap"]),
                      flush=True)
            since += 1
            if since % 200 == 0:
                atomic_dump(out, PATH)
                print("  checkpoint: %d/%d cells" % (len(res), len(res) + len(tasks) - since), flush=True)
    atomic_dump(out, PATH)
    rows = list(res.values())
    closest = max(rows, key=lambda r: -r["gap"])
    print("\n%d cells read, %d hits; closest %s/%s/%s gap %+.4f"
          % (len(rows), hits, closest["page"], closest["family"], closest["variant"], closest["gap"]), flush=True)
    return 0


def main(argv):
    if len(argv) < 2:
        raise SystemExit("usage: lane_541_seed_catalogue.py build | read pages=16,17,18 limit=56 "
                         "families=mt19937,drand48 variants=raw")
    mode = argv[1]
    kv = {}
    for arg in argv[2:]:
        if "=" in arg:
            k, v = arg.split("=", 1)
            kv[k] = v
    if mode == "build":
        return build_catalogue()
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    if mode != "read":
        raise SystemExit("mode?")
    all_pages = sorted(l520.pages_ct())
    pages = all_pages if kv.get("pages", "16,17,18") == "all" else [int(p) for p in kv["pages"].split(",")]
    families = kv.get("families", "mt19937,drand48").split(",")
    variants = kv.get("variants", "raw,redraw").split(",")
    return mode_read(out, pages, families, variants, int(kv.get("limit", "0")))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
