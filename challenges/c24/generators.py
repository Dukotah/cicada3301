"""C24 reference generators: byte-exact pure-Python ports of three 2012-13-era PRNGs, reduced to 29 runes
(CHALLENGES.md, C24). Pinned against the REAL runtimes in vectors.json (built by make_vectors.py); the checker's
--self-test re-checks every port against every vector.

  java_keystream(state48 or seed, n, discard)  java.util.Random.nextInt(29)        48-bit LCG state
  glibc_keystream(words31 or seed, n, discard) glibc random() % 29, TYPE_3 (128-byte initstate/setstate buffer)
  py27_keystream(mt624+pos or seed, n, discard) Python 2.7 random.choice(29 items) = int(random() * 29), MT19937

No numpy, no imports beyond the standard library. Every function is deterministic and side-effect free.

State conventions (these are what a C24 state JSON names; see c24_prng_state.py for the schema):

* Java.  `state48` is the internal 48-bit LCG state BEFORE the first output, i.e. the value of the private field
  `Random.seed` right after construction.  `new Random(seed)` sets state48 = (seed ^ 0x5DEECE66D) & (2^48 - 1)
  (the "scramble"), so any 64-bit constructor seed maps to one state48 and every state48 is reachable.
* glibc. `words31` is the 31-word state array of a TYPE_3 random_data with rptr = state[0] and fptr = state[3]:
  exactly the int32 words 1..31 of the 128-byte buffer after `initstate(seed, buf, 128)` or after
  `setstate(buf)` on a buffer whose header word buf[0] is 3 (= MAX_TYPES * 0 + TYPE_3).  Words are unsigned
  32-bit here (glibc stores int32_t; the bits are the same).  `srandom(seed)` fills words31 from a 32-bit seed
  with the Park-Miller 16807 LCG and then discards 310 outputs; 310 = 10 * 31 so the pointers come back to
  rptr = 0, fptr = 3, and words31 after srandom is again in this layout.
* Python 2.7. `mt` = 624 words + `pos` (0..624), exactly `random.getstate()[1]` in Python 2.7
  (getstate() = (3, tuple(624 words + [pos]), gauss_next)).  `seed(n)` for an int/long n is init_by_array over
  the 32-bit little-endian chunks of abs(n), as Python 2.7's C random_seed does.

`discard` = number of generator OUTPUTS (calls of nextInt(29) / random() / choice()) thrown away before the
keystream starts.  For Java, a call of nextInt(29) that loops in the rejection branch is still ONE output.
"""

# ---------------------------------------------------------------- Java java.util.Random
J_MULT = 0x5DEECE66D
J_ADD = 0xB
J_MASK = (1 << 48) - 1
J_MULT_INV = pow(J_MULT, -1, 1 << 48)


def java_scramble(seed):
    """new Random(seed): the 48-bit internal state for a 64-bit (signed or unsigned) constructor seed."""
    return (int(seed) ^ J_MULT) & J_MASK


class JavaRandom:
    def __init__(self, seed=None, state48=None):
        if (seed is None) == (state48 is None):
            raise ValueError("give exactly one of seed, state48")
        self.state = java_scramble(seed) if state48 is None else int(state48) & J_MASK

    def next(self, bits):
        self.state = (self.state * J_MULT + J_ADD) & J_MASK
        r = self.state >> (48 - bits)
        return r - (1 << 32) if bits == 32 and r >= (1 << 31) else r

    def next_int(self, bound):
        """java.util.Random.nextInt(int bound), JLS/JDK 1.2+ algorithm, including the rejection loop."""
        if bound <= 0:
            raise ValueError("bound must be positive")
        if bound & -bound == bound:
            return (bound * self.next(31)) >> 31
        while True:
            bits = self.next(31)
            val = bits % bound
            if bits - val + (bound - 1) < (1 << 31):      # Java: (bits - val + (bound-1) < 0) is int overflow
                return val


def java_step_back(state48, n):
    """The state n LCG steps earlier (each nextInt(29) output that did not reject is one step)."""
    s = state48
    for _ in range(n):
        s = ((s - J_ADD) * J_MULT_INV) & J_MASK
    return s


def java_keystream(n, state48=None, seed=None, discard=0, bound=29):
    r = JavaRandom(seed=seed, state48=state48)
    for _ in range(discard):
        r.next_int(bound)
    return [r.next_int(bound) for _ in range(n)]


# ---------------------------------------------------------------- glibc random(), TYPE_3
G_DEG, G_SEP = 31, 3
U32 = 0xFFFFFFFF


