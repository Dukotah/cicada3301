"""Shared pure-Python + NumPy helper library for Round 52 (C28, #82): Tell M3L from the coin.

Zero scipy / numba dependencies. Reuses canonical LP2 stream and audited corpus cache
with SPEC Section 4 cleaning slices and round51/I1-lettercount-instruments/lw.py mapping.
"""
from __future__ import annotations

import hashlib
import math
import os
import re
import sys
import unicodedata
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.abspath(os.path.join(LP, ".."))
CACHE_DIR = "/var/storage/cicada3301_cpu_cache/corpora"

N = 29
LP2_N = 12956
LP2_W = 2896
LP2_D = 86
PINNED_SUPP = 0.813
PINNED_P0 = (1.0 - PINNED_SUPP) / N            # 0.187 / 29 = 0.00644827586...
MATCHED_P0 = LP2_D / (LP2_N - 1)               # 86 / 12955 = 0.00663836356...
MATCHED_SUPP = 1.0 - N * MATCHED_P0            # 0.80748745658...
LP2_STREAM_SHA256 = "023312066df471005264b9cbe7997cb77d2a9a6a2dc9b3316d22674023af1585"

# Exact 22-rune letter-wise map from round51/I1-lettercount-instruments/lw.py
SING = {
    "F": 0, "U": 1, "V": 1, "O": 3, "R": 4, "C": 5, "K": 5, "Q": 5, "G": 6, "W": 7,
    "H": 8, "N": 9, "I": 10, "J": 11, "P": 13, "X": 14, "S": 15, "Z": 15, "T": 16,
    "B": 17, "E": 18, "M": 19, "L": 20, "D": 23, "A": 24, "Y": 26,
}

# Canonical Gematria Primus runes (index 0..28)
RUNES = [
    "\u16a0", "\u16a2", "\u16a6", "\u16a9", "\u16b1", "\u16b3", "\u16b7", "\u16b9",
    "\u16bb", "\u16be", "\u16c1", "\u16c4", "\u16c7", "\u16c8", "\u16c9", "\u16cb",
    "\u16cf", "\u16d2", "\u16d6", "\u16d7", "\u16da", "\u16dd", "\u16df", "\u16de",
    "\u16aa", "\u16ab", "\u16a3", "\u16e1", "\u16e0",
]
RUNE_TO_IDX = {r: i for i, r in enumerate(RUNES)}

EN_FILES = [
    "pg2701_moby_dick.txt",
    "pg1342_pride_prejudice.txt",
    "pg1661_sherlock.txt",
    "pg205_walden.txt",
    "pg132_art_of_war.txt",
    "pg2680_meditations.txt",
]

LA_FILES = [
    "pg218_caesar_bello_gallico_1_4_la.txt",
    "pg18837_caesar_bello_gallico_5_8_la.txt",
    "pg227_virgil_aeneid_la.txt",
    "pg231_virgil_georgicon_la.txt",
    "pg23306_descartes_meditationes_la.txt",
    "pg28233_newton_principia_la.txt",
    "pg33849_augustine_confessiones_la.txt",
]

OE_FILES = [
    "oedt_ang_train.txt",
    "oedt_ang_dev.txt",
    "oedt_ang_test.txt",
]


