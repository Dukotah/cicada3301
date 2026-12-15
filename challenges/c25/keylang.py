"""KEYLANG v1 (C25 "The shortest key"): parser, interpreter and the prefix-free program code L(f).

Frozen at publication; see challenges/c25/KEYLANG.md for the language reference. Pure Python + numpy, deterministic.

A *program* is a header (construction, sign, offset) plus an expression e(n) over the key position n. The keystream
is k[j] = e(offset + j) mod M for j = 0, 1, 2, ...  (M = 29 for keyskip and V-DELETE, M = 36 for V-SILENT).
Decoding relation (repo convention, lp.ciphers): p = (c + sign * k) mod M.

Text syntax (one program per file; '#' starts a comment; whitespace is free):

    <construction> <sign> <offset> : <expr>
    keyskip - 1234 : phi(prime(n))
    V-DELETE + 0 : prime(n) xor (n*7)

    construction  keyskip | V-DELETE | V-SILENT      sign  + | -      offset  a non-negative integer
    expr          := xorexpr
    xorexpr       := addexpr ('xor' addexpr)*                    (lowest precedence, left-assoc)
    addexpr       := mulexpr (('+'|'-') mulexpr)*
    mulexpr       := atom (('*'|'//'|'%') atom)*
    atom          := 'n' | INT | '(' expr ')' | FUNC '(' expr ')' | 'S' '(' expr ')'
                   | 'interleave' '(' expr ',' expr ')' | 'at' '(' expr ',' affine ')'
    affine        := INT | 'n' | INT '*' 'n' | 'n' '+' INT | INT '*' 'n' '+' INT      (a*n + b, a, b >= 0)
    FUNC          := prime | phi | sigma | pi | fib | gem | digitsum | popcount

THE CODE L(f) (bits). A program is written in Polish (prefix) order: header, then each node's type codeword followed
by its children (and for literals / at() the Elias-gamma code of the integer(s)). Because every node type has a
fixed arity and the type codewords form a prefix code, a complete prefix-order string can be parsed with no
end marker, so the set of all program codewords is prefix-free and Kraft gives  sum_f 2^-L(f) <= 1.
(Header: construction 1 or 2 bits from {0, 10, 11}; sign 1 bit; offset gamma(offset+1). Type codeword lengths:
TYPE_BITS below, Kraft sum 0.96875 <= 1. Literal v >= 0: gamma(v+1) = 2*floor(log2(v+1))+1 bits.)
The 16-node cap and invalid programs only remove codewords, which keeps the Kraft sum <= 1.
"""
import math
import re

import numpy as np

CONSTRUCTIONS = ("keyskip", "V-DELETE", "V-SILENT")
CONS_BITS = {"keyskip": 1, "V-DELETE": 2, "V-SILENT": 2}           # codewords 0, 10, 11
MODULUS = {"keyskip": 29, "V-DELETE": 29, "V-SILENT": 36}
MAX_NODES = 16
UNARY = ("prime", "phi", "sigma", "pi", "fib", "gem", "digitsum", "popcount", "S")
BINARY = ("+", "-", "*", "//", "%", "xor", "interleave")
TYPE_BITS = {"n": 2, "lit": 3,
             "+": 4, "*": 4, "prime": 4, "phi": 4,
             "-": 5, "//": 5, "%": 5, "xor": 5, "sigma": 5, "pi": 5, "fib": 5, "gem": 5, "S": 5,
             "digitsum": 6, "popcount": 6, "at": 6, "interleave": 6}
assert sum(2.0 ** -b for b in TYPE_BITS.values()) <= 1.0

# ---- bounds (exceeding any of them makes the program INVALID; deterministic, no wall-clock limits)
MAX_BITS = 16384           # every intermediate value: |x| < 2^16384
MAX_DOMAIN = 1 << 21       # longest sequence prefix any node may be asked for (at() re-indexing)
MAX_OFFSET = 1 << 20
SIEVE_CAP = 1 << 24        # phi / sigma / pi arguments must be <= 2^24; prime(i) needs i < 1,000,000
MAX_PRIME_INDEX = 1_000_000
MAX_FIB = 23000
GP_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101,
             103, 107, 109]


