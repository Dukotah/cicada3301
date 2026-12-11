"""Lane 167 -- how often do these transcriptions get isa/naud wrong, measured on text whose reading is known?

Lane 165: on 14 LP2 pages, 53 of 154 cells the corpus calls isa (ᛁ) print with the naud glyph (ink 215 vs 132 px,
distance to the ᚾ template ~38 bits -- the same as true ᚾ cells), and no ᚾ cell reads as ᛁ.  Lane 166: the second
community transcription (relikd) is the *same text* (0 disagreements in 7 321 aligned positions), so text cannot
adjudicate; only the reader's own accuracy can.

LP1 is solved, so its runes spell English.  That makes the reader's isa/naud error rate a measurable quantity: if a
ᛁ were written where the word needs ᚾ, the word would not be English, and swapping that one rune would fix it.
Method: transliterate the solved pages to Latin, split into words, look each up in the KJV vocabulary; then, for every
word that fails, retry with a single ᛁ<->ᚾ swap and see whether the swap alone repairs it.

A reader with a clean pair scores 0 repairs over ~hundreds of ᛁ/ᚾ occurrences.  That number is the answer to whether
the 53 disputed LP2 cells are the reader's habit or the book's type.
"""
import sys, os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "relikd")

M = dict(zip("ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ",
             ["f","u","th","o","r","c","g","w","h","n","i","j","eo","p","x","s","t","b","e","m","l","ng","oe","d","a","ae","y","ia","ea"]))
RUNES = set(M)
SEPS = "•⁜⁘⁚⁖\n\t ,.;:!?-\"'()"

vocab = set()
for line in open(os.path.join(HERE, "..", "data", "kjv.txt"), encoding="utf-8", errors="ignore"):
    for w in re.findall(r"[a-z]+", line.lower()):
        vocab.add(w)
print("KJV vocabulary: %d words" % len(vocab))

def latin(runes):
    return "".join(M[c] for c in runes)

files = ["solved_0_warning", "solved_0_wisdom", "solved_0_koan_1", "solved_0_loss_of_divinity", "solved_p57_parable"]
tot_isa = tot_naud = words = bad = repaired = 0
detail = collections.Counter()
for f in files:
    t = open(os.path.join(D, f + ".txt"), encoding="utf-8").read()
    tot_isa += t.count("ᛁ")
    tot_naud += t.count("ᚾ")
    for raw in re.split("[•⁜⁘⁚⁖\n\t ,.;:!?\"'()-]+", t):
        w = "".join(c for c in raw if c in RUNES)
        if not w:
            continue
        words += 1
        s = latin(w)
        if s in vocab:
            continue
        bad += 1
        # try every single isa<->naud swap
        fixed = None
        for i, c in enumerate(w):
            if c in "ᛁᚾ":
                sw = w[:i] + ("ᚾ" if c == "ᛁ" else "ᛁ") + w[i+1:]
                if latin(sw) in vocab:
                    fixed = (c, latin(sw))
                    break
        if fixed:
            repaired += 1
            detail[(f, fixed[0])] += 1

print("solved pages: %d words, %d not in vocabulary (%.3f), of which a single ᛁ<->ᚾ swap repairs %d"
      % (words, bad, bad / words, repaired))
print("ᛁ occurrences %d, ᚾ occurrences %d  =>  reader error rate on the pair <= %d/%d = %.4f"
      % (tot_isa, tot_naud, repaired, tot_isa + tot_naud, repaired / (tot_isa + tot_naud)))
for (f, c), n in detail.most_common(8):
    print("   %s: %d words fixed by swapping %s" % (f, n, c))