def load_lp2():
    """Load canonical unsolved LP2 stream (55 segments, 12,956 runes) directly from krisyotam_runes.txt."""
    path = os.path.join(LP, "data", "krisyotam_runes.txt")
    txt = open(path, encoding="utf-8").read()
    segs = [s for s in txt.split("%") if any(ch in RUNE_TO_IDX for ch in s)][:55]
    ct, page, line, col, word = [], [], [], [], []
    w = 0
    ln = -1
    for pg, seg in enumerate(segs):
        for raw_line in seg.replace("\n", "/").split("/"):
            if not any(ch in RUNE_TO_IDX for ch in raw_line):
                for ch in raw_line:
                    if ch in "$&":
                        w += 1
                continue
            ln += 1
            c_idx = 0
            for ch in raw_line:
                if ch in RUNE_TO_IDX:
                    ct.append(RUNE_TO_IDX[ch])
                    page.append(pg)
                    line.append(ln)
                    col.append(c_idx)
                    word.append(w)
                    c_idx += 1
                elif ch in "-.$&":
                    w += 1
    ct_a = np.asarray(ct, dtype=np.int64)
    page_a = np.asarray(page, dtype=np.int64)
    line_a = np.asarray(line, dtype=np.int64)
    col_a = np.asarray(col, dtype=np.int64)
    word_a = np.asarray(word, dtype=np.int64)
    wfirst = np.r_[True, word_a[1:] != word_a[:-1]]
    wlast = np.r_[word_a[1:] != word_a[:-1], True]
    _, w_inv, w_cnt = np.unique(word_a, return_inverse=True, return_counts=True)
    wstarts_idx = np.flatnonzero(wfirst)
    wlens = word_a[wstarts_idx]
    _, order = np.unique(wlens, return_index=True)
    # word lengths in stream order
    lens = w_cnt[w_inv[wstarts_idx]]
    sha = hashlib.sha256(",".join(str(int(x)) for x in ct_a).encode()).hexdigest()
    lfirst = np.r_[True, line_a[1:] != line_a[:-1]]
    llast = np.r_[line_a[1:] != line_a[:-1], True]
    pfirst = np.r_[True, page_a[1:] != page_a[:-1]]
    return {
        "ct": ct_a,
        "page": page_a,
        "line": line_a,
        "col": col_a,
        "word": word_a,
        "wfirst": wfirst,
        "wlast": wlast,
        "wlen": w_cnt[w_inv],
        "lens": lens,
        "lfirst": lfirst,
        "llast": llast,
        "pfirst": pfirst,
        "n_pages": int(page_a.max() + 1),
        "n_lines": int(line_a.max() + 1),
        "n_words": int(len(lens)),
        "stream_sha256": sha,
    }


def _strip_pg_wrapper(text: str) -> str:
    a = text.find("*** START")
    if a >= 0:
        nl = text.find("\n", a)
        text = text[nl + 1 if nl >= 0 else a:]
    b = text.find("*** END")
    if b >= 0:
        text = text[:b]
    return text


def clean_corpus_text(filename: str, raw: str) -> str:
    """Apply SPEC Section 4 mandatory cleaning slices."""
    if filename == "pg23306_descartes_meditationes_la.txt":
        lines = raw.splitlines()
        return "\n".join(lines[145:2225])  # 1-indexed L146..2225
    if filename == "pg33849_augustine_confessiones_la.txt":
        lines = raw.splitlines()
        body = "\n".join(lines[:11842])    # strip back matter L11843+
        body = _strip_pg_wrapper(body)
        body = re.sub(r"\[Sidenote:[^\]]*\]", " ", body, flags=re.S)
        return body
    if filename == "pg28233_newton_principia_la.txt":
        lines = raw.splitlines()
        body = "\n".join(lines[:14113])    # strip ERRATA L14114+
        body = _strip_pg_wrapper(body)
        # Strip English Transcriber's note block near top if present
        body = re.sub(r"(?i)transcriber'?s note.*?(?=\n\s*\n\s*\n|\Z)", " ", body, count=1, flags=re.S)
        return body
    if filename == "wikisource_gateless_gate_koans_en.txt":
        lines = raw.splitlines()
        body_lines = lines[3:]             # strip L1..L3 header
        out = []
        for idx_1, ln in enumerate(body_lines, start=4):
            if 20 <= idx_1 <= 23 and "See also" in ln:
                continue
            out.append(re.sub(r"<br\s*/?>", " ", ln, flags=re.I))
        return "\n".join(out)
    return _strip_pg_wrapper(raw)