def _c_div(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def glibc_srandom_words(seed):
    """__srandom_r for TYPE_3 (glibc 2.x random_r.c): the 31 words BEFORE the 310-output warm-up."""
    seed &= U32
    if seed == 0:
        seed = 1
    word = seed - (1 << 32) if seed >= (1 << 31) else seed       # int32_t word = seed
    st = [seed]
    for _ in range(1, G_DEG):
        hi = _c_div(word, 127773)
        lo = word - hi * 127773                                    # C remainder, sign of the dividend
        word = 16807 * lo - 2836 * hi
        if word < 0:
            word += 2147483647
        st.append(word & U32)
    return st


class GlibcRandom:
    """glibc random_r TYPE_3 with an explicit ring: words31 in buffer order, rptr = 0, fptr = 3."""

    def __init__(self, seed=None, words31=None):
        if (seed is None) == (words31 is None):
            raise ValueError("give exactly one of seed, words31")
        if words31 is None:
            self.st = glibc_srandom_words(seed)
            self.f, self.r = G_SEP, 0
            for _ in range(10 * G_DEG):
                self.random()
        else:
            if len(words31) != G_DEG:
                raise ValueError("words31 needs exactly 31 words")
            self.st = [int(w) & U32 for w in words31]
            self.f, self.r = G_SEP, 0

    def random(self):
        st, f, r = self.st, self.f, self.r
        val = (st[f] + st[r]) & U32
        st[f] = val
        f += 1
        if f >= G_DEG:
            f = 0
            r += 1
        else:
            r += 1
            if r >= G_DEG:
                r = 0
        self.f, self.r = f, r
        return val >> 1

    def buffer_words(self):
        """The 31 words rotated back to buffer layout (rptr = 0, fptr = 3), i.e. a valid words31 for `now`."""
        # the ring is a function of (f - r) mod 31 == 3 always; rotate so r is at 0
        return self.st[self.r:] + self.st[:self.r]


def glibc_keystream(n, words31=None, seed=None, discard=0, mod=29):
    g = GlibcRandom(seed=seed, words31=words31)
    for _ in range(discard):
        g.random()
    return [g.random() % mod for _ in range(n)]


def glibc_raw(n, words31=None, seed=None, discard=0):
    g = GlibcRandom(seed=seed, words31=words31)
    for _ in range(discard):
        g.random()
    return [g.random() for _ in range(n)]


# ---------------------------------------------------------------- Python 2.7 random (MT19937)
MT_N, MT_M = 624, 397


class MT19937:
    def __init__(self, seed=None, mt=None, pos=None):
        if mt is not None:
            if len(mt) != MT_N or pos is None or not 0 <= int(pos) <= MT_N:
                raise ValueError("mt needs 624 words and pos in 0..624")
            self.mt = [int(w) & U32 for w in mt]
            self.i = int(pos)
        elif seed is not None:
            self.seed(seed)
        else:
            raise ValueError("give seed or (mt, pos)")

    def _init_genrand(self, s):
        mt = [0] * MT_N
        mt[0] = s & U32
        for i in range(1, MT_N):
            mt[i] = (1812433253 * (mt[i - 1] ^ (mt[i - 1] >> 30)) + i) & U32
        self.mt, self.i = mt, MT_N

    def init_by_array(self, key):
        self._init_genrand(19650218)
        mt = self.mt
        i, j = 1, 0
        klen = len(key)
        for _ in range(max(MT_N, klen)):
            mt[i] = ((mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1664525)) + key[j] + j) & U32
            i += 1
            j += 1
            if i >= MT_N:
                mt[0] = mt[MT_N - 1]
                i = 1
            if j >= klen:
                j = 0
        for _ in range(MT_N - 1):
            mt[i] = ((mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1566083941)) - i) & U32
            i += 1
            if i >= MT_N:
                mt[0] = mt[MT_N - 1]
                i = 1
        mt[0] = 0x80000000
        self.i = MT_N

    def seed(self, n):
        """Python 2.7 random.seed(n) for an int/long n."""
        n = abs(int(n))
        key = []
        while n:
            key.append(n & U32)
            n >>= 32
        if not key:
            key = [0]
        self.init_by_array(key)

    def _twist(self):
        mt = self.mt
        for k in range(MT_N):
            y = (mt[k] & 0x80000000) | (mt[(k + 1) % MT_N] & 0x7FFFFFFF)
            mt[k] = mt[(k + MT_M) % MT_N] ^ (y >> 1) ^ (0x9908B0DF if y & 1 else 0)
        self.i = 0

    def genrand(self):
        if self.i >= MT_N:
            self._twist()
        y = self.mt[self.i]
        self.i += 1
        y ^= y >> 11
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        y ^= y >> 18
        return y

    def random(self):
        a = self.genrand() >> 5
        b = self.genrand() >> 6
        return (a * 67108864.0 + b) * (1.0 / 9007199254740992.0)

    def choice_index(self, n=29):
        """random.choice(seq) with len(seq) == n in Python 2.7: seq[int(self.random() * len(seq))]."""
        return int(self.random() * n)

    def getstate(self):
        return list(self.mt), self.i


def py27_keystream(n, mt=None, pos=None, seed=None, discard=0, k=29):
    g = MT19937(seed=seed, mt=mt, pos=pos)
    for _ in range(discard):
        g.random()
    return [g.choice_index(k) for _ in range(n)]


# ---------------------------------------------------------------- dispatch from a state JSON dict
GENERATORS = ("java.util.Random", "glibc.random", "python2.7.random")


def keystream_from_state(st, n):
    """Keystream of n rune indices from a C24 state dict (schema in c24_prng_state.py). Raises ValueError."""
    g = st.get("generator")
    d = int(st.get("discard", 0))
    if d < 0:
        raise ValueError("discard must be >= 0")
    if g == "java.util.Random":
        if "state48" in st:
            return java_keystream(n, state48=int(st["state48"]), discard=d)
        return java_keystream(n, seed=int(st["seed"]), discard=d)
    if g == "glibc.random":
        if "words31" in st:
            return glibc_keystream(n, words31=[int(w) for w in st["words31"]], discard=d)
        return glibc_keystream(n, seed=int(st["seed"]), discard=d)
    if g == "python2.7.random":
        if "mt" in st:
            return py27_keystream(n, mt=[int(w) for w in st["mt"]], pos=int(st["pos"]), discard=d)
        return py27_keystream(n, seed=int(st["seed"]), discard=d)
    raise ValueError(f"unknown generator {g!r}; expected one of {GENERATORS}")
