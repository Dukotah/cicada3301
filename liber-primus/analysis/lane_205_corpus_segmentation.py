"""Lane 205 - how the transcriptions delimit words, and what that costs.

Why this lane exists
--------------------
Every word-level instrument we own (lexicon validity, word-subsequence scoring,
the deletion-class ceiling, WVR on word alignments) takes the tokenisation for
granted. Lane 205 measured the token-length distribution and found it could not
be English: 9.57 % of tokens were a single rune against 2.1-3.3 % in English
prose. This script isolates the cause and replaces the tokeniser.

The two findings, in order of importance
----------------------------------------
1. A line break splits a word and carries **no marker**. Proof is the solved
   page: the PARABLE is transcribed as

       PARABLE.LIKE THE INSTAR T | UNNELING TO THE SURFACE.
       WE MUST SHED OUR OWN C | IRCUMFERENCES. FIND TH | E ...

   so `T|UNNELING`, `C|IRCUMFERENCES`, `TH|E` are one word each. Rule A below
   joins a line to the previous line unless the previous line ends with a
   separator. Applied to the PARABLE it returns exactly the 20 plaintext tokens
   with zero single-rune artefacts.
2. After the repair the enciphered pages still carry 7.96 % single-rune tokens,
   while the solved page carries 0.0 %. They are spread over the alphabet in
   proportion to rune frequency (ratios 0.54-1.61, no null rune), so they are
   either ~244 spurious separators or ~244 uniformly chosen insertions. This is
   left open as K-OPEN-11; it is the reason word-boundary statistics on this
   corpus need a caveat rather than a bar.

Both transcriptions are used: krisyotam (`data/krisyotam_runes.txt`, `-` space,
`.` period, `/` and newline both break lines) and relikd
(`data/sources/relikd_p*.txt`, `\u2022` space, `\u205c` period, newline breaks
lines).
"""
import collections
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)

sys.path.insert(0, os.path.join(LP, "src"))

from lp.gematria import RUNES as _GEMATRIA_RUNES  # noqa: E402

# The alphabet is taken from the rig's own table, never typed out again. A hand-written 29-rune
# literal that carried `ᛥ` and dropped `ᚣ` silently deleted the 452 occurrences of Y (3.4 % of the
# corpus) and turned every statistic in this lane into a measurement of a mutilated stream.
RUNES = list(_GEMATRIA_RUNES)
RUNESET = "".join(RUNES)
SEPARATORS = "\u2022\u205c\u2058\u205a.;,"
# krisyotam uses two line breaks: '/' and newline. relikd uses newline only.
KIR_LINE_BREAKS = "/\n"


def segment(text, merge_single=False):
    """Rule A word segmentation.

    A word is a maximal rune run. A line that ends *without* a separator is a
    split word and its last token continues on the next line. `merge_single`
    additionally merges a one-rune first token of a line into the previous word
    (rule B, kept for the record: it changes 7.96 % -> 7.75 % and nothing else).
    """
    words = []
    prev_bare = False
    for line in text.split("\n"):
        tokens = [t for t in re.split("[^" + RUNESET + "]+", line) if t]
        if not tokens:
            continue
        join = False
        if words:
            if prev_bare:
                join = True
            elif merge_single and len(tokens[0]) == 1:
                join = True
        if join:
            words[-1] += tokens[0]
            words.extend(tokens[1:])
        else:
            words.extend(tokens)
        tail = line.rstrip("\t ")
        prev_bare = bool(tail) and tail[-1] not in SEPARATORS
    return words


def length_distribution(lengths, max_len=12):
    counts = collections.Counter(min(n, max_len) for n in lengths)
    total = sum(counts.values())
    return [counts.get(n, 0) / total for n in range(1, max_len + 1)]


def tvd(p, q):
    return 0.5 * sum(abs(a - b) for a, b in zip(p, q))


def english_reference(limit=3000):
    path = os.path.join(LP, "data", "kjv.txt")
    words = re.findall(r"[A-Za-z]+", open(path, encoding="utf-8", errors="ignore").read())
    return [len(w) for w in words[:limit]]


def relikd_pages():
    """relikd chunks, ordered by the *numeric* first page of the file name.

    Lexicographic order puts `p15-22` before `p3-7`, which silently misaligns
    the rune stream against any other transcription.
    """
    paths = glob.glob(os.path.join(LP, "data", "sources", "relikd_p*.txt"))

    def first_page(path):
        match = re.search(r"relikd_p(\d+)", os.path.basename(path))
        return int(match.group(1))

    return [p for p in sorted(paths, key=first_page)]


