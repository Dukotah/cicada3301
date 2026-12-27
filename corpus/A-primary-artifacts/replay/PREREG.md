# Can a fresh checkout reproduce Lane A's signature record?

Registered on 2026-12-27 against AtlasSolutionsMC/cicada3301 at
`48a29eea95217a51fc6ac600f1fa694834183b3d`. This downstream audit uses Codex.

The August 20 [Lane A report](../REPORT-A.md) records 140 paths and 56 distinct
OpenPGP signature IDs. Initial inventory found 116 paths in Git. The 24 other
paths are under the ignored `cijhho123/` and `krisyotam/` mirrors. Round 19
[C3 §6](../../../liber-primus/analysis/round19/C3/RESULTS.md) used a different
population and counted distinct messages. This audit tests whether each valid
signature ID in [SIGNATURES.json](../SIGNATURES.json) still has a verifiable
representative in the committed Lane A files alone.

## Checks fixed before replay

1. Compare size and SHA-256 for each included path with its recorded values.
   Report line-ending conversion separately, accepting a reconstruction only
   when its size and SHA-256 match exactly. Count absent mirror paths whose
   recorded bytes are represented elsewhere separately from files checked.
2. Run offline `gpgv` with only the archived binary public keyring. Require
   success, a single good signature, full signer fingerprint
   `6D854CD7933322A601C3286D181F01E57A35090F`, signature ID and creation time
   matching the record. Count derived repairs separately. Distinguish a bad
   signature from unsigned data and from a verifier error.
3. Verify the 2017 warning, then change one letter of its body in memory and
   require a bad signature. Reject a different full fingerprint even if the
   short ID matches. These are deterministic checks with no statistical search.
4. Report the number of verified IDs over the recorded valid IDs. Full coverage
   requires equality of the sets. Report any missing IDs, changed bytes or
   unexpected verdicts explicitly. Never count an absent path as verified.

No network retrieval, archive edits, identity attribution or inference about
when a message was published is part of this check.
