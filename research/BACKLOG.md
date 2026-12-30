# Offline archive backlog

This is the archival follow-up to
[PR #81](https://github.com/Dukotah/cicada3301/pull/81), separate from cipher
research. The maintainer requested acquisition-log comparisons (M04) and removal
of the session-specific resume checkpoint from `research/STATUS.md`.

Use the original registered inputs and preservation snapshot
`4821d6b4802f925e20faf60599cbf9d76670588c`. Do not replace original inventories,
rewrite archived evidence, infer publication dates from a digest, or fabricate
missing receipts. New analysis stays downstream and records honest gaps.

## Milestones and limits

| Item | Status | Evidence / limit |
|---|---|---|
| M01: offline signature replay | Completed and verified | Original signature inventory reproduced; 56 valid IDs and 80 distinct file digests |
| M02-A: preservation baseline | Completed and verified | [1,715 original paths](integrity/README.md); later licensing notice separately pinned |
| M02-B: historical inventories | Completed and verified | [Exact/CRLF/different/missing outcomes](integrity/PROVENANCE.md) retained without promotion of copies |
| M03: Git-history provenance | Completed and verified | [Original report](integrity/HISTORY.md) reproduces; complete baseline ancestry remains reachable |
| M04: acquisition cross-check | Completed and verified, with method limits | [Original comparison](integrity/ACQUISITION.md); M06 corrects truncated paths and ambiguous summaries downstream |
| M05: signed chronology | Completed and verified | [Chronology](integrity/CHRONOLOGY.md); signed creation time is not independently verified publication time |
| M06: complete acquisition witnesses | Completed and verified | [Full path/line evidence](integrity/ACQUISITION-EVIDENCE.md); 694 affected log rows covering 501 distinct paths; 585 corrected log-only paths |
| M07: saved CDX provenance | Completed and verified | [Saved indexes](integrity/CDX.md); 48/52 requested captures witnessed; four remain unmatched in this subset |
| M08: target-register evidence | Completed and verified for hash/path scope | [486 retained rows](integrity/TARGETS.md); four raw-exact, 13 raw-different, 469 missing paths; 138 separate copy witnesses |
| Round 53 / G3 | Partially completed externally; remaining engine validation outside this contribution's eligible scope | [Issue #83](https://github.com/Dukotah/cicada3301/issues/83) records another contributor's synthetic controls, not an integrated real-engine result from this PR |
| Round 61 / X2 | Proposed and dependency-blocked; research-ledger work outside eligible scope | [Issue #91](https://github.com/Dukotah/cicada3301/issues/91) requires at least six filed Rounds 52–60; no round completion is claimed here |

G3/X2 were forward pointers, not additional acceptance requirements for the
merged PR #81. M06–M08 do not claim `CONTRACT COMPLETE` for either research
round. The Armada roadmap remains a plan/claim record, not delivered evidence.

## Genuine remaining gaps

- Missing historical manifests/assets require authentic originals and applicable
  rights. Public tree metadata and same-byte witnesses do not reconstruct an
  absent historical receipt or establish provenance by basename alone.
- Missing recorded target paths remain missing even when an equal-byte copy
  exists at a different preserved path.
- Unknown third-party rights remain unknown; see
  [`corpus/LICENSES.md`](../corpus/LICENSES.md).
- The 749 classified historical references/placeholders remain visible in
  [`maintenance/triage.json`](maintenance/triage.json). Maintained-document
  defects must be fixed, not hidden by historical classification.

No new milestone, source refetch, payload extraction, cipher development,
key-search validation or scientific-ledger change is part of this contribution.

## Sources and reproduction

Start with [status](STATUS.md), [maintenance verification](maintenance/README.md),
the [Lane A inventory](../corpus/A-primary-artifacts/MANIFEST.json),
[target register](../corpus/G-forensics/TARGETS.json), and
[original preservation baseline](integrity/SHA256.jsonl).

Historical preregistration files and result inputs remain byte-identical. Local
commit identifiers retained in those documents are provenance labels, not
ancestors of the clean submission branch. This submission independently reruns
the recorded comparisons; it does not recreate a pre-output chronology.
