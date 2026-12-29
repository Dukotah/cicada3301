# Archival research status

## Archive-integrity follow-up to PR #81

This contribution continues the maintainer-requested acquisition-log work and
removes the former session-specific resume checkpoint. It is archival integrity
and repository maintenance, not a cipher result or research-round submission.

| Milestone | Verified result |
|---|---|
| M01 | Original offline signature replay: 56 valid IDs and 80 distinct file digests |
| M02-A | Original baseline: 1,715 paths, 1,170 distinct contents, 113,123,301 bytes |
| M02-B | Historical reconciliation reproduces exact, CRLF, different, missing and failed/non-file records |
| M03 | Complete baseline history: 409 commits, 8,271 blobs, 1,330 source records; recorded report reproduced |
| M04 | 63/531 manifest paths present, 61 verified raw matches and two different fingerprints; original reports retained |
| M05 | 56 valid signature IDs have direct witnesses; zero chronology mismatches; creation timestamps do not independently date publication |
| M06 | 694 affected log rows covering 501 distinct paths, all with exact TSV witnesses; 585 log-only paths rather than 610 truncated tokens; all error/unparsed witnesses retained |
| M07 | 1,261 saved CDX rows, 48/52 requested captures witnessed; four unmatched requests and two conflicting capture-key groups retained |
| M08 | All 486 rows retained: four raw-exact, 13 raw-different, 469 missing paths; 138 separate equal-byte copy witnesses |

Reports and methodology: [baseline](integrity/README.md),
[historical comparison](integrity/PROVENANCE.md), [history](integrity/HISTORY.md),
[M04](integrity/ACQUISITION.md), [chronology](integrity/CHRONOLOGY.md),
[M06](integrity/ACQUISITION-EVIDENCE.md), [M07](integrity/CDX.md),
[M08](integrity/TARGETS.md), and [reproduction commands](maintenance/README.md).

## Corrections to the historical M04 counts

Of 288 distinct SHA-256 digests in the G-forensics register, 15 appear in
the preservation baseline and **273 are absent**. M04 reported the length
of its 100-entry sample in `digests_absent`.

Of 139 distinct signature carrier paths, **24 are absent from the baseline**.
The Lane A manifest lists two of those paths, leaving **22 absent from both**
inventories. A manifest entry alone does not establish that the bytes are present.

## Preservation, limitations and independent routing

No original archived bytes or old reports are replaced. A separate licensing
notice is explicitly pinned outside the immutable baseline population. Default
verification compares existing evidence without writing it; the M04 collector
and CLI are now read-only without changing their historical interpretation.
M06/M07/M08 must reproduce byte-for-byte
from a clean export. Missing paths are not promoted by copy candidates, index
success does not authenticate a failed payload, and unknown rights stay unknown.

The documentation audit retains 749 classified historical findings and reports
zero maintained-document defects. No missing historical receipt or third-party
payload was fabricated or newly redistributed. See the
[licensing notice](../corpus/LICENSES.md) and
[provenance witnesses](maintenance/public-provenance.json).

[G3](https://github.com/Dukotah/cicada3301/issues/83) remains another
contributor's partially completed platform-validation lane; published synthetic
controls are not an actual-engine result. [X2](https://github.com/Dukotah/cicada3301/issues/91)
remains proposed/dependency-gated. This PR neither claims those lanes nor runs
their cryptanalytic validation. See [BACKLOG.md](BACKLOG.md).

## Submission verification at 639a954 (before PR review fixes)

The original local **148-test** checkpoint was independently rerun before
preparing the clean branch. The clean submission and a separate single-branch
clone both pass **166 tests**: **107 integrity, 54 maintenance, five signature
replay**. Eighteen added controls cover M04 read-only behavior, explicit review
counts, CI routing and export safeguards; existing assertions remain enforced.

Both checkouts reproduce M01–M08. A fresh Git export reproduces these unchanged
downstream evidence files byte-for-byte:

| Report | Bytes | SHA-256 |
|---|---:|---|
| M06 `acquisition-evidence.json` | 3104915 | `a41d59de98f92623b518304a0961a745a35e425417722a217e817453efd7b911` |
| M07 `cdx.json` | 3543897 | `cac9ed4f870e7557b0da487b26251acc3058662b7ad56972103fdf89554404f1` |
| M08 `targets.json` | 389164 | `44442d7138bb03ceeab2424eeb1a5b8b3b7e5f52bd2e1047dfdbddea7d6ec9b8` |

The submitted documentation audit covers **972 indexed Markdown files**, with
zero maintained-document defects and 749 preserved historical findings. Reconcile
CLI help, whitespace checks and Git object/history checks also pass. The separate
clone does not contain the retired automation commit history.

Archive-only changes run archive checks. Mixed changes and CI workflow edits
run both jobs. Project documentation changes require validation. Existing research
commands/assertions remain unchanged and are not represented as passing here.
The source branch's unrelated automation history and session logs are excluded
from the clean contribution; the original local branch is preserved separately.
