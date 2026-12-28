# Offline archive backlog

Use the historically recorded files and the Git snapshot at
`4821d6b4802f925e20faf60599cbf9d76670588c`. Do not refresh source URLs or
regenerate the original inventories. Record timing separately from deterministic
outputs. This plan was recorded before computing the new SHA-256 inventory.

## Priorities and acceptance criteria

1. **M02-A · [Verified](integrity/README.md).** Can the files under `corpus/`,
   `archive/`, `puzzles/` and `sources/` be identified by path, byte count and
   SHA-256 from a clean export? Include all eight lanes, supporting records
   and old branch copies. List equal-byte groups across paths. Require
   deterministic regeneration, rejection of changed, missing and unexpected
   files and isolation from symlinks. Store new tools outside the audited roots.
2. **M02-B · [Verified](integrity/PROVENANCE.md).** How much of each historical file
   inventory can a reader check offline? Match path, size and digest. Separate
   exact matches, line-ending reconstructions, different bytes, missing paths,
   failed retrievals and non-file claims. Report copies found elsewhere
   separately. Preserve suspect and unrecorded origin labels. Verify the
   results from an export and publish reproducible provenance notes.
3. **M03 · [Verified](integrity/HISTORY.md).** First use local Git
   history to distinguish later edits, renames and earlier versions from files
   never observed in the available history. Prioritize primary artifacts and
   surface any remaining uncertainty. Avoid attributing authorship or
   assigning a publication date from a hash or filesystem timestamp.
4. **M04 · Compare acquisition logs and secondary indexes.** Check whether
   the original fetch records agree with later inventories. Keep malformed
   log entries and absent digests visible. Cross-check file identifiers in
   Lane A's signature timeline and image register without extracting payloads.
5. **M05 · Audit signed-message chronology.** Compare reported UTC dates and
   signature identifiers in the timeline with the replayed inventory. Preserve
   equal timestamps, derivation labels and any mismatches. A signed timestamp
   cannot independently establish a publication date.

## Sources

Start with the [Lane A inventory](../corpus/A-primary-artifacts/MANIFEST.json),
[forensic target list](../corpus/G-forensics/TARGETS.json), [branch recovery
record](../corpus/H-branch-recovery/RECOVERED.json) and [capsule inventory](../liber-primus/handoff/capsule/MANIFEST.json).
The [signature audit](../corpus/A-primary-artifacts/replay/README.md) covers a
different population.
