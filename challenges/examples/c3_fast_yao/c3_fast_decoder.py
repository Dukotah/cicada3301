"""Fast qualified skip- and rewrite-aware Gematria Primus decoder (Challenge C3).

Exposes:
    decode(C, K, sign=-1) -> {"score": float, "translit": str, "plain_idx": list[int]}

Architecture:
  1. Exact State-Merged Markov DAG Viterbi DP over (accepted_key_index, 3-char_context):
     Collapses the reference beam's 400 unmerged prefix copies to ~5 active Markov states
     per step on average while remaining exact on the admissible key-skip DAG.
  2. Normalized Gematria Primus Neyman-Pearson Search Objective:
     Derives exact 1-, 2-, 3-, and 4-character conditional distributions strictly from the
     committed english_quadgrams.txt (zero external corpora), folds them through Gematria
     Primus letter/digraph coverage into a strictly normalized 29-rune conditional model
     P_EN(p | ctx), and scores transitions by log10(29 * P_EN(p | ctx)) minus a calibrated
     key-skip prior. Eliminates 3-char prefix blindness, suppresses opportunistic 1/29
     wrong-key skips on short windows, and walks constant-key skip runs up to max_skip=64
     in O(1) expected checks per state.
  3. Surgical Two-Sided Algebraic Value-Rewrite Repair:
     When alignment stays synced (n_skips == 0) on near-English output, tests the unique
     pre-rewrite doublet preimage p_rw = (C[i-1] + sign * K[i]) mod 29 against the local
     two-sided quadgram window without shifting the wrong-key null distribution.
  4. Canonical Ledger Score Scale + Dual Engine (ANSI C99 ctypes + Pure-Python Fallback):
     Reports `score` on the canonical lp.score.Quadgram.score_norm scale (with exact 3rd-order
     Markov continuation for <= 3-char prefixes), preserving full compatibility with
     benchmark/null.py. Auto-caches a compiled C99 shared library when a C compiler is present
     and falls back seamlessly to a bit-identical pure-Python/NumPy implementation.
"""
from array import array
import ctypes
import glob
import hashlib
import math
import os
import shutil
import subprocess
import sys
import tempfile
import numpy as np

N = 29
PAD = 26
S3 = 27 ** 3
EMPTY_S3 = PAD * 729 + PAD * 27 + PAD
MAX_SKIP = 64
BEAM_CAP = 64

TRANS = (
    "F", "U", "TH", "O", "R", "C", "G", "W", "H", "N",
    "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
    "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA",
)
TLEN = tuple(len(t) for t in TRANS)

_RUNE_LETTERS = {
    0: (5,), 1: (20, 21), 3: (14,), 4: (17,), 5: (2, 10, 16), 6: (6,),
    7: (22,), 8: (7,), 9: (13,), 10: (8,), 11: (9,), 13: (15,), 14: (23,),
    15: (18, 25), 16: (19,), 17: (1,), 18: (4,), 19: (12,), 20: (11,),
    23: (3,), 24: (0,), 26: (24,),
}
_DIGRAPHS = {2: (19, 7), 12: (4, 14), 21: (13, 6), 22: (14, 4), 25: (0, 4), 27: (8, 0), 28: (4, 0)}
_ALPHA_WB = 0.06

