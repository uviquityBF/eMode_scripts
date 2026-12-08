# Run index

Generated 2026-12-08 by `make_runs_index.py` from the run folders present on the machine that ran it.
Regenerate with `python make_runs_index.py` (no EMode needed). Study rows are explained in `MANUAL.md` section 5.

**Read this first**

- `crossings.csv` is the main result table of a run; `summary/summary.md` (if present) ranks its best crossings; `python summarize_run.py <run>` rebuilds it.
- **Vintage.** Runs finished before 2026-12-08 were solved with the old loss baseline (sidewall sigma 2.5 nm, old absorption set). Their guided-mode losses are not comparable with new runs; fields, indices and NCE are unaffected. `python reprocess_run.py <run>` recomputes losses from stored fields (see `MANUAL.md` section 9).
- `exports/` and `traces/` are **not synced by git**: a fresh clone/pull has the tables (`*.csv`, `progress.log`) but not the field data, so field plots, Cerenkov re-solves and `reprocess_run.py` only work on the machine that ran the solve.
- Loose reports in `runs/` (`*.pdf`, loss-case CSVs, `gl04_/liu_validation*`) are products of the post-processing scripts; see `MANUAL.md` section 3.

| Study | Run folder | What it is | Family | Geometries ok | Crossings | Size here | Last solved | Loss vintage |
|---|---|---|---|---|---|---|---|---|
| Row 1 | `row1_ridge` | AlN ridge benchmark, h 300/350/400 x w 300-800 nm (current) | ridge | 18/18 | 1109 | 1 MB | 2026-10-13 | old (sigma 2.5) |
| Row 1 | `row1_ridge_v1` | earlier ridge benchmark (superseded by row1_ridge) | ridge | 36/36 | 2218 | 12 MB | 2026-10-05 | old (sigma 2.5) |
| Row 1 | `row1_ridge_v1_wide_window` | ridge v1 re-solved with a wider window (window-mode check) | ridge | 4/4 | 246 | 1 MB | 2026-10-05 | old (sigma 2.5) |
| Row 1.2 | `row1_2_rib_unloaded` | bare AlN rib, no strip | loaded | 10/10 | 2462 | 3 MB | 2026-10-15 | old (sigma 2.5) |
| Row 3 | `row3_loaded_tio2` | TiO2 strip on AlN | loaded | 16/16 | 4798 | 15 MB | 2026-10-05 | old (sigma 2.5) |
| Row 4 | `row4_loaded_sin` | SiN strip on AlN | loaded | 16/16 | 4436 | 7 MB | 2026-10-14 | old (sigma 2.5) |
| Row 5.1 | `row5_loaded_scaln_low` | ScAlN strip, 9 % Sc | loaded | 16/16 | 4520 | 7 MB | 2026-10-15 | old (sigma 2.5) |
| Row 5.3 | `row5_3_loaded_scaln_mid` | ScAlN strip, 23 % Sc | loaded | 16/16 | 5327 | 8 MB | 2026-10-15 | old (sigma 2.5) |
| Row 5.2 | `row5_loaded_scaln_high` | ScAlN strip, 41 % Sc | loaded | 16/16 | 5639 | 9 MB | 2026-10-15 | old (sigma 2.5) |
| Row 6a | `row6_hybrid_lateral` | AlN core embedded in SiN shell, lateral sweep | hybrid | 24/24 | 10897 | 22 MB | 2026-10-13 | old (sigma 2.5) |
| Row 6b | `row6_hybrid_vertical` | AlN core embedded in SiN shell, vertical sweep | hybrid | 23/23 | 7541 | 17 MB | 2026-10-13 | old (sigma 2.5) |
| Row 8 | `cerenkov_bw_215` | Cerenkov width sweep, SH 215 nm | ridge | 4/4 | 0 | 19 MB | 2026-10-20 | old (sigma 2.5) |
| Row 8 | `cerenkov_bw_220` | Cerenkov width sweep, SH 220 nm | ridge | 4/4 | 0 | 19 MB | 2026-10-20 | old (sigma 2.5) |
| Row 8 | `cerenkov_bw_225` | Cerenkov width sweep, SH 225 nm | ridge | 4/4 | 0 | 19 MB | 2026-10-20 | old (sigma 2.5) |
| Row 8 | `cerenkov_bw_230` | Cerenkov width sweep, SH 230 nm | ridge | 4/4 | 0 | 19 MB | 2026-10-20 | old (sigma 2.5) |
| Row 8 | `cerenkov_bw_235` | Cerenkov width sweep, SH 235 nm | ridge | 4/4 | 0 | 19 MB | 2026-10-20 | old (sigma 2.5) |
| Row 8 | `cerenkov_fixwin` | Cerenkov, fixed-window rerun | ridge | 12/12 | 0 | 61 MB | 2026-10-19 | old (sigma 2.5) |
| Row 8 | `cerenkov_hw` | ScAlN ridge on thick AlN, Cerenkov: height x width grid (main) | ridge | 40/40 | 0 | 206 MB | 2026-10-19 | old (sigma 2.5) |
| Row 8 | `cerenkov_scaln_angle_phase1` | Cerenkov ScAlN, sidewall-angle phase 1 | ridge | 8/8 | 0 | 0 MB | 2026-10-16 | old (sigma 2.5) |
| Row 8 | `cerenkov_scaln_phase2` | Cerenkov ScAlN, phase 2 | ridge | 24/24 | 0 | 0 MB | 2026-10-17 | old (sigma 2.5) |
| 840->420 | `840_420_charts` | charts / tables built from the 840->420 runs (not a solve) | - | - | - | 1 MB | 2026-11-19 | old, unindexed |
| 840->420 | `ridge_840_420` | AlN ridge, pump 840 nm -> SH 420 nm study | ridge | 16/16 | 4 | 29 MB | 2026-11-19 | old (sigma 2.5) |
| 840->420 | `ridge_840_420_fine` | finer width grid of the 840->420 study | ridge | 4/4 | 4 | 14 MB | 2026-11-19 | old (sigma 2.5) |
| 840->420 | `ridge_840_420_sens` | sensitivity run (loss / geometry), 840->420 | ridge | 8/8 | 7 | 25 MB | 2026-11-19 | old (sigma 2.5) |
| 840->420 | `ridge_840_420_sens2` | second sensitivity run, 840->420 | ridge | 3/3 | 3 | 10 MB | 2026-11-19 | old (sigma 2.5) |
| 840->420 | `ridge_840_420_smoke` | one-geometry smoke test | ridge | 1/1 | 0 | 1 MB | 2026-11-19 | old (sigma 2.5) |
| test | `geometry_check` | geometry-builder visual checks | - | - | - | 0 MB | 2026-10-19 | old, unindexed |
| test | `ridge_sweep_smoke` | one-geometry smoke test of the ridge sweep | ridge | 1/1 | 67 | 0 MB | 2026-10-13 | old (sigma 2.5) |
| archival | `pedestal1` | first (mislabelled) "hybrid" = AlN on SiN pedestal. Do not re-run | pedestal | 6/6 | 2290 | 3 MB | 2026-10-05 | old (sigma 2.5) |
| archival | `pedestal_sweep1` | pedestal sweep. Do not re-run | pedestal | 24/24 | 12442 | 18 MB | 2026-10-06 | old (sigma 2.5) |
| archival | `pedestal_vertical1` | pedestal vertical sweep. Do not re-run | pedestal | 22/22 | 8814 | 13 MB | 2026-10-10 | old (sigma 2.5) |
| early dev | `trial3` | first trial run, 2026-10-03; no geometries.csv | - | - | - | 18 MB | 2026-10-19 | old, unindexed |
| early dev | `trial_grid` | first grid trial, 2026-10-03; later runs superseded it | - | - | - | 349 MB | 2026-10-19 | old, unindexed |
| early dev | `trial_grid_pumps` | pump-only trial grid, 2026-10-03 | - | - | - | 95 MB | 2026-10-19 | old, unindexed |
| early dev | `wide_window` | window-size trial, 2026-10-03 | - | - | - | 67 MB | 2026-10-19 | old, unindexed |