def tokens_letterwise(text: str, lang: str) -> list[str]:
    t = text.upper()
    if lang in ("LA", "OE"):
        t = t.replace("\u00c6", "AE").replace("\u0152", "OE")  # Æ, Œ
    if lang == "LA":
        t = t.replace("J", "I")
    if lang == "OE":
        # Explicit 1:1 Old English letter folds so þ/ð are not silently dropped
        t = t.replace("\u00de", "T").replace("\u00d0", "D")   # Þ -> T, Ð -> D
    t = unicodedata.normalize("NFD", t)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.findall(r"[A-Z]+", t)


def load_register_word_lengths(register: str) -> tuple[np.ndarray, list[dict]]:
    """Load letter-wise word lengths for 'english', 'latin', or 'old_english'."""
    if register == "english":
        files, lang = EN_FILES, "EN"
    elif register == "latin":
        files, lang = LA_FILES, "LA"
    elif register == "old_english":
        files, lang = OE_FILES, "OE"
    else:
        raise ValueError(f"Unknown register: {register}")
    all_lens = []
    meta = []
    for fn in files:
        p = os.path.join(CACHE_DIR, fn)
        raw = open(p, encoding="utf-8", errors="ignore").read()
        cleaned = clean_corpus_text(fn, raw)
        toks = tokens_letterwise(cleaned, lang)
        lens = [len(w) for w in toks if w]
        all_lens.extend(lens)
        meta.append({"file": fn, "words": len(lens), "mean_len": float(np.mean(lens))})
    return np.asarray(all_lens, dtype=np.int64), meta


def word_len_pmf(lens: np.ndarray, l_max: int = 24) -> np.ndarray:
    """Empirical PMF of word lengths supported on 1..l_max (tail folded into l_max)."""
    clipped = np.clip(lens, 1, l_max)
    counts = np.bincount(clipped, minlength=l_max + 1)[1:].astype(np.float64)
    # tiny Laplace floor prevents -inf log-likelihood on rare lengths
    counts += 1e-6
    return counts / counts.sum()