class KeylangError(Exception):
    """Parse error or invalid program (bound exceeded, domain error). An invalid program is not credited."""


# ----------------------------------------------------------------------------------------------- Elias gamma
def gamma_bits(m):
    """Elias-gamma length of a positive integer m."""
    if m < 1:
        raise KeylangError("gamma code needs m >= 1")
    return 2 * (m.bit_length() - 1) + 1


def gamma_code(m):
    b = bin(m)[2:]
    return "0" * (len(b) - 1) + b


def type_codewords():
    """Canonical prefix code with the lengths in TYPE_BITS (only lengths matter for L(f); this makes it explicit)."""
    items = sorted(TYPE_BITS.items(), key=lambda kv: (kv[1], kv[0]))
    code, out, prev = 0, {}, items[0][1]
    for name, ln in items:
        code <<= (ln - prev)
        prev = ln
        out[name] = format(code, f"0{ln}b")
        code += 1
    return out


_CW = type_codewords()


# ----------------------------------------------------------------------------------------------- AST
class Node:
    __slots__ = ("op", "kids", "val")

    def __init__(self, op, kids=(), val=None):
        self.op, self.kids, self.val = op, tuple(kids), val

    def nodes(self):
        return 1 + sum(k.nodes() for k in self.kids)

    def bits(self):
        b = TYPE_BITS[self.op]
        if self.op == "lit":
            b += gamma_bits(self.val + 1)
        elif self.op == "at":
            b += gamma_bits(self.val[0] + 1) + gamma_bits(self.val[1] + 1)
        return b + sum(k.bits() for k in self.kids)

    def code(self):
        s = _CW[self.op]
        if self.op == "lit":
            s += gamma_code(self.val + 1)
        elif self.op == "at":
            s += gamma_code(self.val[0] + 1) + gamma_code(self.val[1] + 1)
        return s + "".join(k.code() for k in self.kids)

    def __str__(self):
        o = self.op
        if o == "n":
            return "n"
        if o == "lit":
            return str(self.val)
        if o in UNARY:
            return f"{o}({self.kids[0]})"
        if o == "at":
            a, b = self.val
            return f"at({self.kids[0]}, {a}*n+{b})"
        if o == "interleave":
            return f"interleave({self.kids[0]}, {self.kids[1]})"
        return f"({self.kids[0]} {o} {self.kids[1]})"


class Program:
    def __init__(self, construction, sign, offset, expr):
        if construction not in CONSTRUCTIONS:
            raise KeylangError(f"unknown construction {construction!r}")
        if sign not in (-1, 1):
            raise KeylangError("sign must be + or -")
        if not 0 <= offset <= MAX_OFFSET:
            raise KeylangError(f"offset must be in [0, {MAX_OFFSET}]")
        if expr.nodes() > MAX_NODES:
            raise KeylangError(f"{expr.nodes()} nodes > {MAX_NODES}")
        self.construction, self.sign, self.offset, self.expr = construction, sign, offset, expr

    @property
    def modulus(self):
        return MODULUS[self.construction]

    def header_bits(self):
        return CONS_BITS[self.construction] + 1 + gamma_bits(self.offset + 1)

    def bits(self):
        """L(f): the prefix-free codelength of the whole program, in bits."""
        return self.header_bits() + self.expr.bits()

    def code(self):
        c = {"keyskip": "0", "V-DELETE": "10", "V-SILENT": "11"}[self.construction]
        return c + ("1" if self.sign > 0 else "0") + gamma_code(self.offset + 1) + self.expr.code()

    def __str__(self):
        return f"{self.construction} {'+' if self.sign > 0 else '-'} {self.offset} : {self.expr}"

    def keystream(self, length):
        """k[j] = e(offset + j) mod M for j < length, as an int64 numpy array."""
        vals = evaluate(self.expr, self.offset + length)
        M = self.modulus
        return np.array([v % M for v in vals[self.offset:]], dtype=np.int64)


