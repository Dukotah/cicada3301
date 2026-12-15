"""C25 reference encipherers: the three admitted constructions with a GIVEN keystream (decode p = c + sign*k mod M).

Same constructions as challenges/c11_alt_constructions.py (keyskip control, V-DELETE, V-SILENT), written against
an explicit keystream so that a KEYLANG program can drive them. Used by the self-test, the dev mock and the
(private) sealed-mock generator.

  keyskip   mod 29. If the cipher rune would repeat the previous printed rune, skip the key symbol with
            probability supp (= EXACT_SUPP) and retry with the same plaintext rune.
  V-DELETE  mod 29. Strict filter (a repeat always skips the key symbol), then every cipher rune is deleted with
            probability 0.187; a deleted rune takes its plaintext rune and its key symbol(s) with it.
  V-SILENT  mod 36. Plaintext has 30 symbols (29 runes + word space 29); strict filter over all 36 symbols;
            cipher symbols >= 29 are not printed. The keystream is taken mod 36.
"""
import random

from codelength import DELTA, EXACT_SUPP, N

MOD = {"keyskip": 29, "V-DELETE": 29, "V-SILENT": 36}


def encipher(P, K, construction, sign, rng, n=None):
    """P: plaintext symbols (V-SILENT: 0..29 with 29 = space; otherwise 0..28). K: keystream ints (any size; taken
    mod M). Returns (C printed runes, printed_plain, key_symbols_used). Raises IndexError if K is too short."""
    M = MOD[construction]
    out, plain = [], []
    j, cp = 0, None
    if construction == "keyskip":
        for p in P:
            while True:
                c = (p - sign * K[j]) % M
                if cp is not None and c == cp and rng.random() < EXACT_SUPP:
                    j += 1
                    continue
                break
            out.append(c)
            plain.append(p)
            cp = c
            j += 1
            if n is not None and len(out) >= n:
                break
        return out, plain, j
    for p in P:
        c = (p - sign * K[j]) % M
        while c == cp:
            j += 1
            c = (p - sign * K[j]) % M
        cp = c
        j += 1
        if construction == "V-DELETE":
            if rng.random() >= DELTA:
                out.append(c)
                plain.append(p)
        else:
            if c < N:
                out.append(c)
                plain.append(p)
        if n is not None and len(out) >= n:
            break
    return out, plain, j


def encipher_to_length(P, K, construction, sign, n, seed):
    """Encipher a prefix of P so that exactly n runes are printed."""
    rng = random.Random(seed)
    C, pl, used = encipher(P, K, construction, sign, rng, n)
    if len(C) < n:
        raise ValueError(f"plaintext too short: {len(C)} printed < {n}")
    return C[:n], pl[:n], used