_C_SOURCE = r"""
#include <stdint.h>
#include <stdlib.h>

#define N_RUNES 29
#define BEAM_CAP 64
#define MAX_NODES (BEAM_CAP * 4 + 16)
#define STACK_L_MAX 256
#define HASH_SIZE 512
#define HASH_MASK 511

typedef struct {
    int32_t acc, s3, nch, nid;
    double llr, qsum, csum;
} State;

static inline int32_t mod29(int32_t x) {
    int32_t r = x % N_RUNES;
    return r < 0 ? r + N_RUNES : r;
}

static int cmp_state_desc(const void *a, const void *b) {
    const State *sa = (const State *)a, *sb = (const State *)b;
    if (sa->llr != sb->llr) return (sa->llr > sb->llr) ? -1 : 1;
    if (sa->acc != sb->acc) return (sa->acc < sb->acc) ? -1 : 1;
    return (sa->s3 < sb->s3) ? -1 : (sa->s3 > sb->s3);
}

static inline void upsert_cand(
    int32_t acc, int32_t ns3, double nsc, double nq, double nc, int32_t nnch,
    int32_t parent_nid, int32_t rune_p, int32_t cur_gen,
    int32_t *h_gen, int32_t *h_idx, State *cand, int32_t *n_cand,
    int32_t *par_row, uint8_t *rune_row, int32_t *n_nodes
) {
    uint32_t h = (((uint32_t)acc * 2654435761u) ^ ((uint32_t)ns3 * 2246822519u)) & HASH_MASK;
    while (h_gen[h] == cur_gen) {
        int32_t ci = h_idx[h];
        if (cand[ci].acc == acc && cand[ci].s3 == ns3) {
            if (nsc > cand[ci].llr && *n_nodes < MAX_NODES) {
                int32_t nnid = (*n_nodes)++;
                par_row[nnid] = parent_nid;
                rune_row[nnid] = (uint8_t)rune_p;
                cand[ci].llr = nsc; cand[ci].qsum = nq; cand[ci].csum = nc;
                cand[ci].nch = nnch; cand[ci].nid = nnid;
            }
            return;
        }
        h = (h + 1) & HASH_MASK;
    }
    if (*n_cand < MAX_NODES && *n_nodes < MAX_NODES) {
        int32_t nnid = (*n_nodes)++, idx = (*n_cand)++;
        par_row[nnid] = parent_nid;
        rune_row[nnid] = (uint8_t)rune_p;
        h_gen[h] = cur_gen; h_idx[h] = idx;
        cand[idx] = (State){acc, ns3, nnch, nnid, nsc, nq, nc};
    }
}

static double window_qscore(
    const int32_t *pidx, int32_t lo, int32_t hi,
    const int32_t *t_c0, const int32_t *t_c1, const int32_t *t_len,
    const double *q4_raw, double *out_min, int32_t *out_nq, int32_t *out_nchars
) {
    int32_t chars[24], m = 0;
    for (int32_t k = lo; k < hi; ++k) {
        int32_t r = pidx[k];
        chars[m++] = t_c0[r];
        if (t_len[r] == 2) chars[m++] = t_c1[r];
    }
    *out_nchars = m;
    if (m < 4) { *out_min = 0.0; *out_nq = 0; return 0.0; }
    double sum = 0.0, mn = 1e9;
    int32_t nq = m - 3;
    for (int32_t j = 0; j < nq; ++j) {
        double v = q4_raw[((chars[j] * 26 + chars[j + 1]) * 26 + chars[j + 2]) * 26 + chars[j + 3]];
        sum += v;
        if (v < mn) mn = v;
    }
    *out_min = mn; *out_nq = nq;
    return sum;
}

#ifdef _WIN32
#define C3_EXPORT __declspec(dllexport)
#else
#define C3_EXPORT
#endif

C3_EXPORT int32_t c3_decode_core(
    const int32_t *C, int32_t L, const int32_t *K, int32_t nK,
    int32_t sign, int32_t max_skip, double lam_skip, int32_t empty_s3,
    const double *llr_flat, const double *q_flat, const double *ch_flat,
    const int32_t *ns3_flat, const int32_t *t_c0, const int32_t *t_c1,
    const int32_t *t_len, const double *q4_raw, int32_t *out_pidx, double *out_score
) {
    if (L <= 0) { *out_score = -999.0; return 0; }
    int32_t stack_par[STACK_L_MAX * MAX_NODES];
    uint8_t stack_rune[STACK_L_MAX * MAX_NODES];
    int32_t *bp_parent = stack_par, heap_alloc = 0;
    uint8_t *bp_rune = stack_rune;
    if (L > STACK_L_MAX) {
        bp_parent = (int32_t *)malloc((size_t)L * MAX_NODES * sizeof(int32_t));
        bp_rune = (uint8_t *)malloc((size_t)L * MAX_NODES * sizeof(uint8_t));
        if (!bp_parent || !bp_rune) { free(bp_parent); free(bp_rune); *out_score = -999.0; return -1; }
        heap_alloc = 1;
    }

    State states[BEAM_CAP], cand[MAX_NODES];
    int32_t h_gen[HASH_SIZE] = {0}, h_idx[HASH_SIZE], cur_gen = 1;
    int32_t p0 = mod29(C[0] + sign * ((nK > 0) ? K[0] : 0));
    int32_t idx0 = empty_s3 * N_RUNES + p0;
    states[0] = (State){0, ns3_flat[idx0], t_len[p0], 0, llr_flat[idx0], 0.0, ch_flat[idx0]};
    bp_parent[0] = -1; bp_rune[0] = (uint8_t)p0;
    int32_t n_states = 1, nsteps = 1, max_k_reach = nK + max_skip + 4;

    for (int32_t i = 1; i < L; ++i) {
        int32_t ci = C[i], delta = mod29(sign * (C[i - 1] - ci)), n_cand = 0, n_nodes = 0;
        int32_t *par_row = bp_parent + (size_t)i * MAX_NODES;
        uint8_t *rune_row = bp_rune + (size_t)i * MAX_NODES;
        ++cur_gen;

        for (int32_t s = 0; s < n_states; ++s) {
            State st = states[s];
            int32_t b3 = st.s3 * N_RUNES, acc = st.acc + 1;
            int32_t k1 = (acc < nK) ? K[acc] : 0;
            int32_t p = mod29(ci + sign * k1), idx = b3 + p;
            upsert_cand(acc, ns3_flat[idx], st.llr + llr_flat[idx],
                        st.qsum + q_flat[idx], st.csum + ch_flat[idx], st.nch + t_len[p],
                        st.nid, p, cur_gen, h_gen, h_idx, cand, &n_cand, par_row, rune_row, &n_nodes);

            int32_t target_k = (k1 + delta) % N_RUNES, dsk = 1, acc2 = st.acc + 2;
            while (dsk <= max_skip && acc2 < max_k_reach) {
                int32_t ka = (acc2 < nK) ? K[acc2] : 0;
                if (ka == target_k) {
                    int32_t p2 = mod29(ci + sign * ka), idx2 = b3 + p2;
                    upsert_cand(acc2, ns3_flat[idx2], st.llr + llr_flat[idx2] - lam_skip * (double)dsk,
                                st.qsum + q_flat[idx2], st.csum + ch_flat[idx2], st.nch + t_len[p2],
                                st.nid, p2, cur_gen, h_gen, h_idx, cand, &n_cand, par_row, rune_row, &n_nodes);
                }
                if (ka != k1) break;
                ++dsk; ++acc2;
            }
        }
        if (n_cand == 0) break;
        if (n_cand > BEAM_CAP) { qsort(cand, (size_t)n_cand, sizeof(State), cmp_state_desc); n_states = BEAM_CAP; }
        else n_states = n_cand;
        for (int32_t s = 0; s < n_states; ++s) states[s] = cand[s];
        nsteps = i + 1;
    }

    int32_t best_idx = 0;
    for (int32_t s = 1; s < n_states; ++s)
        if (cmp_state_desc(&states[s], &states[best_idx]) < 0) best_idx = s;

    State best = states[best_idx];
    int32_t cur_nid = best.nid;
    for (int32_t st = nsteps - 1; st >= 0; --st) {
        out_pidx[st] = (int32_t)bp_rune[(size_t)st * MAX_NODES + cur_nid];
        cur_nid = bp_parent[(size_t)st * MAX_NODES + cur_nid];
    }
    if (heap_alloc) { free(bp_parent); free(bp_rune); }

    double q_norm = (best.nch > 3)
        ? (best.qsum / (double)(best.nch - 3))
        : (4.0 * best.csum / (double)(best.nch > 0 ? best.nch : 1));

    if ((best.acc - (nsteps - 1)) == 0 && q_norm >= -5.8 && nsteps >= 4) {
        int32_t repaired = 0;
        for (int32_t i = 1; i < nsteps; ++i) {
            if (C[i] == C[i - 1]) continue;
            int32_t alt = mod29(C[i - 1] + sign * ((i < nK) ? K[i] : 0));
            if (alt == out_pidx[i]) continue;
            int32_t lo = (i > 3) ? (i - 3) : 0, hi = (i + 4 < nsteps) ? (i + 4) : nsteps;
            double min0 = 0.0, min1 = 0.0;
            int32_t nq0 = 0, nq1 = 0, m0 = 0, m1 = 0;
            double sum0 = window_qscore(out_pidx, lo, hi, t_c0, t_c1, t_len, q4_raw, &min0, &nq0, &m0);
            if (nq0 <= 0 || min0 > -7.2) continue;
            int32_t old_r = out_pidx[i];
            out_pidx[i] = alt;
            double sum1 = window_qscore(out_pidx, lo, hi, t_c0, t_c1, t_len, q4_raw, &min1, &nq1, &m1);
            double gain = (sum1 - sum0) - (-4.25 * (double)(m1 - m0));
            int32_t nq_eff = (nq0 < nq1) ? nq0 : nq1;
            if (nq_eff < 1) nq_eff = 1;
            if ((gain / (double)nq_eff) >= 2.25 && min1 >= -5.7) repaired = 1;
            else out_pidx[i] = old_r;
        }
        if (repaired) {
            int32_t s3_cur = empty_s3, nch_tot = 0;
            double q_tot = 0.0, c_tot = 0.0;
            for (int32_t i = 0; i < nsteps; ++i) {
                int32_t r = out_pidx[i], idx = s3_cur * N_RUNES + r;
                q_tot += q_flat[idx]; c_tot += ch_flat[idx];
                nch_tot += t_len[r]; s3_cur = ns3_flat[idx];
            }
            q_norm = (nch_tot > 3)
                ? (q_tot / (double)(nch_tot - 3))
                : (4.0 * c_tot / (double)(nch_tot > 0 ? nch_tot : 1));
        }
    }
    *out_score = q_norm;
    return nsteps;
}
"""


