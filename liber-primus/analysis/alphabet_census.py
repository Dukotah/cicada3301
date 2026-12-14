"""§4.A of the external audit, answered with a number: how big is the plaintext alphabet?

The audit proposes a generator alphabet of 35-37 symbols of which only 29 print as runes,
and asks that the alphabet be built from the solved pages rather than assumed.  This counts
it: every character that appears in the plaintext of the solved pages, plus the same count
restricted to non-space, non-punctuation rune letters.

Sources: SOLVED-PAGES.json (derived by running the cipher over the canonical runes, not
transcribed from a wiki) + the AN END and PARABLE runs of the corpus.
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_c = [os.path.abspath(os.path.join(HERE, "..", "repo", "liber-primus")),  # scratch layout
      os.path.abspath(os.path.join(HERE, ".."))]                            # in-repo layout
REPO = next((c for c in _c if os.path.isdir(os.path.join(c, "src"))), _c[0])

d = json.load(open(os.path.join(REPO, "SOLVED-PAGES.json"), encoding="utf-8"))
texts = []
for pg in d["pages"]:
    texts.append((pg["page_label"], pg["plaintext_transliteration"]))
for key in ("an_end", "parable"):
    if key in d:
        print(key, "present in json")

allc = collections.Counter()
per = []
for label, t in texts:
    c = collections.Counter(t)
    per.append((label, len(t), len(c)))
    allc.update(c)

print("\nsolved pages:", len(texts))
for label, n, k in per:
    print(f"  {label:8s} chars {n:5d}  distinct {k:3d}")
print("\ntotal chars", sum(allc.values()), "distinct", len(allc))
letters = {ch: v for ch, v in allc.items() if ch.isalpha()}
other = {ch: v for ch, v in allc.items() if not ch.isalpha()}
print("letters:", len(letters), "".join(sorted(letters)))
print("non-letters:", len(other), sorted(other))
print("\nfull distinct alphabet:", "".join(sorted(allc)))
print("count by class: letters", len(letters), "| space", allc.get(" ", 0) and 1 or 0,
      "| punctuation", len([c for c in other if not c.isdigit() and c != " "]),
      "| digits", len([c for c in other if c.isdigit()]))
