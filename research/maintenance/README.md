# Archive maintenance and verification

This directory contains non-cryptanalytic repository checks accompanying the
M04–M08 archival follow-up to [PR #81](https://github.com/Dukotah/cicada3301/pull/81).
It does not execute cipher tools, key searches, decryption benchmarks, archived
payloads or scientific-ledger validators.

## Reproduce

Use Python 3.12 or newer, Git with complete history, and `gpgv`. No Python
packages or network downloads are required. On Windows, add Git's `usr/bin`
directory to the current process's PATH if `gpgv` is not already available.

```text
python -B -m unittest discover -s research/integrity -q
python -B -m unittest discover -s research/maintenance -q
python -B -m unittest discover -s corpus/A-primary-artifacts/replay -q
python -B -m research.maintenance.verify --export-check
python -B -m research.integrity.reconcile --help
python -B research/maintenance/audit.py --check
git diff --check
```

The verifier compares existing reports without rewriting them. The M04 CLI is
also read-only; its historical interpretation and recorded outputs are unchanged.
Export checking
uses a fresh Git export and requires byte-identical M06/M07/M08 output. Use a
clean, committed checkout: uncommitted files must not rescue missing evidence.
The original archive population remains 1,715 paths; the later
[`corpus/LICENSES.md`](../../corpus/LICENSES.md) notice has a separate explicit
pin rather than changing that baseline.

## Documentation findings

[`audit.py`](audit.py) reads Git-indexed Markdown, supported local links and
headings, and navigation metadata. It never follows remote links or executes
referenced programs. [`triage.json`](triage.json) retains all 749 historical
findings with cause, severity, actionability and source witnesses:

| Root cause | Count | Treatment |
|---|---:|---|
| Relocated snapshot links | 72 | Use recorded navigation candidates; preserve snapshots |
| Unpreserved upstream-relative references | 666 | Require original provenance and applicable reuse rights |
| Missing historical receipt references | 2 | No authentic original recovered; do not reconstruct |
| Intentional template placeholders | 9 | Not delivered artifacts; leave intentional placeholders intact |

The maintained-document finding count must be zero. The retained population is
81 informational findings and 668 warnings, not 749 repaired links. The parser
fixes ten demonstrated false positives; it remains a documented Markdown subset,
not a complete GFM renderer. See [PARSER.md](PARSER.md).

[`public-provenance.json`](public-provenance.json) contains source/tree metadata
and exact local copy witnesses, not downloaded payloads. Its public source
documents and existing local blobs are checked by regression tests. Same bytes
do not authenticate authorship, publication date, historical availability or
redistribution rights.

## Review and CI

`review_commits.py --base BASE --head HEAD --write NEW_FILE` reports changed
paths/blob fingerprints and recognizable credential candidates without printing
matched values. It is a bounded static review, not proof that no possible secret
exists. Review outputs and local development logs are not committed.

The CI router selects the complete archive verification matrix only when every
changed path is in the reviewed maintenance scope. Unknown/research paths retain
the original research CI, whose commands and assertions are unchanged. A workflow
change is maintenance-only only when that original job remains identical except
for its routing condition. No research test is reported as passing on a
maintenance-only run. Branch protections and required checks are not modified.

See [`research/STATUS.md`](../STATUS.md) for verified milestone status,
limitations and submission-specific verification results.
