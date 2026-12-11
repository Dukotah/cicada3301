"""Machine ledger behind the LP2 map: `analysis/map-ledger.jsonl`.

Why this exists
---------------
The hand-written map (`docs/LP2-KNOWN-MAP.md`) answered "what do we know", but a
conclusion only reached it if someone remembered to edit prose, so knowledge
drifted out of it and dead ends got re-walked. Here the map is *generated*:
claim and experiment records are appended, `docs/MAP-STATE.md` is rebuilt from
them, and nothing is deleted — a corrected claim keeps its id and gains a
`superseded` epistemic state plus a machine `supersedes` edge.

The schema follows the knowledge-graph convention of `mak777uh/marfagenez`
(`kg/claims.jsonl`): every claim carries `epistemic`, `provenance`, an
`evidence` list whose entries pin a **source file with its sha256** and a
`strength`, and a `relations` list. A generated INDEX states the frontier: how
many claims have no evidence, how many artifacts drifted since the claim was
made, and how many refuted claims are still cited.

Record one experiment at the end of its lane script:

    import map_ledger
    exp = map_ledger.record_experiment(
        "EXP-205-SEGMENTATION",
        question="Does a line break in the transcription split a word?",
        method="apply rule A to the solved PARABLE page and count artefacts",
        result="20 tokens, 0 single-rune; naive split gives 3518 tokens / 14.35%",
        verdict="pass",
        artifacts=["analysis/lane_205_corpus_segmentation.py"],
    )
    map_ledger.record_claim(
        "K-COR-12",
        "A line break splits a word and carries no marker in either transcription",
        detail="...",
        epistemic="settled",
        evidence=["analysis/lane_205_corpus_segmentation.py"],
        experiment=exp,
        section="1. Corpus and transcription",
    )

Shell:

    python3 analysis/map_ledger.py migrate     # import the hand-written map once
    python3 analysis/map_ledger.py build       # regenerate docs/MAP-STATE.md
    python3 analysis/map_ledger.py check       # ids, statuses, missing files, sha256 drift
    python3 analysis/map_ledger.py frontier    # what has no evidence / drifted / cited after refutation
    python3 analysis/map_ledger.py repeat      # rejected or bounded: do not redo these
    python3 analysis/map_ledger.py open        # what is still alive
    python3 analysis/map_ledger.py search pad  # grep the whole ledger
"""
from __future__ import annotations

import argparse
import datetime
import glob
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
MAP = os.path.join(ROOT, "docs", "LP2-KNOWN-MAP.md")
STATE = os.path.join(ROOT, "docs", "MAP-STATE.md")

EPISTEMIC = ("established", "bounded", "open", "superseded", "unverified")
# The hand-written map says `settled` for what the graph convention calls `established`; accept both
# so a lane can quote the map's own word instead of translating it in its head.
EPISTEMIC_ALIAS = {"settled": "established"}
VERDICTS = ("pass", "fail", "inconclusive", "negative")
ID_RE = re.compile(r"^(K-[A-Z]{2,4}-\d{2}|EXP-[A-Z0-9-]+)$")
DEFAULT_SECTION = "0. Recorded by experiments"
PATH_RE = re.compile(r"`([^`]+)`")


# ------------------------------------------------------------------------ io
def load(path=LEDGER):
    if not os.path.exists(path):
        return []
    records = []
    with io.open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except ValueError as error:
                raise SystemExit("map-ledger.jsonl:%d is not JSON: %s" % (number, error))
    return records


def _append(record, path=LEDGER):
    with io.open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _today():
    return datetime.date.today().isoformat()


