# Corpus rights and licensing notice

Added during the repository-maintenance follow-up to `aff76d4`. This is a
new repository-authored notice, **not part of the historical 1,715-file
preservation snapshot**. Original files, hashes, inventories and attribution
records are unchanged. This notice does not grant rights the repository's
authors do not own, replace source terms, or certify a legal exception.

## Verified scope and explicitly unknown rights

The root [MIT license](../LICENSE), including its scope note, covers this
repository's original code and writing. It expressly excludes underlying
Cicada artifacts and preserves community authors' terms. Its stated research
and fair-use rationale is the repository's position, not permission from a
third-party rights holder or a guarantee that redistribution is lawful.

| Material | Verified licensing information | Remaining restrictions / unknowns |
|---|---|---|
| Original repository-authored code, metadata and documentation | Root MIT license, subject to its existing scope and attribution requirements | Original authorship must be established; a file's location does not make all embedded material MIT |
| A: puzzle images, signed messages and other primary artifacts | Root license expressly does not purport to license the underlying artifacts | Third-party rights and any permission to redistribute remain unknown unless item-specific terms are evidenced; a valid signature does not grant copyright permission |
| B: page scans and community transcriptions | Root scope note preserves original authors' terms | No blanket reuse license for images or transcriptions has been verified |
| C: wiki text | Saved wiki export `wikis/uncovering-cicada/export_cur_00840.xml` contains a historical Wikia notice identifying CC BY-SA 3.0 for text except where otherwise specified | Preserve attribution/history and comply with applicable share-alike terms; this does not license every embedded image, external quotation, attachment or other site's text |
| C: forums, Reddit, IRC, mailing lists, social posts and other community material | Source/provenance records identify some origins, not a blanket license | Per-author/site permissions, exceptions and privacy considerations remain unresolved; public accessibility is not an open license |
| D: archival captures and cached copies | Capture metadata identifies a source/version where recorded | An archive's hosting or a Wayback index is not a copyright license for the captured work |
| E: third-party tools and copied reference data | `E-tooling/TOOLS.json` and `REPORT-E.md` record historical license detections at named clone commits | Those are recorded detections, not a fresh license audit; do not apply the repository's MIT license to upstream code/data. `NOT-STATED` means unknown, not public domain |
| F: journalism, papers, theses, abstracts and bibliographies | Source URLs and hashes exist for some items | Publisher/author and item-specific terms apply. An arXiv URL or an open download does not establish a permissive license; unrecorded terms remain unknown |
| G: forensic inventories and referenced payloads | Original metadata can fall under root MIT; target labels and hashes describe files, not rights | Referenced images/audio/payloads retain their own rights; neither a digest nor a matching copy grants a license |
| H and `archive/`: recovered branch snapshots | Original repository material retains its applicable original terms | Embedded community copies and third-party artifacts are not relicensed by branch recovery |

## Source-specific evidence and limits

- The saved Wikia licensing notice above is pinned in
  `research/integrity/SHA256.jsonl` at SHA-256
  `a15c7a0475d80b008afc8a3ac4f8b7829d792f04bc83ed196ff2386de87f92d2`.
  Other saved exports contain CC license templates; a template alone is not
  proof that a particular file was released under it.
- [Lane E's license account](E-tooling/REPORT-E.md#34-licences) and
  [limitations](E-tooling/GAPS-E.md) expressly distinguish detected terms from
  `NOT-STATED` and say that no vendored work was relicensed. The vendor clones
  themselves are not part of the committed preservation baseline.
- Read-only public metadata checks found no conventionally named
  `LICENSE`/`LICENCE`/`COPYING`/`COPYRIGHT` files in the complete trees of
  [scream314/cicada3301 at `10733feb`](https://github.com/scream314/cicada3301/tree/10733feb487bb8beb9966d534727ee5897aa54fc)
  or [relikd/LiberPrayground at `719380eb`](https://github.com/relikd/LiberPrayground/tree/719380ebee0523ad7f2fbf389c6f960d51bea5a4).
  This is a bounded file-name observation, not proof that inline terms do not
  exist. Reuse permissions remain **unknown**; no upstream license is invented.
- No protected music was fetched. No previously missing third-party payload
  is newly redistributed merely because its location was discovered.

## Reuse guidance

Keep original provenance and notices. Identify the actual author, version,
applicable license and required attribution before reusing third-party material.
Where terms are unknown or conflicting, seek the rights holder's permission
or retain a citation/hash-only reference rather than assuming MIT or public
domain. Any proposed removal/relicensing of original evidence needs a separate
owner decision; this maintenance change does neither.

The preservation checker verifies this later notice separately, against its
explicit maintenance pin. It does not fold it into or regenerate the original
archive baseline. Other new files in preserved roots are still rejected.
