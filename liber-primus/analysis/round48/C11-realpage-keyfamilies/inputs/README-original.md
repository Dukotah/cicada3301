# Reproducing this search

## Input files (included here)
| File | Made by | SHA-256 |
|---|---|---|
| `panel256.pkl` | `panel256.py` (256 base-60 cells of book pages 49-51 from FlareZ123 `liber_primus_master.txt`; byte-identical to Dukotah `payload_resolved.bin`) | `a5f52c57dceb816801dcc2a82f636960aed2b93e6b2c0130027770f0497e42d8` |
| `cicada_keys_raw_f.pkl` | `keys_raw.py` (all key streams from the krisyotam/cicada3301 and rtkd/iddqd archives) then `make_keys_f.py` (keep Cicada-authored sources: 958 keys) | `567514471dcb97d18036514acf42eb329fef77e214a2de01957f58ee88f324b0` |

Both regenerate byte-for-byte from the scripts (checked 2026-12-01). `cicada_keys_raw.pkl` (31 MB, intermediate) is not included; `keys_raw.py` rebuilds it.

## Output files (included here)
`tops*.pkl` / `hyb_tops*.pkl` (real run), `null_tops*.pkl` / `hybnull_tops*.pkl` (null run): top-60 screen hits per variant, as (score, key name, offset, negated, atbash, section).

## Paths the scripts expect (hard-coded; edit or symlink)
| Path | Contents |
|---|---|
| `DATA/Dukotah_cicada3301` | clone of github.com/Dukotah/cicada3301 (commit a6a77542) with `challenges/examples/c11_beam_hidden.py` (and `_f.py`) copied in |
| `DATA/iddqd` | clone of github.com/rtkd/iddqd |
| `DATA/ky` | clone of github.com/krisyotam/cicada3301 (only for `keys_raw.py`) |
| `DATA/FlareZ123_liber-primus` | clone of github.com/FlareZ123/liber-primus (only for `panel256.py`) |
| `LP` | this folder's `lp.py`, `panel256.pkl`, `cicada_keys_raw_f.pkl` |
| `C11TMP` | working folder: the search scripts and their output pickles |

## Order
1. `python3 keys_raw.py && python3 make_keys_f.py && python3 panel256.py` (or use the included pickles)
2. Real run: `python3 search.py 0 2 & python3 search.py 1 2` (hybrid: `search_f.py`)
3. Null: `python3 search_null.py 0 2 & python3 search_null.py 1 2` (hybrid: `search_f_null.py`)
4. Full decodes of top candidates: `python3 stage2.py` (hybrid: `stage2_f.py`)

Each run takes about 65-80 min on 2 cores.