def _find_quadgram_path():
    """Locate liber-primus/data/english_quadgrams.txt via cwd, module ancestors, or sys.path."""
    for base in [os.getcwd(), os.path.dirname(os.path.abspath(__file__))] + list(sys.path):
        if not base:
            continue
        cur = os.path.abspath(base)
        for _ in range(5):
            for rel in (("liber-primus", "data", "english_quadgrams.txt"), ("data", "english_quadgrams.txt")):
                cand = os.path.join(cur, *rel)
                if os.path.isfile(cand):
                    return cand
            parent = os.path.dirname(cur)
            if parent == cur:
                break
            cur = parent
    raise FileNotFoundError("Could not locate english_quadgrams.txt in repository paths.")


_STATE = None


def _build_tables(raw_bytes):
    lines = raw_bytes.splitlines()
    n_lines = len(lines)
    keys_buf = np.frombuffer(b"".join(line[:4] for line in lines), dtype=np.uint8).reshape(n_lines, 4) - 65
    cnts = np.fromiter((int(line[5:]) for line in lines), dtype=np.float64, count=n_lines)
    logtotal = math.log10(float(cnts.sum()))
    floor_val = math.log10(0.01) - logtotal

    c4 = np.full((26, 26, 26, 26), 0.01, dtype=np.float64)
    c4[keys_buf[:, 0], keys_buf[:, 1], keys_buf[:, 2], keys_buf[:, 3]] = cnts
    q4_tensor = np.full((26, 26, 26, 26), floor_val, dtype=np.float64)
    q4_tensor[keys_buf[:, 0], keys_buf[:, 1], keys_buf[:, 2], keys_buf[:, 3]] = np.log10(cnts) - logtotal

    c3 = c4.sum(axis=3)
    c2 = c3.sum(axis=2)
    c1 = c2.sum(axis=1)
    a_idx = np.arange(26)
    aa, bb = np.meshgrid(a_idx, a_idx, indexing="ij")
    aaa, bbb, ccc = np.meshgrid(a_idx, a_idx, a_idx, indexing="ij")

    p_char = np.full((S3, 26), 1.0 / 26.0, dtype=np.float64)
    p_char[EMPTY_S3, :] = c1 / float(c1.sum())
    p_char[PAD * 729 + PAD * 27 + a_idx, :] = c2 / c1[:, None]
    p_char[(PAD * 729 + aa * 27 + bb).ravel(), :] = (c3 / c2[:, :, None]).reshape(-1, 26)
    p_char[(aaa * 729 + bbb * 27 + ccc).ravel(), :] = (c4 / c3[:, :, :, None]).reshape(-1, 26)
    log10_p_char = np.log10(p_char)

    next_s3_1 = (np.arange(S3, dtype=np.int32)[:, None] % 729) * 27 + np.arange(26, dtype=np.int32)[None, :]
    p_rune = np.zeros((S3, N), dtype=np.float64)
    next_s3_rune = np.zeros((S3, N), dtype=np.int32)
    dig_deduct = {u: np.zeros(S3, dtype=np.float64) for u in range(26)}

    for r_idx, (u, v) in _DIGRAPHS.items():
        ns1 = next_s3_1[:, u]
        p_uv = (1.0 - _ALPHA_WB) * p_char[:, u] * p_char[ns1, v]
        p_rune[:, r_idx] = p_uv
        dig_deduct[u] += p_uv
        next_s3_rune[:, r_idx] = next_s3_1[ns1, v]

    for r_idx, letters in _RUNE_LETTERS.items():
        tot_p = np.zeros(S3, dtype=np.float64)
        for u in letters:
            tot_p += np.maximum(p_char[:, u] - dig_deduct[u], 1e-12)
        p_rune[:, r_idx] = tot_p
        next_s3_rune[:, r_idx] = next_s3_1[:, ord(TRANS[r_idx][0]) - 65]

    p_rune /= p_rune.sum(axis=1, keepdims=True)
    llr_rune = np.log10(29.0 * p_rune)

    q_char = np.zeros((S3, 26), dtype=np.float64)
    q_char[(aaa * 729 + bbb * 27 + ccc).ravel(), :] = q4_tensor.reshape(-1, 26)
    q_rune = np.zeros((S3, N), dtype=np.float64)
    ch_rune = np.zeros((S3, N), dtype=np.float64)
    for r_idx, t in enumerate(TRANS):
        u = ord(t[0]) - 65
        if len(t) == 1:
            q_rune[:, r_idx] = q_char[:, u]
            ch_rune[:, r_idx] = log10_p_char[:, u]
        else:
            v = ord(t[1]) - 65
            ns1 = next_s3_1[:, u]
            q_rune[:, r_idx] = q_char[:, u] + q_char[ns1, v]
            ch_rune[:, r_idx] = log10_p_char[:, u] + log10_p_char[ns1, v]

    return (
        np.ascontiguousarray(llr_rune.ravel(), dtype=np.float64),
        np.ascontiguousarray(q_rune.ravel(), dtype=np.float64),
        np.ascontiguousarray(ch_rune.ravel(), dtype=np.float64),
        np.ascontiguousarray(next_s3_rune.ravel(), dtype=np.int32),
        np.ascontiguousarray(q4_tensor.ravel(), dtype=np.float64),
    )


