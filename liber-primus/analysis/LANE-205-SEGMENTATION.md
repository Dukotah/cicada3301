# Lane 205 — how the corpus divides words, and why every word-level bar inherited a bug

*Instrument: `analysis/lane_205_corpus_segmentation.py` (reproduces every number below).*

## Summary

Two measurements that change how the rest of our word-level work has to be read:

1. **A line break splits a word and carries no marker.** Both transcriptions wrap the line at the
   margin, not at the word boundary, and neither marks the split. Any tokeniser that treats a line
   break as a word break invents ~15 % one-rune tokens that do not exist.
2. **The enciphered pages really do carry ~8 % single-rune tokens; the solved page carries none.**
   Their rune distribution is proportional to the corpus monogram (χ² = 28.0 on 28 df — exactly the
   expected value for "no preference"), so this is not a null *rune*. Both independent transcriptions
   place them at the same absolute rune positions (230 of 230 nested, Jaccard 0.943), so it is a
   property of the book, not of one transcriber.

The first finding is a bug we had. The second is new and it is a live structural lead.

## 1. The line-break rule, proved on the solved page

The PARABLE page is transcribed as

```
PARABLE.LIKE THE INSTAR T
UNNELING TO THE SURFACE.
WE MUST SHED OUR OWN C
IRCUMFERENCES. FIND TH
E DIVINITY WITHIN AND EMERGE.
```

so `T|UNNELING`, `C|IRCUMFERENCES` and `TH|E` are single words. Rule A: *a line joins the previous
line unless the previous line ends with a separator*. Applied to the PARABLE it returns exactly

```
[7, 4, 2, 6, 7, 2, 2, 7, 2, 4, 4, 3, 3, 14, 4, 2, 7, 5, 3, 6]
```

20 tokens and **zero** single-rune artefacts. (Rune lengths, not letter lengths: `ᚦ` is one rune for
`TH`, `ᛝ` one rune for `ING`.) Rule B — also merging a single-rune first token of a line into the
previous word — changes nothing on the control and only 7.96 % → 7.75 % on the corpus, so it is not
needed.

### What the old tokeniser cost

| tokeniser | tokens | mean length | single-rune | TVD vs English |
|---|---|---|---|---|
| split at every line break (what earlier lanes effectively did) | 3518 | 3.555 | 14.35 % | 0.215 |
| **rule A** | **3066** | **4.080** | **7.96 %** | **0.182** |

The word counts quoted in earlier lanes (3 226 with `-` only, 3 344 with `-` and `.`, 3 900 mean
length) inherited this. They are superseded by **3 066 tokens, 12 508 runes, mean 4.080** on the
relikd transcription and **2 956 tokens, 12 508 runes, mean 4.231** on krisyotam.

## 2. The right English control is English encoded into runes

Comparing rune lengths against English *letter* lengths is biased: the runic spelling compresses
`TH`→`ᚦ`, `ING`→`ᛝ`, so the same sentence is shorter in runes. Encoding the KJV into runes with the
repo's own transliteration (`skipdecode.eng_to_idx`) gives a mean of **3.721** runes/word against
3.989 letters/word.

| variant | tokens | mean | TVD vs English-in-runes |
|---|---|---|---|
| LP2 as transcribed | 3066 | 4.080 | 0.1516 |
| LP2 minus single-rune tokens | 2822 | 4.346 | 0.1065 |
| LP2 with single-rune tokens merged into the next word | 2822 | 4.432 | 0.1192 |

Two things follow.

* Dropping the single-rune tokens is the better reading of the two repairs (0.1065 vs 0.1192), i.e.
  they behave like filler that sits *between* words rather than like debris of a broken word.
* Even after the repair, LP2's tokens are **0.63 runes longer per word** than the English register,
  with a systematic excess from length 6 upward. Removing the single-rune tokens cannot fix that,
  because it is a shift, not a spike.

The second point is the uncomfortable one: under a boundary-preserving substitution cipher the token
lengths *are* the plaintext word lengths, and they do not look like English word lengths. So one of
three holds — the visible tokenisation is not the plaintext word division (deletion/transposition
inside words), the plaintext register is not English, or there is a second class of inserted material
whose members are two runes long. This is recorded as **K-OPEN-12** and it is a caveat on every
word-level bar we own, including the deletion-class ceiling of lane 204.

## 3. The transcriptions are the same rune stream

Ordering the relikd chunks by *numeric* first page (lexicographic order puts `p15-22` before `p3-7`
and silently misaligns everything after it — that bug cost one debugging round here):

| quantity | relikd | krisyotam |
|---|---|---|
| runes of enciphered text | 12 508 | 12 508 |
| rune stream identical | **yes** | |
| token starts | 3066 | 2956 |
| shared starts (Jaccard) | 2956 | 0.964 |
| single-rune positions | 244 | 230 |
| shared (Jaccard) | 230 | 0.943 |

The streams are byte-identical, so the ciphertext *content* is settled and only the separator
placement is a transcription opinion — and it is a 96 %-reliable opinion. That is a much better place
to be than the earlier note "89 doublets here, 86 there" suggested.

## 4. Side finding: a 256-cell table on pages 40–53

The relikd transcription of pages 40–53 contains 32 rows × 8 columns = **256 cells**, each a
two-character code:

```
3N 3p 2l 36 1b 3v 26 33      1W 49 2a 3g 47 04 33 3W
21 3M 0F 0X 1g 2H 0x 1R      1n 3I 2r 0P 2U 16 2L 2D   ...
```

First character ∈ {0,1,2,3,4}; second character from a 60-symbol alphabet
(`0-9 A-Z` minus nothing plus `a-w` minus `f`): `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdeghijklmnopqrstuvwx`.
161 distinct values over 256 cells, so it is not a permutation. It is exactly the material that the
krisyotam transcription replaced with its 18 `&` and 9 `$` placeholders — content we have been
discarding as noise. Uninterpreted; recorded as **K-EXT-07** with the table itself preserved in
`data/sources/relikd_p40-53.txt`.

## Named limits

* One English reference (KJV, 4 000 words). The 0.63-rune residual is measured against it and would
  move with a different register; upstream R36 added GREEK/HEBREW/NORSE registers for the same reason.
* Rule A assumes the transcribers mark *every* other word boundary, which the PARABLE confirms for
  the one page where the plaintext is known. On enciphered pages the rule is applied blind.
* The single-rune count is a count of *tokens*, not of runes: 244 tokens out of 2.1 % of the runes.
  Whether they are inserted filler or spurious separators is not settled here (K-OPEN-11).
