# Run log (not stamped; facts about runs, recorded as they happen)

## 2026-12-04 01:51–02:26: V-DELETE attempt, stopped (not a result)

- **Gate:** passed 11/11 registers, median recovery 0.850–0.950 (`out-V-DELETE/gate.log`, `plants.json`). It is
  reused by the full run, since the plants are seeded and the gate reads no real or surrogate data.
- **Search:** started at about 01:53 and stopped at 02:26 by the user's choice, to run family 1 that night. No stream
  had finished:
  - REAL was partly screened: 337,216 of 774,976 SWEEPROW rows;
  - no `screens.json` was written.
- **What was looked at:** only the store's structure. The first 2,000 rows passed `validate_store`, and their kids
  map to `jobs_table.json`. No scores were read, ranked or compared with anything.
- **Kept, set aside:** the partial store is moved to `out-V-DELETE/stopped-2026-12-04/REAL.partial.jsonl` by
  `night-c11.sh`, which then rescreens REAL from scratch.
- **Logs:** `night2.log` records "V-DELETE search FAILED" at 02:26:03. That was the kill, not an error.

## Planned: one run, both constructions (`night-c11.sh`)

V-SILENT gate → V-DELETE search + post-pass → V-SILENT search + post-pass, about 15.5–16 h, at BelowNormal priority.

## 2026-12-05 01:59–15:47: full run, both constructions (`night-c11.sh`)

- **Start checks:** DEVIATION stamp verified; the 2026-12-04 partial REAL store moved to `stopped-2026-12-04/`
  unread; V-DELETE gate reused (11/11); V-SILENT gate 11/11; 26 python processes at BelowNormal.
- **V-DELETE search:** 02:00:55–09:04:52, 6 streams of 775,104 rows each, about 70 min per stream. Post-pass: all
  stores valid.
- **V-SILENT search:** 09:05:45–15:46:50, about 65–72 min per stream. Post-pass: all stores valid.
- **Run note:** the 774,976 rows per stream in DEVIATION D3 was a miscount; the full grid is 775,104.
- **Result:** `RESULTS.md`.
