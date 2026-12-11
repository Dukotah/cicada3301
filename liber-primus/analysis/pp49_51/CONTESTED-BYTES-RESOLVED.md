# The pp49–51 payload: contested cells resolved against the master page images

_2026-12-11. Closes the third and last open item of `CAMPAIGN-VII-FINDINGS.md` §5 — the
6 contested bytes that the project's rune-trained glyph classifier could not read.
Method is a direct read of the master JPGs, plus an ink-height calibration that turns
"the classifier can't see it" into a measured property of the page font._

**Reproduce:** `python3 gen_variants.py` (writes `variants/` and `canon_256_mod29_runes.txt`);
segmentation constants and the crops are documented below.

---

## 1. What was open

Campaign VII canonicalized pp49–51 as a 256-byte stream from three witnesses — relikd
tokens (structure), scream314 tokens, and scream314's independent decimal column — and
found 11 disagreements in 256 cells. Five were token-splits resolved by majority. Six
were **contested**: both token transcriptions agreed, only the derived decimal differed,
and the project's 99.2 %-accurate classifier is rune-trained, so it cannot adjudicate
Latin letters and digits. Those six cells are indices **25, 175, 182, 199, 215, 237**.

## 2. Method

1. **Segment the numeric blocks from the masters** (`/Temp/rel/p49.jpg`, `p50.jpg`,
   `p51.jpg`, 2400×3600). Row bands by horizontal ink projection restricted to
   x ∈ [0.24 W, 0.79 W], which excludes the tree ornaments; threshold 25 dark px per row.
   Result matches the printed structure exactly:
   - **p49** = 3 rune lines (y 673/861/1050) + **10** numeric rows (y 1250 … 2861);
   - **p50** = **13** numeric rows (y 629 … 2778), no runes;
   - **p51** = **9** numeric rows (y 629 … 2062) + 4 rune lines (y 2284 … 2964).
2. **Segment the cells.** Within a row band the column projection splits into groups;
   a two-character token is two groups. Where a glyph pair touched (17–18 groups instead
   of 16) the cell centres were taken by linear interpolation between the first and last
   group centre, not by group index.
3. **Read the cell**, and in parallel **measure the ink height of every glyph** against a
   calibration from the same 32 rows: x-height letters vs capitals vs ascenders.

## 3. The calibration that decides the case

Per-character ink height over all 32 numeric rows (32 × 16 = 512 cells):

| class | chars | ink height (px) |
|---|---|---|
| digits | 0–9 | **67–69** |
| capitals | A,B,C,D,E,F,G,H,K,L,M,N,O,P,Q,R,S,T,U,V,W,X,Y,Z | **67–71** (W 71, M 70, O 69) |
| x-height lowercase | a,c,e,m,n,o,r,s,u,v,w,x | **42–46** |
| ascender-type | t | **57** |
| asc + desc | j | **87** |
| **bare vertical stroke** | labelled `I` (n=2) and labelled `l` (n=3), all five | **67–68, width 8** |

The last row is the whole result: the five bare strokes are **8 px wide and 67–68 px
tall whether the transcription calls them `I` or `l`**. The page font gives capital I and
lowercase l identical ink — no dot (so not `i`), no foot (so not `L`), no height
difference. This is a property of the printed page, not a limit of the classifier.

## 4. Verdict per contested cell (image, not vote)

| idx | token | `canon_256.bin` | `canon_256_decpref.bin` | what the image shows | verdict |
|---|---|---|---|---|---|
| 25 | `3I`/`3i` | **198** | 224 | `3` + bare bar, **no dot** | decpref **refuted**; 198 or 227 |
| 165 | `0I` | **18** | 18 | `0` + bare bar | agree; 18 or 47 |
| 175 | `0I`/`0i` | **18** | 44 | `0` + bare bar, **no dot** | decpref **refuted**; 18 or 47 |
| 182 | `2l`/`2L` | **167** | 141 | `2` + bare bar, **no foot** | decpref **refuted**; 167 or 138 |
| 199 | `0l`/`0L` | **47** | 21 | `0` + bare bar, **no foot** | decpref **refuted**; 47 or 18 |
| 215 | `1O`/`05` | **84** | 5 | `1` + **wide circle** (O, 70 px), not a `5` | decpref **refuted**; 84 confirmed |
| 237 | `0W`/`0w` | **32** | 58 | `0` + **tall W** (71 px), not lowercase `w` (46 px) | decpref **refuted**; 32 confirmed |

Also re-read for completeness: idx **172** `2S`/`2s` — the glyph is a **tall S** (69 px,
against lowercase `s` = 44 px), so **148**, confirming both transcriptions and refuting
relikd's `2s` reading (174) at that cell.

**`canon_256_decpref.bin` is refuted at every one of the six contested cells.**
`canon_256.bin` stands, and three of its six values (84, 32, 148) are now positive
image confirmations rather than majority votes.

## 5. The residual is real, and it is invisible where it matters

Five cells (25, 165, 175, 182, 199) remain ambiguous between `I` and `l`. This cannot be
closed from the page; it is a font property. But the two readings are:

| symbol | value | symbol | value | difference |
|---|---|---|---|---|
| `I` | 18 | `l` | 47 | **29** |

**Every contested pair differs by exactly 29**, so all 2^5 = 32 byte-level variants have
the **identical residue stream mod 29**. Consequences, stated as the bounded result:

- `canon_256_mod29_runes.txt` — the payload read as 256 runes — is **exact**, and every
  mod-29 key test already run (`keytest.py`, `campaign9.py`) was therefore run against the
  true stream, not an approximation. The ambiguity never touched those nulls.
- For byte-level uses, `variants/p256_00.bin … p256_31.bin` enumerate the full remaining
  space (32 files, 256 bytes each), generated and invariance-asserted by
  `gen_variants.py`. Any future byte-level hypothesis costs ×32, not more.
- `idx 215` was *not* an I/l cell: it separates `O` (84) from `5` (5), difference 79 — that
  one was resolved by the image, so it is no longer a factor of ambiguity at all.

## 6. Named limits

1. The read is a human/model read of 8 cells plus a mechanical height calibration, not a
   full Latin/digit OCR of the three pages. A full OCR transcription of all 512 cells
   would be a stronger artifact; it is not needed for the result above, which rests on
   height and shape classes that are 20+ px apart in the measurements.
2. "Identical ink for I and l" is established for this font at this rendering resolution
   (2400×3600 masters). A higher-resolution original could in principle separate them.
3. The five residual cells are only irrelevant *mod 29*. A byte-level plaintext hypothesis
   must use the 32 variants.

**Reopen trigger:** a higher-resolution or non-JPEG master of p49–p51 appears, or the
payload becomes part of a byte-level hypothesis with an independent check (then use
`variants/`).