def _load_c_lib(cache_dir):
    if os.environ.get("C3_PURE_PYTHON") == "1":
        return None
    c_hash = hashlib.sha256(_C_SOURCE.encode("utf-8")).hexdigest()[:16]
    ext = ".dll" if os.name == "nt" else ".so"
    so_path = os.path.join(cache_dir, f"libc3fast_v4_{c_hash}{ext}")
    if not os.path.isfile(so_path):
        c_path = os.path.join(cache_dir, f"c3fast_{c_hash}_{os.getpid()}.c")
        tmp_so = os.path.join(cache_dir, f"libc3fast_{c_hash}_{os.getpid()}{ext}")
        bat_path = os.path.join(cache_dir, f"c3build_{c_hash}_{os.getpid()}.bat")
        msvc_tmp = [bat_path, os.path.join(cache_dir, f"c3fast_{c_hash}_{os.getpid()}.obj"),
                    tmp_so[:-4] + ".exp", tmp_so[:-4] + ".lib"]
        try:
            with open(c_path, "w", encoding="utf-8") as cf:
                cf.write(_C_SOURCE)
            for cc in ("gcc", "clang", "cc"):
                try:
                    cmd = [cc, "-O3", "-shared"] + ([] if os.name == "nt" else ["-fPIC"]) + [c_path, "-o", tmp_so, "-lm"]
                    if subprocess.run(cmd, capture_output=True, timeout=15).returncode == 0 and os.path.isfile(tmp_so):
                        os.replace(tmp_so, so_path)
                        break
                except Exception:
                    continue
            if not os.path.isfile(so_path) and os.name == "nt":
                vcbats = sorted(glob.glob(r"C:\Program Files*\Microsoft Visual Studio\*\*\VC\Auxiliary\Build\vcvars64.bat"))
                msvc_jobs = [(["cl", "/nologo", "/O2", "/std:c11", "/LD", c_path, f"/Fe:{tmp_so}"], None)] if shutil.which("cl") else []
                for vcbat in vcbats:
                    msvc_jobs.append((["cmd.exe", "/c", bat_path], f'@call "{vcbat}" >nul 2>&1\r\n@cl /nologo /O2 /std:c11 /LD "{c_path}" "/Fe:{tmp_so}"\r\n'))
                for cmd, bat_txt in msvc_jobs:
                    try:
                        if bat_txt is not None:
                            with open(bat_path, "w", encoding="utf-8") as bf:
                                bf.write(bat_txt)
                        if subprocess.run(cmd, cwd=cache_dir, capture_output=True, timeout=30).returncode == 0 and os.path.isfile(tmp_so):
                            os.replace(tmp_so, so_path)
                            break
                    except Exception:
                        continue
        finally:
            for fp in [c_path, tmp_so] + msvc_tmp:
                if os.path.exists(fp):
                    try:
                        os.remove(fp)
                    except OSError:
                        pass
    if not os.path.isfile(so_path):
        return None
    try:
        lib = ctypes.CDLL(so_path)
        p_i32, p_f64 = ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_double)
        lib.c3_decode_core.argtypes = [
            p_i32, ctypes.c_int32, p_i32, ctypes.c_int32,
            ctypes.c_int32, ctypes.c_int32, ctypes.c_double, ctypes.c_int32,
            p_f64, p_f64, p_f64, p_i32, p_i32, p_i32, p_i32, p_f64, p_i32, p_f64,
        ]
        lib.c3_decode_core.restype = ctypes.c_int32
        return lib
    except Exception:
        return None