# ----------------------------------------------------------------------------------------------- parser
_TOK = re.compile(r"\s*(//|\d+|[A-Za-z_][A-Za-z_0-9]*|[-+*%(),:])")


def _tokens(s):
    s = s.strip()
    out, i = [], 0
    while i < len(s):
        m = _TOK.match(s, i)
        if not m:
            if s[i:].strip() == "":
                break
            raise KeylangError(f"cannot tokenise at {s[i:i + 12]!r}")
        out.append(m.group(1))
        i = m.end()
    return out


class _P:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def eat(self, x=None):
        tok = self.peek()
        if tok is None or (x is not None and tok != x):
            raise KeylangError(f"expected {x!r}, got {tok!r}")
        self.i += 1
        return tok

    def expr(self):
        node = self.add()
        while self.peek() == "xor":
            self.eat()
            node = Node("xor", (node, self.add()))
        return node

    def add(self):
        node = self.mul()
        while self.peek() in ("+", "-"):
            op = self.eat()
            node = Node(op, (node, self.mul()))
        return node

    def mul(self):
        node = self.atom()
        while self.peek() in ("*", "//", "%"):
            op = self.eat()
            node = Node(op, (node, self.atom()))
        return node

    def affine(self):
        """a*n+b in any of the forms INT | n | INT*n | n+INT | INT*n+INT."""
        a, b = 0, 0
        tok = self.peek()
        if tok == "n":
            self.eat()
            a = 1
        elif tok is not None and tok.isdigit():
            v = int(self.eat())
            if self.peek() == "*":
                self.eat()
                self.eat("n")
                a = v
            else:
                return 0, v
        else:
            raise KeylangError("at(): second argument must be a*n+b with integer literals")
        if self.peek() == "+":
            self.eat()
            t = self.eat()
            if not t.isdigit():
                raise KeylangError("at(): b must be an integer literal")
            b = int(t)
        return a, b

    def atom(self):
        tok = self.peek()
        if tok is None:
            raise KeylangError("unexpected end of expression")
        if tok == "(":
            self.eat()
            e = self.expr()
            self.eat(")")
            return e
        if tok.isdigit():
            self.eat()
            return Node("lit", val=int(tok))
        if tok == "n":
            self.eat()
            return Node("n")
        if tok in UNARY:
            self.eat()
            self.eat("(")
            e = self.expr()
            self.eat(")")
            return Node(tok, (e,))
        if tok == "interleave":
            self.eat()
            self.eat("(")
            a = self.expr()
            self.eat(",")
            b = self.expr()
            self.eat(")")
            return Node("interleave", (a, b))
        if tok == "at":
            self.eat()
            self.eat("(")
            e = self.expr()
            self.eat(",")
            ab = self.affine()
            self.eat(")")
            return Node("at", (e,), val=ab)
        raise KeylangError(f"unexpected token {tok!r}")


def parse_expr(s):
    p = _P(_tokens(s))
    e = p.expr()
    if p.peek() is not None:
        raise KeylangError(f"trailing input at {p.peek()!r}")
    return e


def parse_program(text, default_header=None):
    """Parse '<construction> <sign> <offset> : <expr>' (comments with '#'). With default_header=(cons, sign, off),
    a bare expression is accepted too (used by --cost)."""
    lines = [ln.split("#", 1)[0] for ln in text.splitlines()]
    s = " ".join(ln.strip() for ln in lines if ln.strip())
    if ":" in s:
        head, body = s.split(":", 1)
        h = head.split()
        if len(h) != 3:
            raise KeylangError("header must be '<construction> <sign> <offset>'")
        cons = {c.lower(): c for c in CONSTRUCTIONS}.get(h[0].lower())
        if cons is None:
            raise KeylangError(f"unknown construction {h[0]!r}")
        if h[1] not in ("+", "-"):
            raise KeylangError("sign must be + or -")
        if not h[2].isdigit():
            raise KeylangError("offset must be a non-negative integer")
        return Program(cons, 1 if h[1] == "+" else -1, int(h[2]), parse_expr(body))
    if default_header is None:
        raise KeylangError("missing header '<construction> <sign> <offset> :'")
    return Program(*default_header, parse_expr(s))