def compute_gap_pmf(pmf_l: np.ndarray, q: float = 1.0 / N, max_gap: int = 2000) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Exact inter-doublet gap PMF f_gap(k) for G = sum_{m=1}^K L_m, K ~ Geom(q) (1-based).

    Uses exact linear recursion:
      f(0) = 0
      f(k) = q * P(L = k) + (1 - q) * sum_{l=1}^{min(k-1, Lmax)} P(L = l) * f(k - l)
    Returns (f_gap[0..max_gap], surv_gap[0..max_gap], eq_init[0..max_gap]) where:
      - f_gap[k] = P(next doublet is exactly k runes away)
      - surv_gap[k] = P(G > k) (for right-censored tail after last doublet)
      - eq_init[k] = P(first doublet offset from start is k) under stationary renewal start.
    """
    l_max = len(pmf_l)
    f = np.zeros(max_gap + 1, dtype=np.float64)
    p_rev = pmf_l[::-1]
    for k in range(1, max_gap + 1):
        val = q * pmf_l[k - 1] if k <= l_max else 0.0
        lo = max(0, k - l_max)
        seg = f[lo:k]
        if seg.size:
            val += (1.0 - q) * float(np.dot(seg, p_rev[l_max - seg.size:]))
        f[k] = val
    surv = np.maximum(1.0 - np.cumsum(f), 1e-300)
    # Stationary forward recurrence / first-doublet delay PMF from an arbitrary position:
    # P(first doublet at offset k) = q * (P(G >= k) / mu_G) * ? No:
    # By renewal theorem, the equilibrium delay from random position to next doublet has PMF:
    #   eq(k) = surv_gap[k-1] / E[G], for k >= 1.
    mu_g = float(np.sum(np.arange(1, l_max + 1) * pmf_l)) / q
    eq = np.zeros(max_gap + 1, dtype=np.float64)
    eq[1:] = surv[:-1] / mu_g
    eq = np.maximum(eq, 1e-300)
    return np.maximum(f, 1e-300), surv, eq


def doublets(ct: np.ndarray) -> np.ndarray:
    return np.flatnonzero(ct[1:] == ct[:-1])


_CS_CACHE: dict[int, np.ndarray] = {}


def sample_window_lens(all_lens: np.ndarray, n_runes: int, rng: np.random.Generator) -> np.ndarray:
    """Sample a contiguous corpus window of word lengths covering exact n_runes (last word truncated)."""
    key = id(all_lens)
    cs = _CS_CACHE.get(key)
    if cs is None or len(cs) != len(all_lens):
        cs = np.cumsum(all_lens)
        _CS_CACHE[key] = cs
    max_start = len(all_lens) - max(n_runes // 2, 100)
    start = int(rng.integers(0, max(1, max_start)))
    base = cs[start - 1] if start > 0 else 0
    end = int(np.searchsorted(cs, base + n_runes, side="left")) + 1
    end = min(end, len(all_lens))
    wl = all_lens[start:end].copy()
    over = int(wl.sum()) - n_runes
    if over > 0:
        wl[-1] -= over
    while len(wl) > 0 and wl[-1] <= 0:
        wl = wl[:-1]
    return wl


def starts_from_lens(wl: np.ndarray, n_runes: int) -> np.ndarray:
    ws = np.zeros(n_runes, dtype=bool)
    pos = np.concatenate([[0], np.cumsum(wl)[:-1]])
    ws[pos[pos < n_runes]] = True
    return ws


def gen_m3l_doublets(wl: np.ndarray, n_runes: int, rng: np.random.Generator, r_reset: float = 1.0) -> np.ndarray:
    """Exact doublet positions under M3L (uniform key, strict inside words, reset w.p. r_reset at true word starts)."""
    true_starts = np.cumsum(wl)[:-1]
    true_starts = true_starts[true_starts < n_runes]
    if r_reset < 1.0:
        keep = rng.random(len(true_starts)) < r_reset
        true_starts = true_starts[keep]
    fires = rng.random(len(true_starts)) < (1.0 / N)
    # doublet index d is first rune of the equal pair (d, d+1), so reset at position t gives doublet at d = t - 1
    return (true_starts[fires] - 1).astype(np.int64)


def gen_coin_doublets(n_runes: int, p0: float, rng: np.random.Generator) -> np.ndarray:
    """Exact doublet positions under homogeneous coin filter (independent Bernoulli p0 on each increment 1..n-1)."""
    return np.flatnonzero(rng.random(n_runes - 1) < p0).astype(np.int64)


def gen_coin_exact_n(n_runes: int, n_doublets: int, rng: np.random.Generator) -> np.ndarray:
    """Exact homogeneous coin conditioned on exactly n_doublets doublets."""
    return np.sort(rng.choice(n_runes - 1, size=n_doublets, replace=False)).astype(np.int64)


def gen_m3l_exact_n(all_lens: np.ndarray, n_runes: int, n_doublets: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Sample M3L word-start renewal stream conditioned on exact doublet count n_doublets (rejection sampling)."""
    while True:
        wl = sample_window_lens(all_lens, n_runes, rng)
        true_starts = np.cumsum(wl)[:-1]
        true_starts = true_starts[true_starts < n_runes]
        if len(true_starts) < n_doublets:
            continue
        # Direct exact conditional sampling given word count: pick n_doublets distinct true word starts!
        # Wait: exact rejection matches both W distribution and D=n_doublets!
        fires = rng.random(len(true_starts)) < (1.0 / N)
        if int(fires.sum()) == n_doublets:
            return (true_starts[fires] - 1).astype(np.int64), wl


def gen_periodic_doublets(n_runes: int, period: int, q: float, rng: np.random.Generator) -> np.ndarray:
    """Positive-control periodic word-start renewal stream with fixed word length = period and reset prob q."""
    starts = np.arange(period, n_runes, period, dtype=np.int64)
    fires = rng.random(len(starts)) < q
    return (starts[fires] - 1).astype(np.int64)


def gen_periodic_exact_n(n_runes: int, period: int, n_doublets: int, rng: np.random.Generator) -> np.ndarray:
    """Positive-control periodic word-start stream conditioned on exact n_doublets."""
    starts = np.arange(period, n_runes, period, dtype=np.int64)
    return np.sort(rng.choice(starts - 1, size=n_doublets, replace=False)).astype(np.int64)


