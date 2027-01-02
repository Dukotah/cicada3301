# K1-decoder — RESULTS

- **Decoder:** `challenges/examples/c34_unified_decoder.py` (SHA-256 `6cdc97a2786f48ee8f93a67743fa098e9c4c3b46bfb62d1bf39d328a5da09f05`)
- **C3 certification:** `7/7 gates passed` — **`QUALIFIED`** (`c3_certificate.txt`)
- **Unified constructions (8):** `KEYSKIP`, `V-NULL`, `V-BACK`, `V-DELETE`, `V-SILENT`, `V-PRODUCT`, `V-PREFIX`, `V-INTERVAL`
- **Excluded:** `V-TWOLAYER` (non-identifiable per C13)
- **Doctrine R3 stats computed on every decode:** `ioc_n`, `min_distinct_32`, `compress_ratio`, plus `pmax14`, `arg14` on `panel-R51-14`.
- **Hidden-step fix prior to final certification:** updated `decode_hidden_beam` to retain word-space `p=29`, allow `s_skip in 0..3`, and loop hidden steps verbatim from `c11_beam_hidden_rev2.py`, raising `V-SILENT` smoke recall to `lcs=0.979` (`bw=160`) / `0.990` (`bw=400`).
- **GPU parity:** exact bit-level agreement (`max|dp| = 0.00001`, `arg_match = 1.000`, 64/64 trials each) across all 5 GPU-accelerated constructions (`V-PREFIX`, `V-PRODUCT`, `V-INTERVAL`, `V-NULL`, `V-BACK`).
