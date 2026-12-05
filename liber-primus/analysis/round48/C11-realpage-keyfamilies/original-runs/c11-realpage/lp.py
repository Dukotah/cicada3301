"""Liber Primus toolkit: parsing, Gematria Primus, ciphers, scoring."""
import re, math, collections

RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
LATIN = ["F","U","TH","O","R","C","G","W","H","N","I","J","EO","P","X","S",
         "T","B","E","M","L","NG","OE","D","A","AE","Y","IA","EA"]
PRIMES = [2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97,101,103,107,109]
N = 29
R2I = {r: i for i, r in enumerate(RUNES)}
MASTER = "DATA/iddqd/liber-primus__transcription--master/liber-primus__transcription--master.txt"


def load_pages():
    raw = open(MASTER, encoding="utf-8").read()
    body = raw[raw.index("\n\n") + 2:]  # skip delimiter legend
    pages = [p for p in body.split("%")]
    return [p for p in pages if any(c in R2I for c in p)]


def runes_only(text):
    return [R2I[c] for c in text if c in R2I]


def words(text):
    """List of words (lists of rune indices), splitting on any delimiter."""
    out = []
    for w in re.split(r"[^" + RUNES + "]+", text.replace("/\n", "").replace("/", "")):
        if w:
            out.append([R2I[c] for c in w])
    return out


def to_latin(idx):
    return "".join(LATIN[i] for i in idx)


def render(text, idx):
    """Put decrypted indices back into the punctuation skeleton of text."""
    it = iter(idx)
    s = []
    for c in text:
        if c in R2I:
            s.append(LATIN[next(it)])
        elif c == "-":
            s.append(" ")
        elif c in ".&$§":
            s.append(". " if c == "." else "\n")
        elif c in "/\n%":
            continue
        else:
            s.append(c)
    return "".join(s)


def ioc(idx):
    c = collections.Counter(idx); n = len(idx)
    return sum(v * (v - 1) for v in c.values()) / (n * (n - 1) / N) if n > 1 else 0


def doublet_rate(idx):
    return sum(1 for a, b in zip(idx, idx[1:]) if a == b) / max(1, len(idx) - 1)


# ---------------- scoring: rune-level n-gram model built from solved plaintext
def latin_to_runes(s):
    """Greedy convert Latin text to rune indices (longest match first)."""
    s = re.sub(r"[^A-Z]", "", s.upper().replace("K", "C").replace("Q", "C").replace("V", "U").replace("Z", "S"))
    multi = sorted([(l, i) for i, l in enumerate(LATIN)], key=lambda x: -len(x[0]))
    out = []; j = 0
    # handle ING before NG, IO==IA
    while j < len(s):
        if s.startswith("ING", j): out.append(21); j += 3; continue
        if s.startswith("IO", j): out.append(27); j += 2; continue
        for l, i in multi:
            if s.startswith(l, j):
                out.append(i); j += len(l); break
        else:
            j += 1
    return out


class Scorer:
    def __init__(self, corpus_idx, n=3):
        self.n = n
        self.c = collections.Counter()
        self.ctx = collections.Counter()
        for k in range(len(corpus_idx) - n + 1):
            g = tuple(corpus_idx[k:k + n]); self.c[g] += 1; self.ctx[g[:-1]] += 1
        self.uni = collections.Counter(corpus_idx); self.tot = len(corpus_idx)

    def score(self, idx):
        s = 0.0; n = self.n
        for k in range(n - 1, len(idx)):
            g = tuple(idx[k - n + 1:k + 1])
            s += math.log((self.c[g] + 0.1) / (self.ctx[g[:-1]] + 0.1 * N))
        return s / max(1, len(idx) - n + 1)