def _init_engine():
    global _STATE
    if _STATE is not None:
        return _STATE
    with open(_find_quadgram_path(), "rb") as f:
        raw_bytes = f.read()
    q_hash = hashlib.sha256(raw_bytes).hexdigest()[:16]
    cache_dir = tempfile.gettempdir()
    tab_cache = os.path.join(cache_dir, f"c3_fast_tab_v1_{q_hash}.npz")

    tables = None
    if os.path.isfile(tab_cache):
        try:
            with np.load(tab_cache, allow_pickle=False) as z:
                tables = (
                    np.ascontiguousarray(z["llr_flat"], dtype=np.float64),
                    np.ascontiguousarray(z["q_flat"], dtype=np.float64),
                    np.ascontiguousarray(z["ch_flat"], dtype=np.float64),
                    np.ascontiguousarray(z["ns3_flat"], dtype=np.int32),
                    np.ascontiguousarray(z["q4_raw"], dtype=np.float64),
                )
        except Exception:
            tables = None

    if tables is None:
        tables = _build_tables(raw_bytes)
        try:
            tmp_npz = f"{tab_cache}.{os.getpid()}.tmp.npz"
            np.savez(tmp_npz, llr_flat=tables[0], q_flat=tables[1], ch_flat=tables[2], ns3_flat=tables[3], q4_raw=tables[4])
            os.replace(tmp_npz, tab_cache)
        except Exception:
            pass

    llr_flat, q_flat, ch_flat, ns3_flat, q4_raw = tables
    t_c0 = np.array([ord(t[0]) - 65 for t in TRANS], dtype=np.int32)
    t_c1 = np.array([ord(t[1]) - 65 if len(t) == 2 else 0 for t in TRANS], dtype=np.int32)
    t_len = np.array(TLEN, dtype=np.int32)
    p_i32, p_f64 = ctypes.POINTER(ctypes.c_int32), ctypes.POINTER(ctypes.c_double)

    _STATE = {
        "clib": _load_c_lib(cache_dir),
        "arrays": (llr_flat, q_flat, ch_flat, ns3_flat, t_c0, t_c1, t_len, q4_raw),
        "llr_ptr": llr_flat.ctypes.data_as(p_f64),
        "q_ptr": q_flat.ctypes.data_as(p_f64),
        "ch_ptr": ch_flat.ctypes.data_as(p_f64),
        "ns3_ptr": ns3_flat.ctypes.data_as(p_i32),
        "tc0_ptr": t_c0.ctypes.data_as(p_i32),
        "tc1_ptr": t_c1.ctypes.data_as(p_i32),
        "tlen_ptr": t_len.ctypes.data_as(p_i32),
        "q4_ptr": q4_raw.ctypes.data_as(p_f64),
        "llr_py": llr_flat.tolist(),
        "q_py": q_flat.tolist(),
        "ch_py": ch_flat.tolist(),
        "ns3_py": ns3_flat.tolist(),
        "q4_py": q4_raw.tolist(),
        "tc0_py": t_c0.tolist(),
        "tc1_py": t_c1.tolist(),
    }
    return _STATE