def roc_auc_tpr(pos_scores: np.ndarray, neg_scores: np.ndarray, fpr: float = 0.05) -> dict:
    """Compute ROC AUC (Mann-Whitney), TPR at fixed FPR, threshold, and Wilson 95% CI (pure NumPy)."""
    pos = np.asarray(pos_scores, dtype=np.float64)
    neg = np.asarray(neg_scores, dtype=np.float64)
    # Orient automatically only if requested externally; here higher score = H1 (pos)
    diff = pos[:, None] - neg[None, :]
    auc = float((diff > 0).mean() + 0.5 * (diff == 0).mean())
    thr = float(np.quantile(neg, 1.0 - fpr))
    hits = int((pos > thr).sum())
    n = len(pos)
    tpr = hits / n
    # Also compute exact tie-aware false positive rate at thr
    emp_fpr = float((neg > thr).mean())
    lo, hi = wilson_ci(hits, n)
    return {
        "auc": round(auc, 6),
        "tpr_at_5pct_fpr": round(tpr, 6),
        "tpr_wilson95": [round(lo, 6), round(hi, 6)],
        "empirical_fpr": round(emp_fpr, 6),
        "threshold": round(thr, 6),
        "pos_mean": round(float(pos.mean()), 6),
        "pos_sd": round(float(pos.std()), 6),
        "neg_mean": round(float(neg.mean()), 6),
        "neg_sd": round(float(neg.std()), 6),
        "n_pos": int(n),
        "n_neg": int(len(neg)),
    }


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4 * n)) / n) / denom
    return max(0.0, center - half), min(1.0, center + half)


def log_binom_pmf(k: int, n: int, p: float) -> float:
    if k < 0 or k > n:
        return -1e300
    if p <= 0.0:
        return 0.0 if k == 0 else -1e300
    if p >= 1.0:
        return 0.0 if k == n else -1e300
    return (
        math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
        + k * math.log(p) + (n - k) * math.log1p(-p)
    )


def logsumexp(a: np.ndarray) -> float:
    m = float(np.max(a))
    if not math.isfinite(m):
        return m
    return m + math.log(float(np.sum(np.exp(a - m))))


def log_renewal_lik(d: np.ndarray, n_runes: int, f_gap: np.ndarray, surv_gap: np.ndarray, eq_init: np.ndarray) -> float:
    """Exact log-likelihood of doublet positions d (in 0..n_runes-2) under stationary thinned renewal process."""
    max_g = len(f_gap) - 1
    m = n_runes - 1
    if len(d) == 0:
        eq_tail = max(1.0 - float(np.sum(eq_init[1:min(m, max_g) + 1])), 1e-300)
        return math.log(eq_tail)
    ll = math.log(float(eq_init[min(int(d[0]) + 1, max_g)]))
    if len(d) > 1:
        gaps = np.diff(d)
        clipped = np.minimum(gaps, max_g)
        ll += float(np.sum(np.log(f_gap[clipped])))
    tail = (n_runes - 2) - int(d[-1])
    if tail > 0:
        ll += math.log(float(surv_gap[min(tail, max_g)]))
    return ll


def log_coin_lik(d: np.ndarray, n_runes: int, p0: float) -> float:
    k = len(d)
    m = n_runes - 1
    return k * math.log(p0) + (m - k) * math.log1p(-p0)


