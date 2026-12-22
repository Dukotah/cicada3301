"""R50-L1 shared: LP2 printed word lengths with layout metadata, parsed straight from the raw transcription.

Conventions (verified against data/krisyotam_runes.txt, see RESULTS.md section 1):
  rune chars  -> runes (Gematria Primus index via lp.gematria)
  '-'         -> word separator
  '.'         -> sentence end (also a word separator)
  '/' + '\n'  -> physical line end; NOT a word separator (458/604 lines end mid-word, words continue)
  '%'         -> page end; like '/', NOT a word separator (32 words run across a page break; matches r49lib)
  '$' section, '&' paragraph -> word separators
  digits/§    -> ignored (the 1..5 list numbers on pages 36-38, one '7'); they never sit inside a word
Pages 0..54 = LP2 (12,956 runes). Matches round49/r49lib.lp2_structure() exactly (checked in phaseA.py).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "src"))


PAGE_SPLITS_WORDS = False   # loader convention: a page break, like a line break, does not end a word


def parse():
    from lp import gematria as gp
    txt = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    words = []          # list of dicts
    cur = []
    pg = 0
    line = 0
    line_in_page = 0
    flags = {"sent_start": True, "para_start": True, "sect_start": True, "page_start": True}
    pending = dict(flags)
    started_line = None
    lines_spanned = set()
    seen_rune_on_page = False

    def flush():
        nonlocal cur, pending, lines_spanned, started_line
        if cur:
            words.append(dict(runes=cur, L=len(cur), page=pg, line=started_line, line_in_page=lip0,
                              spans_line=len(lines_spanned) > 1, **pending))
            pending = {"sent_start": False, "para_start": False, "sect_start": False, "page_start": False}
        cur = []
        lines_spanned = set()
        started_line = None

    lip0 = 0
    for ch in txt:
        if ch in gp.RUNE_TO_IDX:
            if not cur:
                started_line = line
                lip0 = line_in_page
            cur.append(gp.RUNE_TO_IDX[ch])
            lines_spanned.add(line)
            seen_rune_on_page = True
        elif ch in "-":
            flush()
        elif ch == ".":
            flush(); pending["sent_start"] = True
        elif ch == "&":
            flush(); pending["para_start"] = True; pending["sent_start"] = True
        elif ch == "$":
            flush(); pending["sect_start"] = True; pending["sent_start"] = True
        elif ch == "%":
            if PAGE_SPLITS_WORDS:
                flush()
            if seen_rune_on_page:
                pg += 1
                line_in_page = 0
                seen_rune_on_page = False
            pending["page_start"] = True
        elif ch == "\n":
            line += 1
            line_in_page += 1
        # '/' and digits: ignored
        if pg >= 55:
            break
    words = [w for w in words if w["page"] < 55]
    return words


def lengths():
    return np.array([w["L"] for w in parse()], dtype=np.int64)


if __name__ == "__main__":
    W = parse()
    L = np.array([w["L"] for w in W])
    print(len(W), L.sum(), np.bincount(L))
