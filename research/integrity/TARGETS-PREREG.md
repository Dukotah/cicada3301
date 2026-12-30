# M08 — target-register hash/path evidence: registration

Registered for the user's maintenance follow-up, before implementing the
checker or computing joined results. Starting revision:
`aff76d40778f726e52bacb722b56a68345236a23`. This is the existing M08 question
in [BACKLOG.md](../BACKLOG.md), not a new milestone or cryptanalytic experiment.

## Pinned inputs and scope

| Input | Bytes | SHA-256 |
|---|---:|---|
| `corpus/G-forensics/TARGETS.json` | 120878 | `ceec7bc72610d9ff4202c0c194299c2a14b1e3db2c12fa149046ae65b6982757` |
| `research/integrity/SHA256.jsonl` | 250831 | `fcbaa4458a34cda771ad493f2150bab8bd2a6e6e382a75328a3836d6c5d16311` |
| Existing path/JSON helpers, `research/integrity/acquisition_evidence.py` | 19542 | `30933cf09d0932915b95881ff1675741d6d16055cd987d40d153ce575902e6f5` |

Verify the original 1,715-file baseline by its exact registered paths and raw
fingerprints. Later documentation or downstream recovery copies are not added
to that baseline or used as original payload evidence. Target-register fields
are metadata only: preserve each row and its original absolute path label.

## Method fixed before joined output

1. Reject changed/missing pins, duplicate JSON keys, malformed fingerprints,
   unsafe/case-colliding baseline paths, links and Windows reparse points.
2. Retain every target row, index, class, size, digest and original path label.
   Duplicated target rows/labels remain separate rows, with duplicate witnesses.
3. Normalize a label only when it contains exactly one `/cicada3301/` project
   marker and a safe repository-relative suffix. An unrecognized label stays
   unmapped. Never open an original host-absolute label or infer a match from a
   basename. A malformed traversing suffix is an error, not an I/O request.
4. Join normalized labels to the original preservation baseline by exact path.
   Report baseline-scope membership separately from agreement with the target
   register. The register is a historical claim, not a replacement baseline.
5. For safe targets outside that baseline, observe only the named path under
   the supplied root. Hash bytes without inspecting image/audio contents,
   extracting anything, following links or invoking research code. Keep
   missing paths, different bytes and files outside scope distinct.
6. Enumerate all equal-size/equal-SHA-256 copies in the verified baseline and
   the observed target-path population. Copy candidates are a separate field;
   they do not authenticate origin or turn a missing recorded path into one
   that was present. Do not scan arbitrary unregistered trees for copies.
7. Produce uncapped, deterministic downstream JSON with complete target/path
   witnesses, input/code hashes, scope counts and honest gaps. Default is
   read-only comparison. `--write` requires a new destination outside both
   supplied-root and runner archive/research-input trees.

## Controls and acceptance

- Planted exact/different/missing/out-of-baseline/unmapped target cases;
  duplicate rows retained; all equal-byte candidates retained without last-wins
  resolution or basename promotion.
- Changed or missing input/baseline bytes, duplicate keys, malformed metadata,
  path traversal, links/reparse points, unsafe output and existing-output
  overwrite attempts fail closed.
- Supplied-root isolation: inputs and observations come from that root;
  unrelated extra files cannot become witnesses. Full-record retention and
  deterministic output do not depend on dictionary traversal order.
- Reproduce bytes from the checkout and a clean export containing the same
  inputs and checker. No Git metadata is required by the checker.
- Run the complete relevant archive, maintenance and signature-verification
  suites; rerun the preservation and existing M04–M07 report comparisons.
  Record any failure or environmental prerequisite, not an invented pass.

## Exclusions and finish line

No image interpretation, steganography, extraction, key/cipher/decoder work,
cryptanalytic benchmark, research-ledger validation, source refetch or changed
historical inventory is allowed in M08. Licensing/provenance investigations
elsewhere in the maintenance follow-up remain separate from M08's population.

Finish only when all target rows have reproducible path/fingerprint evidence
or explicit gaps, controls pass, clean-export bytes agree, old reports remain
unchanged, and the code/tests/report are committed. A zero-match or unavailable
payload is still a recorded gap; no scientific conclusion follows.