# ----------------------------------------------------------------------------------------------- number theory
_SPF = None       # smallest-prime-factor table (int32), index 0..cap
_PRIMES = None


def _sieve(need):
    """Ensure the SPF sieve covers [0, need]. Grows in powers of two up to SIEVE_CAP."""
    global _SPF, _PRIMES
    if _SPF is not None and len(_SPF) > need:
        return
    if need > SIEVE_CAP:
        raise KeylangError(f"argument {need} exceeds the sieve cap 2^24")
    cap = 1 << max(16, int(need).bit_length())
    cap = min(cap, SIEVE_CAP)
    spf = np.zeros(cap + 1, dtype=np.int32)
    for p in range(2, int(cap ** 0.5) + 1):
        if spf[p] == 0:
            s = spf[p * p::p]
            s[s == 0] = p
    _PRIMES = np.nonzero(spf == 0)[0][2:].astype(np.int64)
    idx = _PRIMES
    spf[idx] = idx.astype(np.int32)
    _SPF = spf


def _prime_at(i):
    if i < 0 or i >= MAX_PRIME_INDEX:
        raise KeylangError(f"prime({i}) outside 0..{MAX_PRIME_INDEX - 1}")
    if _PRIMES is None or len(_PRIMES) <= i:
        m = i + 1
        bound = 64 if m < 6 else int(m * (math.log(m) + math.log(math.log(m)))) + 64
        _sieve(min(bound, SIEVE_CAP))
    return int(_PRIMES[i])


def _factor(x):
    out = []
    while x > 1:
        p = int(_SPF[x])
        e = 0
        while x % p == 0:
            x //= p
            e += 1
        out.append((p, e))
    return out


def _phi(x):
    if x < 0 or x > SIEVE_CAP:
        raise KeylangError(f"phi({x}) outside 0..2^24")
    if x == 0:
        return 0
    _sieve(x)
    r = x
    for p, _ in _factor(x):
        r -= r // p
    return r


def _sigma(x):
    if x < 0 or x > SIEVE_CAP:
        raise KeylangError(f"sigma({x}) outside 0..2^24")
    if x == 0:
        return 0
    _sieve(x)
    r = 1
    for p, e in _factor(x):
        r *= (p ** (e + 1) - 1) // (p - 1)
    return r


def _pi(x):
    if x > SIEVE_CAP:
        raise KeylangError(f"pi({x}) outside ..2^24")
    if x < 2:
        return 0
    _sieve(x)
    return int(np.searchsorted(_PRIMES, x, side="right"))


_FIB = [0, 1]


def _fib(i):
    if i < 0 or i > MAX_FIB:
        raise KeylangError(f"fib({i}) outside 0..{MAX_FIB}")
    while len(_FIB) <= i:
        _FIB.append(_FIB[-1] + _FIB[-2])
    return _FIB[i]


def _chk(vals):
    lim = MAX_BITS
    for v in vals:
        if v.bit_length() >= lim:
            raise KeylangError("integer magnitude bound 2^16384 exceeded")
    return vals


