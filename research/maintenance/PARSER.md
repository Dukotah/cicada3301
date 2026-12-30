# Documentation parser and reference triage

The parser fixes demonstrated false positives without editing preserved source
evidence or manufacturing missing results:

- Unresolved reference expressions are literal GFM text, removing nine false
  mathematical/URL-example findings.
- Inline code spans may cross physical lines and require matching delimiter
  lengths. Masking the complete span removes one quoted-HTML false positive.
- Paragraph and fenced-block boundaries prevent stray delimiters from hiding
  real links. Comments inside code remain literal; malformed archived URLs are
  reportable rather than crashing triage.

[`triage.json`](triage.json) retains every remaining finding and source
fingerprint. Its historical source snapshot identifiers describe the earlier
review; reproducing the findings uses the unchanged source bytes and current
auditor, not those local commits. Live maintained documentation is checked
separately. No preserved file or intentional placeholder is edited.

| Cause | Count | Severity | Action |
|---|---:|---|---|
| Snapshot relocation | 72 | Informational | Use the downstream navigation candidate, not a snapshot rewrite |
| Unpreserved upstream-relative reference | 666 | Warning | Establish original source/version, exact bytes and rights before recovery |
| Missing historical receipt | 2 | Warning | Investigate the same missing manifest; do not reconstruct it |
| Intentional template placeholder | 9 | Informational | Preserve future required filenames |
| Maintained-document defects | **0** | — | Check the current indexed tree |

The total is **749**, down from 759 after ten parser false positives were
removed. Of the upstream-relative references, four are source-site-root HTML
links, not instructions to read host-absolute files. The auditor implements a
documented subset of Markdown, not arbitrary GFM rendering or remote validation.