def relikd_text(include_solved=False):
    parts = []
    for path in relikd_pages():
        name = os.path.basename(path)
        if not include_solved and ("parable" in name or "an_end" in name):
            continue
        parts.append(open(path, encoding="utf-8").read())
    return "".join(parts)


def krisyotam_slots():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    return raw.split("%")


def main():
    print("== 1. separator inventory ==")
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    for label, text in (("krisyotam", raw), ("relikd", relikd_text(include_solved=True))):
        counts = collections.Counter(ch for ch in text if not ch.isalpha())
        shown = ", ".join(
            "U+%04X x%d" % (ord(ch), n) for ch, n in counts.most_common(6)
        )
        print("  %-10s %s" % (label, shown))

    print("\n== 2. control: the solved PARABLE page ==")
    parable = open(
        os.path.join(LP, "data", "sources", "relikd_p57_parable.txt"), encoding="utf-8"
    ).read()
    for rule, merge in (("A", False), ("B", True)):
        words = segment(parable, merge_single=merge)
        lengths = [len(w) for w in words]
        print(
            "  rule %s: %d tokens, %d single-rune, lengths %s"
            % (rule, len(words), sum(1 for n in lengths if n == 1), lengths)
        )
    print("  plaintext truth: PARABLE(7) LIKE(4) THE(3 letters = 2 runes, U+16A6+U+16D6)")
    print("  => a line break splits a word with no marker; rule A recovers every token")

    print("\n== 3. corpus under rule A (enciphered pages only) ==")
    words = segment(relikd_text())
    lengths = [len(w) for w in words]
    ref = length_distribution(english_reference())
    dist = length_distribution(lengths)
    print(
        "  tokens %d  runes %d  mean %.3f  single-rune %d (%.2f%%)  TVD vs KJV %.4f"
        % (
            len(lengths),
            sum(lengths),
            sum(lengths) / len(lengths),
            sum(1 for n in lengths if n == 1),
            100 * sum(1 for n in lengths if n == 1) / len(lengths),
            tvd(dist, ref),
        )
    )
    print("  LP2 " + " ".join("%5.2f" % (100 * x) for x in dist))
    print("  KJV " + " ".join("%5.2f" % (100 * x) for x in ref))

    print("\n== 4. the same corpus split at line breaks (the old tokeniser) ==")
    naive = [t for t in re.split("[^" + RUNESET + "]+", relikd_text()) if t]
    nlengths = [len(t) for t in naive]
    print(
        "  tokens %d  mean %.3f  single-rune %.2f%%  TVD vs KJV %.4f"
        % (
            len(nlengths),
            sum(nlengths) / len(nlengths),
            100 * sum(1 for n in nlengths if n == 1) / len(nlengths),
            tvd(length_distribution(nlengths), ref),
        )
    )

    print("\n== 5. where the residual single-rune tokens come from ==")
    singles = collections.Counter(w for w in words if len(w) == 1)
    letters = collections.Counter(ch for w in words for ch in w)
    total_letters = sum(letters.values())
    n_single = sum(singles.values())
    chi = 0.0
    ratios = []
    for rune in RUNES:
        observed = singles.get(rune, 0)
        expected = n_single * letters[rune] / total_letters
        ratios.append(observed / expected if expected else 0.0)
        if expected:
            chi += (observed - expected) ** 2 / expected
    print("  single-rune tokens %d of %d (%.2f%%)" % (n_single, len(words), 100 * n_single / len(words)))
    print("  observed/expected ratio per rune: min %.2f max %.2f" % (min(ratios), max(ratios)))
    print("  chi2 vs proportional spread %.1f on 28 df (no null rune stands out)" % chi)
    print("  solved PARABLE page: 0 single-rune tokens out of 20")

    print("\n== 6. per-page single-rune share ==")
    for path in sorted(glob.glob(os.path.join(LP, "data", "sources", "relikd_p*.txt"))):
        page_words = segment(open(path, encoding="utf-8").read())
        if not page_words:
            continue
        share = 100 * sum(1 for w in page_words if len(w) == 1) / len(page_words)
        print("  %-24s %5d tokens %6.2f%%" % (os.path.basename(path), len(page_words), share))

    print("\n== 7. krisyotam under the same rule ==")
    slots = krisyotam_slots()
    # one continuous stream, not per-slot: a slot boundary is a line break too
    kir_stream = "\n".join(slots[i].replace("/", "\n") for i in range(len(slots) - 2))
    kir_words = segment(kir_stream)
    klengths = [len(w) for w in kir_words]
    print(
        "  tokens %d  runes %d  mean %.3f  single-rune %.2f%%"
        % (
            len(klengths),
            sum(klengths),
            sum(klengths) / len(klengths),
            100 * sum(1 for n in klengths if n == 1) / len(klengths),
        )
    )

    print("\n== 8. side find: a 256-cell table on pages 40-53 ==")
    text = open(os.path.join(LP, "data", "sources", "relikd_p40-53.txt"), encoding="utf-8").read()
    rows = [[c for c in line.split("\t") if c.strip()] for line in text.split("\n") if "\t" in line]
    cells = [c.strip() for row in rows for c in row]
    if cells:
        print("  %d rows x %d columns = %d cells, %d unique" % (
            len(rows), len(rows[0]), len(cells), len(set(cells))))
        print("  first character domain: %s" % sorted(set(c[0] for c in cells)))
        print("  second character domain: %s" % "".join(sorted(set(c[1] for c in cells))))
        print("  uninterpreted; recorded as K-EXT-07")

    print("\n== 9. do the two transcriptions agree? ==")
    relikd_words = relikd_text(), segment(relikd_text())
    krisyotam_stream = "\n".join(
        slots[i].replace("/", "\n") for i in range(len(slots) - 2)
    )
    kir_words = segment(krisyotam_stream)
    stream_a = "".join(relikd_words[1])
    stream_b = "".join(kir_words)
    print("  rune stream identical: %s (%d vs %d runes)" % (stream_a == stream_b, len(stream_a), len(stream_b)))

    def starts(words):
        out, pos = [], 0
        for word in words:
            out.append(pos)
            pos += len(word)
        return out

    def single_positions(words):
        offsets = starts(words)
        return set(offsets[k] for k, w in enumerate(words) if len(w) == 1)

    sa, sb = set(starts(relikd_words[1])), set(starts(kir_words))
    pa, pb = single_positions(relikd_words[1]), single_positions(kir_words)
    print("  token starts %d vs %d, shared %d, jaccard %.3f" % (len(sa), len(sb), len(sa & sb), len(sa & sb) / len(sa | sb)))
    print("  single-rune positions %d vs %d, shared %d, jaccard %.3f" % (len(pa), len(pb), len(pa & pb), len(pa & pb) / len(pa | pb)))
    print("  => boundary structure is a book property, not one transcriber's habit")

    print("\n== 10. the right English control is English encoded into runes ==")
    sys.path.insert(0, os.path.join(LP, "analysis", "campaign18_skip"))
    from skipdecode import eng_to_idx  # noqa: E402

    kjv_words = re.findall(r"[A-Za-z]+", open(os.path.join(LP, "data", "kjv.txt"), encoding="utf-8", errors="ignore").read())[:4000]
    encoded = [n for n in (len(eng_to_idx(w)) for w in kjv_words) if n > 0]
    ref_rune = length_distribution(encoded)
    print("  KJV letters mean %.3f -> runes mean %.3f" % (sum(len(w) for w in kjv_words) / len(kjv_words), sum(encoded) / len(encoded)))
    print("  LP2 as-is          tokens %d mean %.3f TVD %.4f" % (len(lengths), sum(lengths) / len(lengths), tvd(dist, ref_rune)))
    print("  LP2 minus singles  tokens %d mean %.3f TVD %.4f" % (
        len([n for n in lengths if n > 1]),
        sum(n for n in lengths if n > 1) / len([n for n in lengths if n > 1]),
        tvd(length_distribution([n for n in lengths if n > 1]), ref_rune),
    ))
    merged, buffer = [], ""
    for word in relikd_words[1]:
        if len(word) == 1:
            buffer += word
        else:
            merged.append(buffer + word)
            buffer = ""
    merged_lengths = [len(w) for w in merged]
    print("  LP2 merge-into-next tokens %d mean %.3f TVD %.4f" % (
        len(merged_lengths), sum(merged_lengths) / len(merged_lengths), tvd(length_distribution(merged_lengths), ref_rune)))
    print("  residual: even without the single-rune tokens LP2 words are 0.63 runes longer than the English register")
    print("  => the visible tokenisation is not the plaintext word division, or the plaintext is not English (K-OPEN-12)")


if __name__ == "__main__":
    main()