# ----------------------------------------------------------------------------------------------- interpreter
def evaluate(node, length):
    """The sequence e(0), ..., e(length-1) as a list of Python ints. Raises KeylangError if invalid."""
    if length > MAX_DOMAIN:
        raise KeylangError("sequence domain bound exceeded")
    o = node.op
    if o == "n":
        return list(range(length))
    if o == "lit":
        return [node.val] * length
    if o == "at":
        a, b = node.val
        need = a * (length - 1) + b + 1 if length else 0
        if need > MAX_DOMAIN:
            raise KeylangError("at(): re-indexed domain too large")
        x = evaluate(node.kids[0], need)
        return [x[a * i + b] for i in range(length)]
    if o == "interleave":
        x = evaluate(node.kids[0], (length + 1) // 2)
        y = evaluate(node.kids[1], length // 2)
        return [x[i >> 1] if i % 2 == 0 else y[i >> 1] for i in range(length)]
    if o in UNARY:
        x = evaluate(node.kids[0], length)
        if o == "S":
            out, s = [], 0
            for v in x:
                s += v
                out.append(s)
            return _chk(out)
        if o == "prime":
            mx = max(x) if x else 0
            mn = min(x) if x else 0
            if mn < 0 or mx >= MAX_PRIME_INDEX:
                raise KeylangError("prime(): index outside 0..999999")
            _prime_at(mx)
            P = _PRIMES
            return [int(P[v]) for v in x]
        if o == "phi":
            return [_phi(v) for v in x]
        if o == "sigma":
            return _chk([_sigma(v) for v in x])
        if o == "pi":
            return [_pi(v) for v in x]
        if o == "fib":
            return [_fib(v) for v in x]
        if o == "gem":
            return [GP_PRIMES[v % 29] for v in x]
        if o == "digitsum":
            return [sum(map(int, str(abs(v)))) for v in x]
        if o == "popcount":
            return [bin(abs(v)).count("1") for v in x]
    a = evaluate(node.kids[0], length)
    b = evaluate(node.kids[1], length)
    if o == "+":
        return _chk([u + v for u, v in zip(a, b)])
    if o == "-":
        return _chk([u - v for u, v in zip(a, b)])
    if o == "*":
        for u, v in zip(a, b):
            if u.bit_length() + v.bit_length() > MAX_BITS:
                raise KeylangError("integer magnitude bound 2^16384 exceeded")
        return [u * v for u, v in zip(a, b)]
    if o in ("//", "%"):
        if any(v == 0 for v in b):
            raise KeylangError("division by zero")
        return [u // v for u, v in zip(a, b)] if o == "//" else [u % v for u, v in zip(a, b)]
    if o == "xor":
        return [u ^ v for u, v in zip(a, b)]
    raise KeylangError(f"unknown op {o}")


# ----------------------------------------------------------------------------------------------- enumeration
def random_expr(rng, max_nodes=MAX_NODES, depth=0, lit_max=64):
    """A random expression (used by the calibration's random program search). Biased towards small trees."""
    leaf_p = 0.25 + 0.15 * depth
    if max_nodes <= 1 or rng.random() < leaf_p:
        return Node("n") if rng.random() < 0.6 else Node("lit", val=rng.randrange(lit_max))
    r = rng.random()
    if r < 0.45 or max_nodes < 3:
        op = rng.choice(UNARY + ("at",))
        kid = random_expr(rng, max_nodes - 1, depth + 1, lit_max)
        if op == "at":
            return Node("at", (kid,), val=(rng.randrange(1, 5), rng.randrange(lit_max)))
        return Node(op, (kid,))
    op = rng.choice(BINARY)
    left_budget = rng.randrange(1, max_nodes - 1)
    a = random_expr(rng, left_budget, depth + 1, lit_max)
    b = random_expr(rng, max_nodes - 1 - a.nodes(), depth + 1, lit_max)
    return Node(op, (a, b))


def random_program(rng, max_offset=4096):
    while True:
        e = random_expr(rng)
        if e.nodes() <= MAX_NODES:
            break
    return Program(rng.choice(CONSTRUCTIONS), rng.choice((-1, 1)), rng.randrange(max_offset), e)


def enumerate_exprs(max_nodes, lits=(0, 1, 2)):
    """All expressions with at most max_nodes nodes over a small literal set (tests: Kraft sum on a finite slice).
    at() uses (a, b) in {(1,0), (2,1)}."""
    memo = {}

    def gen(k):
        if k in memo:
            return memo[k]
        out = []
        if k == 1:
            out = [Node("n")] + [Node("lit", val=v) for v in lits]
        else:
            for op in UNARY:
                out += [Node(op, (c,)) for c in gen(k - 1)]
            out += [Node("at", (c,), val=ab) for c in gen(k - 1) for ab in ((1, 0), (2, 1))]
            for op in BINARY:
                for i in range(1, k - 1):
                    for a in gen(i):
                        for b in gen(k - 1 - i):
                            out.append(Node(op, (a, b)))
        memo[k] = out
        return out
    return [e for k in range(1, max_nodes + 1) for e in gen(k)]