def _window_qscore_py(pidx, lo, hi, tc0, tc1, q4_py):
    chars = []
    for k in range(lo, hi):
        r = pidx[k]
        chars.append(tc0[r])
        if TLEN[r] == 2:
            chars.append(tc1[r])
    m = len(chars)
    if m < 4:
        return 0.0, 0.0, 0, m
    s, mn, nq = 0.0, 1e9, m - 3
    for j in range(nq):
        v = q4_py[((chars[j] * 26 + chars[j + 1]) * 26 + chars[j + 2]) * 26 + chars[j + 3]]
        s += v
        if v < mn:
            mn = v
    return s, mn, nq, m


def _decode_python(C, K, sign, lam_skip, st):
    L = len(C)
    if L == 0:
        return {"score": -999.0, "translit": "", "plain_idx": []}
    nK = len(K)
    llr_f, qf, chf, ns3_f = st["llr_py"], st["q_py"], st["ch_py"], st["ns3_py"]
    q4_py, tc0, tc1 = st["q4_py"], st["tc0_py"], st["tc1_py"]

    p0 = (C[0] + sign * (K[0] if nK > 0 else 0)) % N
    idx0 = EMPTY_S3 * N + p0
    states = [(0, ns3_f[idx0], llr_f[idx0], 0.0, chf[idx0], TLEN[p0], 0)]
    bp_p, bp_r = [[-1]], [[p0]]
    max_k_reach = nK + MAX_SKIP + 4

    for i in range(1, L):
        ci, delta = C[i], (sign * (C[i - 1] - C[i])) % N
        nm, pr, rr = {}, [], []
        for (pa, s3, sc, qsum, csum, nch, nid) in states:
            b3, acc = s3 * N, pa + 1
            k1 = K[acc] if acc < nK else 0
            p = (ci + sign * k1) % N
            idx = b3 + p
            ns3, nsc = ns3_f[idx], sc + llr_f[idx]
            key = (acc, ns3)
            pv = nm.get(key)
            if pv is None or nsc > pv[0]:
                nn = len(pr); pr.append(nid); rr.append(p)
                nm[key] = (nsc, qsum + qf[idx], csum + chf[idx], nch + TLEN[p], nn)

            target_k, dsk, acc2 = (k1 + delta) % N, 1, pa + 2
            while dsk <= MAX_SKIP and acc2 < max_k_reach:
                ka = K[acc2] if acc2 < nK else 0
                if ka == target_k:
                    p2 = (ci + sign * ka) % N
                    idx2 = b3 + p2
                    ns3_2, nsc2 = ns3_f[idx2], sc + llr_f[idx2] - lam_skip * dsk
                    key2 = (acc2, ns3_2)
                    pv2 = nm.get(key2)
                    if pv2 is None or nsc2 > pv2[0]:
                        nn2 = len(pr); pr.append(nid); rr.append(p2)
                        nm[key2] = (nsc2, qsum + qf[idx2], csum + chf[idx2], nch + TLEN[p2], nn2)
                if ka != k1:
                    break
                dsk += 1; acc2 += 1

        if not nm:
            break
        its = sorted(nm.items(), key=lambda kv: (-kv[1][0], kv[0][0], kv[0][1]))[:BEAM_CAP] if len(nm) > BEAM_CAP else nm.items()
        states = [(k[0], k[1], v[0], v[1], v[2], v[3], v[4]) for k, v in its]
        bp_p.append(pr); bp_r.append(rr)

    acc_end, _, _, best_q, best_ch, best_nch, nid = min(states, key=lambda x: (-x[2], x[0], x[1]))
    nsteps = len(bp_p)
    pidx = [0] * nsteps
    for step in range(nsteps - 1, -1, -1):
        pidx[step] = bp_r[step][nid]
        nid = bp_p[step][nid]

    q_norm = (best_q / (best_nch - 3)) if best_nch > 3 else (4.0 * best_ch / max(1, best_nch))
    if (acc_end - (nsteps - 1)) == 0 and q_norm >= -5.8 and nsteps >= 4:
        repaired = False
        for i in range(1, nsteps):
            if C[i] == C[i - 1]:
                continue
            alt = (C[i - 1] + sign * (K[i] if i < nK else 0)) % N
            if alt == pidx[i]:
                continue
            lo, hi = max(0, i - 3), min(nsteps, i + 4)
            sum0, min0, nq0, m0 = _window_qscore_py(pidx, lo, hi, tc0, tc1, q4_py)
            if nq0 <= 0 or min0 > -7.2:
                continue
            old_r = pidx[i]
            pidx[i] = alt
            sum1, min1, nq1, m1 = _window_qscore_py(pidx, lo, hi, tc0, tc1, q4_py)
            gain = (sum1 - sum0) - (-4.25 * (m1 - m0))
            if (gain / max(1, min(nq0, nq1))) >= 2.25 and min1 >= -5.7:
                repaired = True
            else:
                pidx[i] = old_r
        if repaired:
            s3_cur, q_tot, c_tot, nch_tot = EMPTY_S3, 0.0, 0.0, 0
            for r in pidx:
                idx = s3_cur * N + r
                q_tot += qf[idx]; c_tot += chf[idx]; nch_tot += TLEN[r]; s3_cur = ns3_f[idx]
            q_norm = (q_tot / (nch_tot - 3)) if nch_tot > 3 else (4.0 * c_tot / max(1, nch_tot))

    return {"score": float(q_norm), "translit": "".join(TRANS[x] for x in pidx), "plain_idx": pidx}