def _sha256(relative):
    absolute = os.path.join(ROOT, relative)
    if not os.path.isfile(absolute):
        return None
    digest = hashlib.sha256()
    with open(absolute, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _ids(records=None):
    return {r["id"] for r in (records if records is not None else load())}


# ------------------------------------------------------------------- writing
def record_experiment(exp_id, question, method, result, verdict, artifacts=(), lane=None):
    """Append one run, including the negative ones. Returns the record."""
    if not exp_id.startswith("EXP-"):
        raise ValueError("experiment id must start with EXP-, got %r" % exp_id)
    if verdict not in VERDICTS:
        raise ValueError("verdict %r not in %s" % (verdict, ", ".join(VERDICTS)))
    if exp_id in _ids():
        raise ValueError("%s already recorded; experiments are append-only, use a new id" % exp_id)
    record = {
        "id": exp_id,
        "kind": "experiment",
        "question": question,
        "method": method,
        "result": result,
        "verdict": verdict,
        "artifacts": [{"source": a, "sha256": _sha256(a)} for a in artifacts],
        "lane": lane,
        "created_at": _today(),
    }
    _append(record)
    return record


def record_claim(claim_id, text, detail="", epistemic="established", evidence=(), experiment=None,
                 section=DEFAULT_SECTION, lane=None, supersedes=None):
    """Append one claim. Evidence entries are pinned to a file hash at record time."""
    if not claim_id.startswith("K-"):
        raise ValueError("claim id must look like K-XXX-00, got %r" % claim_id)
    epistemic = EPISTEMIC_ALIAS.get(epistemic, epistemic)
    if epistemic not in EPISTEMIC:
        raise ValueError("epistemic %r not in %s" % (epistemic, ", ".join(EPISTEMIC)))
    if claim_id in _ids():
        raise ValueError(
            "%s already in the ledger; append a new id and mark the old one superseded" % claim_id)
    entries = []
    for item in evidence:
        if isinstance(item, dict):
            entries.append(item)
            continue
        entries.append({"kind": "file", "source": item, "sha256": _sha256(item),
                        "strength": "artifact named by the lane"})
    if not entries and epistemic != "unverified":
        raise ValueError("%s has no evidence; only epistemic=unverified may omit it" % claim_id)
    relations = []
    if supersedes:
        relations.append({"type": "supersedes", "target": supersedes})
        _mark_superseded(supersedes, claim_id)
    if experiment:
        relations.append({"type": "produced_by", "target": experiment})
    record = {
        "id": claim_id,
        "kind": "claim",
        "text": text,
        "detail": detail,
        "epistemic": epistemic,
        "provenance": "lane" if experiment else "manual",
        "evidence": entries,
        "relations": relations,
        "section": section,
        "lane": lane,
        "created_at": _today(),
    }
    _append(record)
    return record


def _rewrite(records):
    tmp = LEDGER + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    os.replace(tmp, LEDGER)


def _mark_superseded(old_id, new_id):
    """Retire a claim in place.

    This and `attach` are the only two in-place edits allowed: the fact stays,
    its status changes, and the pointer to the replacement stays machine-readable.
    """
    records = load()
    for record in records:
        if record["id"] == old_id and record.get("kind") == "claim":
            record["epistemic"] = "superseded"
            record.setdefault("relations", []).append({"type": "superseded_by", "target": new_id})
            record["updated_at"] = _today()
    _rewrite(records)


def attach(claim_id, evidence, replace=False):
    """Pin (or replace) the evidence of an existing claim, hashing what exists now.

    Used when a claim was migrated without an artifact, or when the artifact a
    claim points at is a log that a live run keeps changing: pin the script that
    produced it, not the growing log.
    """
    records = load()
    found = False
    for record in records:
        if record["id"] != claim_id or record.get("kind") != "claim":
            continue
        found = True
        entries = [] if replace else list(record.get("evidence", []))
        for item in evidence:
            matches = glob.glob(os.path.join(ROOT, item))
            exact = os.path.isfile(os.path.join(ROOT, item))
            entries.append({
                "kind": "file" if exact else "glob",
                "source": item,
                "sha256": _sha256(item) if exact else None,
                "strength": "attached by hand",
            })
        record["evidence"] = entries
        record["updated_at"] = _today()
    if not found:
        raise SystemExit("no claim %s in the ledger" % claim_id)
    _rewrite(records)
    return claim_id


def promote(claim_id, to, reason, evidence=None):
    """Change a claim's status in place, with the reason written into the record.

    Needed because the migration left most records `unverified` even where the number
    they quote is sitting in an artifact: without a way to promote them, an audit can
    only ever add new claims beside the old ones and the register keeps listing work
    that is in fact done. As with `_mark_superseded`, the fact stays and only its
    status moves -- and the reason is appended, so a later reader sees why.
    """
    if to not in ("established", "bounded", "open", "unverified", "superseded"):
        raise SystemExit("unknown status %r" % to)
    records = load()
    found = False
    for record in records:
        if record["id"] != claim_id or record.get("kind") != "claim":
            continue
        found = True
        was = record.get("epistemic")
        record["epistemic"] = to
        note = "[promoted %s -> %s %s] %s" % (was, to, _today(), reason)
        record["detail"] = (record.get("detail", "") + " · " + note).strip(" ·")
        if evidence:
            entries = list(record.get("evidence", []))
            for item in evidence:
                exact = os.path.isfile(os.path.join(ROOT, item))
                entries.append({
                    "kind": "file" if exact else "glob",
                    "source": item,
                    "sha256": _sha256(item) if exact else None,
                    "strength": "pinned by the provenance audit",
                })
            record["evidence"] = entries
        record["updated_at"] = _today()
    if not found:
        raise SystemExit("no claim %s in the ledger" % claim_id)
    _rewrite(records)
    return claim_id


# ------------------------------------------------------------------- reports
def _claims(records=None):
    return [r for r in (records if records is not None else load()) if r.get("kind") == "claim"]


def _experiments(records=None):
    return [r for r in (records if records is not None else load()) if r.get("kind") == "experiment"]


def frontier(records=None):
    """The three numbers that keep the map honest."""
    records = records if records is not None else load()
    claims = _claims(records)
    no_evidence = [c["id"] for c in claims if not c.get("evidence")]
    drifted = []
    for claim in claims:
        for item in claim.get("evidence", []):
            source = item.get("source")
            pinned = item.get("sha256")
            if not source or not pinned:
                continue
            current = _sha256(source)
            if current is None:
                drifted.append((claim["id"], source, "missing"))
            elif current != pinned:
                drifted.append((claim["id"], source, "changed"))
    superseded = {c["id"] for c in claims if c.get("epistemic") == "superseded"}
    cited_after_refutation = []
    for claim in claims:
        for relation in claim.get("relations", []):
            target = relation.get("target")
            if target in superseded and relation.get("type") not in ("supersedes", "superseded_by"):
                cited_after_refutation.append((claim["id"], target, relation.get("type")))
    return {
        "claims": len(claims),
        "experiments": len(records) - len(claims),
        "no_evidence": no_evidence,
        "drifted": drifted,
        "cited_after_refutation": cited_after_refutation,
    }


def build(path=LEDGER, out=STATE):
    records = load(path)
    if not records:
        raise SystemExit("ledger is empty: run `map_ledger.py migrate` first")
    claims = _claims(records)
    experiments = _experiments(records)
    state = frontier(records)
    by_epistemic = {}
    for claim in claims:
        by_epistemic[claim.get("epistemic")] = by_epistemic.get(claim.get("epistemic"), 0) + 1

    lines = [
        "# LP2 — map state (generated)",
        "",
        "_Generated from `analysis/map-ledger.jsonl` by `analysis/map_ledger.py build`._",
        "_Do not edit by hand: append a record and rebuild. Narrative map: `docs/LP2-KNOWN-MAP.md`._",
        "_Schema follows `mak777uh/marfagenez` `kg/claims.jsonl`: epistemic + evidence pinned by sha256 + relations._",
        "",
        "claims: **%d** — %s" % (
            state["claims"],
            ", ".join("%s %d" % (k, by_epistemic[k]) for k in sorted(by_epistemic)),
        ),
        "",
        "experiments: **%d**" % state["experiments"],
        "",
        "## Frontier",
        "",
        "| signal | count | meaning |",
        "|---|---|---|",
        "| claims without evidence | %d | not admissible as established |" % len(state["no_evidence"]),
        "| evidence artifacts drifted | %d | the file changed after the claim was pinned |" % len(state["drifted"]),
        "| refuted claims still cited | %d | a live claim leans on a superseded one |" % len(state["cited_after_refutation"]),
        "",
    ]
    if state["no_evidence"]:
        lines += ["Without evidence: " + ", ".join(state["no_evidence"]), ""]
    if state["drifted"]:
        lines += ["Drifted:"] + ["* %s — %s (%s)" % d for d in state["drifted"]] + [""]
    if state["cited_after_refutation"]:
        lines += ["Cited after refutation:"] + ["* %s cites %s as %s" % c for c in state["cited_after_refutation"]] + [""]

    lines += ["## Do not repeat: rejected or bounded", ""]
    blocked = [c for c in claims if c.get("epistemic") in ("superseded", "bounded")]
    if not blocked:
        lines.append("_nothing recorded yet_")
    for claim in sorted(blocked, key=_claim_key):
        note = " — **rejected**" if claim.get("epistemic") == "superseded" else " — bounded negative"
        lines.append("* **%s**%s: %s" % (claim["id"], note, _flat(claim.get("text"))))
        if claim.get("detail"):
            lines.append("  * %s" % _flat(claim["detail"]))
    lines.append("")

    lines += ["## Still open", ""]
    still_open = [c for c in claims if c.get("epistemic") == "open"]
    if not still_open:
        lines.append("_nothing recorded yet_")
    for claim in sorted(still_open, key=_claim_key):
        lines.append("* **%s**: %s" % (claim["id"], _flat(claim.get("text"))))
        if claim.get("detail"):
            lines.append("  * %s" % _flat(claim["detail"]))
    lines.append("")

    by_section = {}
    for claim in claims:
        by_section.setdefault(claim.get("section") or DEFAULT_SECTION, []).append(claim)
    lines += ["## All claims, by section", ""]
    for section in sorted(by_section, key=_section_key):
        lines += ["### %s" % section, ""]
        for claim in sorted(by_section[section], key=_claim_key):
            lines.append("* **%s** [%s]: %s" % (claim["id"], claim.get("epistemic"), _flat(claim.get("text"))))
            if claim.get("detail"):
                lines.append("  * %s" % _flat(claim["detail"]))
            if claim.get("evidence"):
                names = ", ".join(
                    "`%s`%s" % (item.get("source"), "*" if item.get("sha256") else "")
                    for item in claim["evidence"] if item.get("source"))
                lines.append("  * evidence: %s" % (names or "none named"))
        lines.append("")

    lines += ["## Experiments (every run, including the negatives)", ""]
    if not experiments:
        lines.append("_nothing recorded yet_")
    for experiment in sorted(experiments, key=lambda r: r["id"]):
        lines.append("* **%s** [%s] %s" % (
            experiment["id"], experiment.get("verdict"), _flat(experiment.get("question"))))
        lines.append("  * method: %s" % _flat(experiment.get("method")))
        lines.append("  * result: %s" % _flat(experiment.get("result")))
        names = ", ".join("`%s`" % a["source"] for a in experiment.get("artifacts", []) if a.get("source"))
        if names:
            lines.append("  * artifacts: %s" % names)
    lines.append("")

    with io.open(out, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    return out, len(records)


def _flat(text, limit=600):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _section_key(name):
    match = re.match(r"(\d+)\.", name or "")
    return (int(match.group(1)) if match else 99, name or "")


def _claim_key(claim):
    match = re.match(r"K-([A-Z]+)-(\d+)", claim["id"])
    return (match.group(1), int(match.group(2))) if match else (claim["id"], 0)


# ----------------------------------------------------------------- migration
def migrate(md=MAP, path=LEDGER, overwrite=False):
    """Import the hand-written map's tables. Re-runnable; ids already present are skipped."""
    if overwrite and os.path.exists(path):
        os.remove(path)
    seen = _ids(load(path))
    text = io.open(md, encoding="utf-8").read()
    section = None
    added = 0
    for line in text.splitlines():
        heading = re.match(r"^## (.+)$", line.strip())
        if heading:
            section = heading.group(1)
            continue
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells or not re.match(r"^K-[A-Z]{2,4}-\d{2}$", cells[0]):
            continue
        if cells[0] in seen:
            continue
        last = cells[-1].lower()
        epistemic = next((e for e in EPISTEMIC if last.startswith(e)), "unverified")
        text_column = cells[1] if len(cells) > 1 else ""
        detail_cells = [c for c in cells[2:] if c and c.lower() != last]
        detail = " · ".join(detail_cells)
        evidence = []
        for token in PATH_RE.findall(" ".join(detail_cells)):
            if not token.strip():
                continue
            matches = glob.glob(os.path.join(ROOT, token))
            if not matches:
                continue
            exact = os.path.isfile(os.path.join(ROOT, token))
            evidence.append({
                "kind": "file" if exact else "glob",
                "source": token,
                "sha256": _sha256(token) if exact else None,
                "strength": "migrated from the hand-written map",
            })
        relations = []
        sup = re.search(r"superseded by (K-[A-Z]{2,4}-\d{2})", " ".join(cells[1:]))
        if sup:
            relations.append({"type": "superseded_by", "target": sup.group(1)})
        _append({
            "id": cells[0],
            "kind": "claim",
            "text": text_column,
            "detail": detail,
            "epistemic": epistemic,
            "provenance": "migrated",
            "evidence": evidence,
            "relations": [],
            "section": section or DEFAULT_SECTION,
            "lane": None,
            "created_at": _today(),
        }, path)
        seen.add(cells[0])
        added += 1
    return added


# -------------------------------------------------------------------- checks
def check(path=LEDGER, strict=False):
    """Validate the ledger. `strict` makes the frontier failures fatal, for CI."""
    records = load(path)
    problems = []
    ids = set()
    for record in records:
        if record["id"] in ids:
            problems.append("%s: duplicate id" % record["id"])
        ids.add(record["id"])
        if record.get("kind") == "claim":
            if record.get("epistemic") not in EPISTEMIC:
                problems.append("%s: bad epistemic %r" % (record["id"], record.get("epistemic")))
            if record.get("epistemic") in ("established", "bounded") and not record.get("evidence"):
                problems.append("%s: established/bounded without evidence" % record["id"])
        elif record.get("kind") == "experiment":
            if record.get("verdict") not in VERDICTS:
                problems.append("%s: bad verdict %r" % (record["id"], record.get("verdict")))
        else:
            problems.append("%s: unknown kind %r" % (record["id"], record.get("kind")))
    state = frontier(records)
    for claim_id, source, reason in state["drifted"]:
        problems.append("%s: evidence %s %s since the claim was pinned" % (claim_id, source, reason))
    for claim_id, target, relation in state["cited_after_refutation"]:
        problems.append("%s: cites superseded %s via %s" % (claim_id, target, relation))
    print("checked %d records (%d claims, %d experiments)" % (len(records), len(_claims(records)), len(_experiments(records))))
    for problem in problems:
        print("  %s" % problem)
    if problems:
        print("  %d problem(s)" % len(problems))
        return 1 if strict else 0
    return 0


# ---------------------------------------------------------------------- cli
def main(argv=None):
    parser = argparse.ArgumentParser(description="ledger behind the LP2 map")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("claim", help="append one claim")
    add.add_argument("--id", required=True)
    add.add_argument("--text", required=True)
    add.add_argument("--detail", default="")
    add.add_argument("--epistemic", default="established", choices=EPISTEMIC)
    add.add_argument("--evidence", action="append", default=[])
    add.add_argument("--experiment", default=None)
    add.add_argument("--section", default=DEFAULT_SECTION)
    add.add_argument("--lane", default=None)
    add.add_argument("--supersedes", default=None)

    exp = sub.add_parser("experiment", help="append one run")
    exp.add_argument("--id", required=True)
    exp.add_argument("--question", required=True)
    exp.add_argument("--method", required=True)
    exp.add_argument("--result", required=True)
    exp.add_argument("--verdict", default="pass", choices=VERDICTS)
    exp.add_argument("--artifact", action="append", default=[])
    exp.add_argument("--lane", default=None)

    sub.add_parser("migrate", help="import docs/LP2-KNOWN-MAP.md tables")
    sub.add_parser("build", help="regenerate docs/MAP-STATE.md")

    att = sub.add_parser("attach", help="pin or replace the evidence of an existing claim")
    att.add_argument("--id", required=True)
    att.add_argument("--evidence", action="append", default=[])
    att.add_argument("--replace", action="store_true")
    pro = sub.add_parser("promote", help="change a claim status in place, with a written reason")
    pro.add_argument("--id", required=True)
    pro.add_argument("--to", required=True,
                     choices=["established", "bounded", "open", "unverified", "superseded"])
    pro.add_argument("--reason", required=True)
    pro.add_argument("--evidence", action="append", default=[])
    chk = sub.add_parser("check", help="validate the ledger")
    chk.add_argument("--strict", action="store_true", help="exit non-zero on any problem, for CI")
    sub.add_parser("frontier", help="claims without evidence / drifted / cited after refutation")
    sub.add_parser("repeat", help="rejected or bounded: do not redo")
    sub.add_parser("open", help="still open")

    search = sub.add_parser("search", help="grep the ledger")
    search.add_argument("term")

    args = parser.parse_args(argv)
    if args.command == "claim":
        record_claim(args.id, args.text, args.detail, args.epistemic, args.evidence, args.experiment,
                     args.section, args.lane, args.supersedes)
        print("recorded %s (%s)" % (args.id, args.epistemic))
        return 0
    if args.command == "experiment":
        record_experiment(args.id, args.question, args.method, args.result, args.verdict,
                          args.artifact, args.lane)
        print("recorded %s (%s)" % (args.id, args.verdict))
        return 0
    if args.command == "migrate":
        print("imported %d records" % migrate())
        return 0
    if args.command == "attach":
        print("attached %d evidence item(s) to %s" % (len(args.evidence), attach(args.id, args.evidence, args.replace)))
        return 0
    if args.command == "promote":
        promote(args.id, args.to, args.reason, args.evidence)
        print("promoted %s -> %s" % (args.id, args.to))
        return 0
    if args.command == "build":
        out, count = build()
        print("wrote %s from %d records" % (out, count))
        return 0
    if args.command == "check":
        return check(strict=args.strict)
    if args.command == "frontier":
        state = frontier()
        print("claims %d, experiments %d" % (state["claims"], state["experiments"]))
        print("without evidence %d: %s" % (len(state["no_evidence"]), ", ".join(state["no_evidence"][:15])))
        print("drifted %d" % len(state["drifted"]))
        for claim_id, source, reason in state["drifted"][:15]:
            print("  %s %s (%s)" % (claim_id, source, reason))
        print("refuted but cited %d" % len(state["cited_after_refutation"]))
        for row in state["cited_after_refutation"][:15]:
            print("  %s -> %s (%s)" % row)
        return 0
    if args.command == "repeat":
        for claim in _claims():
            if claim.get("epistemic") not in ("superseded", "bounded"):
                continue
            print("%s [%s] %s" % (claim["id"], claim["epistemic"], _flat(claim.get("text"), 180)))
            if claim.get("detail"):
                print("    %s" % _flat(claim["detail"], 240))
        return 0
    if args.command == "open":
        for claim in _claims():
            if claim.get("epistemic") == "open":
                print("%s %s" % (claim["id"], _flat(claim.get("text"), 180)))
        return 0
    if args.command == "search":
        needle = args.term.lower()
        hits = 0
        for record in load():
            if needle in json.dumps(record, ensure_ascii=False).lower():
                hits += 1
                summary = record.get("text") or record.get("question") or ""
                print("%s [%s] %s" % (record["id"], record.get("epistemic") or record.get("verdict"),
                                      _flat(summary, 160)))
        print("-- %d match(es)" % hits)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
