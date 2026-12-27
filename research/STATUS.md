# Archival research status

## December 27, 2026

**M02-B verified.** The [historical comparison](integrity/PROVENANCE.md)
reproduced 1,293 exact path matches, 60 after LF expansion, five differences,
1,325 missing paths, three failed retrievals and one non-file claim. All 11
tests passed. The full export reproduced the same report. Next, use the
available local Git history to check differences and missing primary files.

**M02-A verified.** The [integrity report](integrity/README.md) records 1,715
files, 1,170 distinct contents and 181 repeated groups at `4821d6b`. The
checkout, a clean export and Git blobs agreed. Six regression tests passed.

**Resume checkpoint.** The stop occurred during the directory inventory,
before any Milestone 02 experiment or edit. At that point the last verified
commit on `master` and GitHub was `4821d6b4802f925e20faf60599cbf9d76670588c`.
The tree was clean and no project research process was observed. The stop
interrupted checkpoint writing. The explicit resume instruction arrived before
this record was saved. No background job needs restarting.

Milestone 01 reproduced all 56 recorded valid signature IDs and 80 distinct
file digests in the signature inventory. Five tests passed. See the
[offline replay](../corpus/A-primary-artifacts/replay/README.md) and its
[registered criteria](../corpus/A-primary-artifacts/replay/PREREG.md).

The [backlog](BACKLOG.md) tracks the offline archive audit separately from
the original research ledgers. This downstream work uses Codex.

## Sources

The project [index](../README.md), the [original inventory](../corpus/INVENTORY.md)
and the [source guide](../sources/README.md) define the collection. The earlier
inventory records a different working tree, including untracked material.
