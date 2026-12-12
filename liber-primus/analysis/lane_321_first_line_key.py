"""Lane 321: the first line of a page as that page's key - a hypothesis the map has never tried.

Every unsolved page opens with a short line: page 17 with fifteen runes, page 20 with sixteen, then a
blank line and the body.  That is a book-structure fact the master transcription carries explicitly
('/' delimits lines) and nothing on this map has used it as cipher material - the searches so far
tried keys from the book's vocabulary, from generator seeds, and every short repeating key, but never
a key that the page itself supplies.

Three shapes of that idea, all cheap:
  * the first line's rune *indices* repeat as the key for the whole page;
  * the first line's Gematria *values* mod 29 repeat instead - the values are primes, not indices, so
    this is a different keystream from the same source;
  * the first line read backwards, in case the header is written rtl.

Each is decoded with the repair-aware two-draw decoder and judged by adjacency.  Controls: a page
generated from its own first line used as a key must come back, and the same must hold for the
value-mod-29 variant.

The report also prints the first lines themselves with their lengths, because a header that is
visibly not a title would be evidence against the idea even without a decode.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_318_four_keys import dp_key  # noqa: E402
from lane_285_vigenere_check import to_idx  # noqa: E402

CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
VALUES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79,
          83, 89, 97, 101, 103, 107, 109]
Q = 0.775


def parse_lines():
    """pages -> list of lines, each a list of rune indices"""
    IDX = m277.IDX
    raw = open(os.path.join(m277.LP, "data", "sources", "rtkd_master.txt"), encoding="utf-8").read()
    body = raw.split("Page     : %", 1)[1] if "Page     : %" in raw else raw
    pages, page, line = [], [], []
    for ch in body:
        if ch in IDX:
            page.append(IDX[ch])
            line.append(IDX[ch])
        elif ch == "/":
            if line:
                page.append(None)   # line marker
            line = []
        elif ch == "%":
            pages.append(page)
            page, line = [], []
    if page:
        pages.append(page)
    out = []
    for page in pages:
        lines, cur = [], []
        for v in page:
            if v is None:
                if cur:
                    lines.append(cur)
                cur = []
            else:
                cur.append(v)
        if cur:
            lines.append(cur)
        out.append(lines)
    return out


def encode_with_key(plain, key, q, rng):
    out, pos = [], 0
    for p in plain:
        v = (p + key[pos % len(key)]) % 29
        pos += 1
        if out and v == out[-1] and rng.rand() < q:
            v = (out[-1] + 1 + int(rng.randint(28))) % 29
            pos += 1
        out.append(v)
    return np.array(out, dtype=np.int32)


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    lines = parse_lines()
    out = {"controls": {}, "pages": {}, "first_lines": {}}

    def variants(ln):
        idx = [int(v) for v in ln]
        val = [(VALUES[v] % 29) for v in idx]
        return {"index": idx, "value": val, "index_rev": list(reversed(idx)),
                "value_rev": list(reversed(val))}

    # control: real English enciphered with a real first line as its key.  An unsolved page cannot
    # serve as the control's plaintext - it is not English, and a first version of this lane used one
    # anyway and scored -5.3, which proves only that noise decodes as noise.
    deep = json.load(open(os.path.join(m277.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    english = (to_idx(deep["pages"]["13"]["best_text"]) + to_idx(deep["pages"]["14"]["best_text"]))
    for src in (17, 20, 2):
        for name in ("index", "value"):
            key = variants(lines[src - 1][0])[name]
            cq = encode_with_key(english, key, Q, np.random.RandomState(3301))
            s, path = dp_key(cq, key, LOG)
            tag = "page%d_%s" % (src, name)
            out["controls"][tag] = {
                "key_len": len(key), "score": round(s, 4),
                "overlap": round(sum(1 for a, b in zip(path, english) if a == b) / len(english), 3),
                "text": render(path[:44])}
            print("control", tag, out["controls"][tag], flush=True)

    for n, txt in enumerate(pages, start=1):
        if n in CLEARTEXT or len(txt) < 40:
            continue
        if not lines[n - 1]:
            continue
        first = lines[n - 1][0]
        c = np.array([m277.IDX[ch] for ch in txt], dtype=np.int32)
        out["first_lines"][str(n)] = {"len": len(first),
                                      "text": render(first)}
        best = None
        for name, key in variants(first).items():
            if not key:
                continue
            s, path = dp_key(c, key, LOG)
            text = render(path)
            cert = phrase_score(text, lex)
            row = {"variant": name, "score": round(s, 4), "cert": cert, "text": text[:60]}
            if best is None or (cert["pairs"], s) > (best["cert"]["pairs"], best["score"]):
                best = row
        out["pages"][str(n)] = best
        print(n, "first-line len", len(first), best["variant"], best["score"],
              best["cert"]["pairs"], flush=True)
    ranked = sorted(out["pages"].items(),
                    key=lambda kv: (-kv[1]["cert"]["pairs"], -kv[1]["score"]))
    out["best"] = [[k, v["variant"], v["score"], v["cert"]["pairs"]] for k, v in ranked[:8]]
    out["pair_hits"] = [[k, v["cert"]["pairs"]] for k, v in ranked if v["cert"]["pairs"] > 0]
    print(json.dumps(out["best"], ensure_ascii=False))
    print("PAIRS", out["pair_hits"])
    with open(os.path.join(m264.LP, "analysis", "lane_321_first_line_key.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