def _trunc_poly_pow(p: np.ndarray, exp: int, max_len: int) -> np.ndarray:
    """Exact polynomial exponentiation p^exp truncated to indices [0, max_len-1] via power-of-2 FFT."""
    res = np.array([1.0], dtype=np.float64)
    base = p[:max_len].copy()
    e = exp
    while e > 0:
        if e & 1:
            n_out = min(len(res) + len(base) - 1, max_len)
            n_fft = 1 << (len(res) + len(base) - 2).bit_length()
            res = np.fft.irfft(np.fft.rfft(res, n_fft) * np.fft.rfft(base, n_fft), n_fft)[:n_out]
            res = np.maximum(res, 0.0)
        e >>= 1
        if e > 0:
            n_out = min(2 * len(base) - 1, max_len)
            n_fft = 1 << (2 * len(base) - 2).bit_length()
            fb = np.fft.rfft(base, n_fft)
            base = np.fft.irfft(fb * fb, n_fft)[:n_out]
            base = np.maximum(base, 0.0)
    return res


def exact_prob_d_under_renewal(n_doublets: int, n_runes: int, pmf_l: np.ndarray, q: float = 1.0 / N) -> float:
    """Exact P(D = n_doublets | H1) for length-N renewal stream via truncated FFT + discrete convolution DP.

    Computes P(B = b) = P(S_b <= N-1 < S_{b+1}) where S_b = L_1 + ... + L_b with zero wraparound:
    jumps to b_lo via exact truncated FFT binary exponentiation, then steps b_lo..b_hi via exact
    np.convolve with pmf_l, and sums sum_b P(B = b) * Binom(n_doublets; b, q).
    """
    target = n_runes - 1
    l_max = len(pmf_l)
    p = np.zeros(l_max + 1, dtype=np.float64)
    p[1:] = pmf_l / pmf_l.sum()
    ls = np.arange(1, l_max + 1, dtype=np.float64)
    mu = float(np.sum(ls * p[1:]))
    var = float(np.sum(((ls - mu) ** 2) * p[1:]))
    if var < 1e-12:
        b_exact = target // int(round(mu))
        return math.exp(log_binom_pmf(n_doublets, b_exact, q))
    surv_l = np.cumsum(p[::-1])[::-1]  # surv_l[r] = P(L >= r)
    b_mean = target / mu
    b_sd = math.sqrt(max(1.0, target * var / (mu ** 3)))
    b_lo = max(1, int(math.floor(b_mean - 8.0 * b_sd)))
    b_hi = min(target, int(math.ceil(b_mean + 8.0 * b_sd)))

    dp = _trunc_poly_pow(p, b_lo, target + 1)
    tail_idx_lo = max(0, target - l_max + 1)
    nz = np.flatnonzero(dp > 1e-18)
    lo_idx = int(nz[0]) if len(nz) else 0
    hi_idx = min(target, int(nz[-1])) if len(nz) else -1
    cur = dp[lo_idx:hi_idx + 1] if hi_idx >= lo_idx else np.array([], dtype=np.float64)

    bs_list: list[int] = []
    pb_list: list[float] = []
    for b in range(b_lo, b_hi + 1):
        if len(cur) == 0:
            break
        ov_lo = max(lo_idx, tail_idx_lo)
        ov_hi = min(hi_idx, target)
        if ov_hi >= ov_lo:
            seg = cur[ov_lo - lo_idx:ov_hi - lo_idx + 1]
            req = target - np.arange(ov_lo, ov_hi + 1) + 1
            pb = float(np.dot(seg, surv_l[req]))
            if pb > 0.0:
                bs_list.append(b)
                pb_list.append(pb)
        if b < b_hi:
            nxt = np.convolve(cur, p[1:])
            nlo = lo_idx + 1
            nhi = min(nlo + len(nxt) - 1, target)
            if nhi < nlo:
                break
            nxt = nxt[:nhi - nlo + 1]
            nz2 = np.flatnonzero(nxt > 1e-22)
            if len(nz2) == 0:
                break
            lo_idx = nlo + int(nz2[0])
            hi_idx = nlo + int(nz2[-1])
            cur = nxt[int(nz2[0]):int(nz2[-1]) + 1]

    if not bs_list:
        return 0.0
    p_b = np.asarray(pb_list, dtype=np.float64)
    p_b /= p_b.sum()
    lps = np.array([log_binom_pmf(n_doublets, b, q) for b in bs_list], dtype=np.float64)
    return math.exp(logsumexp(np.log(p_b) + lps))
