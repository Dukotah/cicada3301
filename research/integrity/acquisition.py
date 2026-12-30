#!/usr/bin/env python3
"""M04 - Compare acquisition logs and secondary indexes against later inventories.

Offline only. Checks whether Lane A fetch records agree with MANIFEST.json,
_sources.json, the SHA-256 baseline (SHA256.jsonl), the signature timeline and
the G-forensics image register. Malformed log entries and absent digests are
kept visible. No payloads are extracted; committed bytes are hashed directly.

Run:  python research/integrity/acquisition.py
"""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
A = REPO / "corpus" / "A-primary-artifacts"
LOGS = A / "_logs"
INTEGRITY = REPO / "research" / "integrity"
OUT_JSON = INTEGRITY / "acquisition.json"
OUT_MD = INTEGRITY / "ACQUISITION.md"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
LOG_ROW_RE = re.compile(r"^(ok|!!)\s+(\d+)\s+(\d+)\s+(\S+)")


def _load_json(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _sha256_index():
    idx = {}
    for line in (INTEGRITY / "SHA256.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            idx[row["sha256"]] = row["paths"]
    return idx


def _walk_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_strings(v)


def _file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_audit(root=REPO):
    A = root / "corpus" / "A-primary-artifacts"
    LOGS = A / "_logs"
    INTEGRITY = root / "research" / "integrity"

    manifest = _load_json(A / "MANIFEST.json", {})
    items = manifest.get("items", [])
    man_by_path = {i["path"]: i for i in items}
    man_sha = {i.get("sha256") for i in items if i.get("sha256")}
    sources = _load_json(A / "_sources.json", {})
    sha_idx = _sha256_index()

    out = {"milestone": "M04", "generated_by": "research/integrity/acquisition.py",
           "manifest_items": len(items), "sources_entries": len(sources)}

    # 1. MANIFEST <-> _sources.json. _sources keys are bare filenames; resolve
    #    them against committed Lane A files by basename.
    a_files = {p.name: p for p in A.rglob("*") if p.is_file()}
    src_resolved = {k: str(a_files[k].relative_to(A)).replace("\\", "/")
                    for k in sources if k in a_files}
    man_paths = set(man_by_path)
    src_resolved_paths = set(src_resolved.values())
    out["manifest_vs_sources"] = {
        "sources_keys": len(sources),
        "sources_resolved_by_basename": len(src_resolved),
        "sources_unresolved": sorted(set(sources) - set(src_resolved)),
        "resolved_paths_not_in_manifest": sorted(src_resolved_paths - man_paths),
        "manifest_paths_without_source_record": len(man_paths - src_resolved_paths),
        "url_mismatches": [
            p for p in sorted(man_paths & src_resolved_paths)
            if sources.get(Path(p).name, {}).get("source_url")
            != man_by_path[p].get("source_url")
        ][:100],
    }

    # 2. Manifest items: split committed payloads from fetch-only records.
    #    Committed payloads are re-hashed and checked against the item digest
    #    and the M02-A baseline group.
    committed = {"verified": 0, "digest_mismatch": [], "missing_digest_field": 0,
                 "not_in_baseline": []}
    fetch_only = []
    for i in items:
        p, sha = i.get("path"), i.get("sha256")
        repo_file = A / p
        if not repo_file.exists():
            fetch_only.append({"path": p, "sha256": sha,
                               "source_url": i.get("source_url"),
                               "retrieved_utc": i.get("retrieved_utc")})
            continue
        if not sha:
            committed["missing_digest_field"] += 1
            continue
        actual = _file_sha256(repo_file)
        if actual != sha:
            committed["digest_mismatch"].append({"path": p, "manifest": sha,
                                                 "actual": actual})
            continue
        repo_path = f"corpus/A-primary-artifacts/{p}"
        group = sha_idx.get(sha)
        if group is None:
            committed["not_in_baseline"].append({"path": p, "sha256": sha})
        elif repo_path not in group:
            committed["digest_mismatch"].append({"path": p, "manifest": sha,
                                                 "actual": actual,
                                                 "reason": "baseline-path-missing"})
        else:
            committed["verified"] += 1
    out["manifest_payloads"] = {
        "items_total": len(items),
        "payloads_committed": len(items) - len(fetch_only),
        "fetch_records_without_committed_payload": len(fetch_only),
        "fetch_only_by_top_dir": dict(Counter(p["path"].split("/")[0]
                                              for p in fetch_only)),
        "committed": committed,
        "fetch_only_sample": fetch_only[:100],
    }

    # 3. Fetch logs: TSV rows and .log status rows. Error rows stay visible;
    #    other non-empty lines are counted as unparsed noise, not errors.
    tsv_rows, ok_rows, err_rows, unparsed = [], [], [], []
    for f in sorted(LOGS.glob("*.tsv")):
        for ln, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.strip():
                parts = line.split("\t")
                tsv_rows.append({"file": f.name, "line": ln, "path": parts[0],
                                 "url": parts[1] if len(parts) > 1 else "",
                                 "fields": len(parts)})
    for f in sorted(LOGS.glob("*.log")):
        for ln, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            s = line.strip()
            m = LOG_ROW_RE.match(s)
            if m:
                row = {"file": f.name, "line": ln, "status": m.group(1),
                       "http": m.group(2), "bytes": int(m.group(3)), "path": m.group(4)}
                (err_rows if m.group(1) == "!!" else ok_rows).append(row)
            elif s and not s.startswith("manifest:"):
                unparsed.append({"file": f.name, "line": ln, "raw": s[:160]})
    log_paths = ({r["path"] for r in tsv_rows} | {r["path"] for r in ok_rows}
                 | {r["path"] for r in err_rows})
    not_in_manifest = sorted(log_paths - man_paths)
    out["fetch_logs"] = {
        "tsv_rows": len(tsv_rows),
        "log_ok_rows": len(ok_rows),
        "log_error_rows": len(err_rows),
        "unparsed_log_lines": len(unparsed),
        "distinct_paths_referenced": len(log_paths),
        "paths_in_logs_not_in_manifest": len(not_in_manifest),
        "paths_in_logs_not_in_manifest_by_prefix":
            dict(Counter(p.split("/")[0] for p in not_in_manifest)),
        "not_in_manifest_sample": not_in_manifest[:100],
        "manifest_paths_never_in_logs": len(man_paths - log_paths),
        "manifest_never_logged_sample": sorted(man_paths - log_paths)[:100],
        "error_rows": err_rows[:300],
        "unparsed_sample": unparsed[:50],
        "malformed_tsv_rows": [r for r in tsv_rows if r["fields"] < 2][:100],
    }

    # 4. CDX secondary indexes: listings, counted not adjudicated.
    cdx = {}
    for f in sorted(LOGS.glob("cdx_*.txt")):
        rows = [l for l in f.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
        hosts = {l.split()[1].split("/")[2] for l in rows if len(l.split()) > 1}
        cdx[f.name] = {"rows": len(rows), "hosts": sorted(hosts)}
    out["cdx_indexes"] = cdx

    # 5. Signature timeline carried-by files vs committed Lane A tree.
    timeline = _load_json(A / "SIGNATURE-TIMELINE.json", {})
    sigs = timeline.get("distinct_signatures", [])
    carried = set()
    for s in sigs:
        carried.update(s.get("carried_by_files", []))
    carried_missing = sorted(p for p in carried
                             if not (A / p).exists() and p not in man_by_path)
    embedded = {s for s in _walk_strings(timeline) if SHA256_RE.match(s)}
    out["signature_timeline"] = {
        "distinct_signatures": len(sigs),
        "carried_by_files_distinct": len(carried),
        "carried_by_files_missing": carried_missing[:200],
        "embedded_sha256_count": len(embedded),
        "embedded_sha256_in_manifest": len(embedded & man_sha),
        "embedded_sha256_in_baseline": sum(1 for d in embedded if d in sha_idx),
    }

    # 6. G-forensics image register vs committed corpus (hash comparison only).
    targets = _load_json(root / "corpus" / "G-forensics" / "TARGETS.json", [])
    target_digests = {t.get("sha256") for t in targets if t.get("sha256")}
    baseline_digests = set(sha_idx)
    out["forensics_register"] = {
        "targets": len(targets),
        "distinct_digests": len(target_digests),
        "digests_present_in_committed_corpus": len(target_digests & baseline_digests),
        "digests_absent": sorted(target_digests - baseline_digests)[:100],
    }

    return out


def render_report(d):
    mvs = d["manifest_vs_sources"]
    mp = d["manifest_payloads"]
    c = mp["committed"]
    fl = d["fetch_logs"]
    st = d["signature_timeline"]
    fr = d["forensics_register"]
    return "\n".join([
        "# M04 - Acquisition logs against later inventories",
        "",
        "Offline cross-check of Lane A fetch records against `MANIFEST.json`,",
        "`_sources.json`, the SHA-256 baseline, `SIGNATURE-TIMELINE.json` and the",
        "G-forensics image register. No payloads extracted; committed bytes are",
        "re-hashed directly.",
        "",
        "## Counts",
        "",
        f"- Manifest items: **{mp['items_total']}**; `_sources.json` keys: **{mvs['sources_keys']}**",
        f"- Payloads committed under Lane A: **{mp['payloads_committed']}**; fetch records without committed payload: **{mp['fetch_records_without_committed_payload']}**",
        f"- Committed payloads verified (file hash = manifest digest = baseline): **{c['verified']}**",
        f"- Fetch log rows: TSV **{fl['tsv_rows']}**, ok **{fl['log_ok_rows']}**, error **{fl['log_error_rows']}**, unparsed lines **{fl['unparsed_log_lines']}**",
        f"- CDX index files: **{len(d['cdx_indexes'])}**",
        f"- Signature timeline: **{st['distinct_signatures']}** signatures, **{st['carried_by_files_distinct']}** carried-by paths",
        f"- Forensics register: **{fr['targets']}** targets, **{fr['distinct_digests']}** digests",
        "",
        "## Agreement",
        "",
        f"- `_sources.json` keys resolved by basename in Lane A: {mvs['sources_resolved_by_basename']}/{mvs['sources_keys']}; unresolved: {len(mvs['sources_unresolved'])}",
        f"- Resolved source paths absent from manifest: {len(mvs['resolved_paths_not_in_manifest'])}; manifest paths without a source record: {mvs['manifest_paths_without_source_record']}",
        f"- Source-URL mismatches: {len(mvs['url_mismatches'])}",
        f"- Committed payload digest mismatches: {len(c['digest_mismatch'])}; missing digest field: {c['missing_digest_field']}; not in baseline: {len(c['not_in_baseline'])}",
        f"- Fetch-only records by top dir: {mp['fetch_only_by_top_dir']}",
        f"- Log paths absent from manifest: {fl['paths_in_logs_not_in_manifest']} {fl['paths_in_logs_not_in_manifest_by_prefix']}",
        f"- Manifest paths never appearing in logs: {fl['manifest_paths_never_in_logs']}",
        f"- Carried-by files not found: {len(st['carried_by_files_missing'])}",
        f"- Forensics digests absent from committed corpus: {len(fr['digests_absent'])}",
        "",
        "## Limits",
        "",
        "A fetch record without a committed payload means the bytes are not",
        "offline-verifiable in this repository - not that the fetch failed. CDX",
        "files are secondary index listings, counted not adjudicated. Error and",
        "unparsed log rows are preserved verbatim in `acquisition.json`.",
        "",
    ])


def verify_reports(root, data):
    """Compare the original interpretation without overwriting its evidence."""
    directory = root / 'research' / 'integrity'
    if data != json.loads((directory / 'acquisition.json').read_bytes()):
        raise ValueError('recorded M04 JSON differs')
    if render_report(data) != (directory / 'ACQUISITION.md').read_text(encoding='utf-8'):
        raise ValueError('recorded M04 Markdown differs')


def main():
    data = collect_audit(REPO)
    verify_reports(REPO, data)
    print(json.dumps({"manifest_items": data["manifest_payloads"]["items_total"],
                      "payloads_committed": data["manifest_payloads"]["payloads_committed"],
                      "committed_verified": data["manifest_payloads"]["committed"]["verified"],
                      "fetch_only": data["manifest_payloads"]["fetch_records_without_committed_payload"]},
                     indent=2))


if __name__ == "__main__":
    main()
