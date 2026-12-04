"""SWEEPROW/1 persistence for lane #26 (doctrine R3; analysis/round19/I2/SWEEPROW.md), shared by both family-1 halves.

Every screen decode, real and surrogate, is adjudicated on its rune indices and written as one SWEEPROW row (with the
optional `degenerate` field) to OUT/sweep/<stream>.jsonl, whose line 1 is the header. kid format (with the header,
enough to regenerate the decode):  "<stream>|<family>|<key id>|<sign>|<offset>|<atbash>|<register>".
"""
import json, os, sys

_A = None


def adj(LP):
    global _A
    if _A is None:
        sys.path.insert(0, os.path.join(LP, "analysis", "round19", "I2"))
        import adjudicate
        _A = adjudicate
    return _A


def kid(stream, fam, key, sign, off, atb, reg):
    return f"{stream}|{fam}|{key}|{sign:+d}|{off}|{atb}|{reg}"


def row(LP, plain_idx, k):
    A = adj(LP)
    r = A.to_row(A.adjudicate([int(v) for v in plain_idx]), k, with_degenerate=True)
    return json.dumps(r, separators=(",", ":"))


def header(LP, sweep_id, **extra):
    A = adj(LP)
    return A.header(sweep_id, with_degenerate=True, **extra)


class StreamStore:
    """One JSONL per stream. Opened fresh ('w') when a stream starts, so a resumed run never leaves a partial file."""

    def __init__(self, OUT, stream, hdr):
        os.makedirs(os.path.join(OUT, "sweep"), exist_ok=True)
        self.path = os.path.join(OUT, "sweep", f"{stream}.jsonl")
        self.f = open(self.path, "w", encoding="utf-8")
        self.f.write(json.dumps(dict(hdr, stream=stream)) + "\n")
        self.n = 0

    def write(self, rows):
        self.f.write("\n".join(rows) + "\n"); self.n += len(rows)

    def close(self):
        self.f.close()