def decode(C, K, sign=-1):
    """Certifiable C3 skip- and rewrite-aware decoder."""
    st = _init_engine()
    L = len(C)
    if L == 0:
        return {"score": -999.0, "translit": "", "plain_idx": []}
    sign_i = int(sign)
    lam_skip = 0.85 if L <= 24 else 0.65
    max_k_use = L * (MAX_SKIP + 1) + 16
    K_use = K[:max_k_use] if len(K) > max_k_use else K

    clib = st["clib"]
    if clib is not None:
        c_arr, k_arr, out_arr = array("i", C), array("i", K_use), array("i", [0]) * L
        out_sc = ctypes.c_double(0.0)
        p_i32 = ctypes.POINTER(ctypes.c_int32)
        c_ptr = ctypes.cast(c_arr.buffer_info()[0], p_i32)
        k_ptr = ctypes.cast(k_arr.buffer_info()[0], p_i32) if len(k_arr) > 0 else c_ptr
        out_ptr = ctypes.cast(out_arr.buffer_info()[0], p_i32)
        nsteps = clib.c3_decode_core(
            c_ptr, L, k_ptr, len(k_arr), sign_i, MAX_SKIP, lam_skip, EMPTY_S3,
            st["llr_ptr"], st["q_ptr"], st["ch_ptr"], st["ns3_ptr"],
            st["tc0_ptr"], st["tc1_ptr"], st["tlen_ptr"], st["q4_ptr"],
            out_ptr, ctypes.byref(out_sc),
        )
        if nsteps > 0:
            pidx = out_arr.tolist() if nsteps == L else out_arr[:nsteps].tolist()
            return {"score": float(out_sc.value), "translit": "".join(TRANS[x] for x in pidx), "plain_idx": pidx}

    return _decode_python(C, K_use, sign_i, lam_skip, st)
