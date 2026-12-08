# shg_mode_survey — Manual

Written so you can pick the project back up **without Claude**: what the folder does, what to run,
how the physics works, how to read the results, and what to distrust. It complements, and does not
replace, three existing documents: [README.md](README.md) (terse command reference),
[PLAN.md](PLAN.md) (a 1,950-line dated design-and-findings log) and the printed
`runs/field_guide_report.pdf`. Read this first; go to PLAN.md for the history behind any decision.

*Companion manual for the loss physics: [../loss_studies/MANUAL.md](../loss_studies/MANUAL.md).*

**Contents**
1. [What this folder does](#1-what-this-folder-does)
2. [Quick start: "I want to…"](#2-quick-start-i-want-to)
3. [File tree](#3-file-tree)
   - 3.1 [**Diagram: how the code fits together**](#31-how-the-code-fits-together)
4. [How a survey run works](#4-how-a-survey-run-works)
5. [Geometry families and the study matrix](#5-geometry-families-and-the-study-matrix)
6. [Running things](#6-running-things)
7. [Reading the results](#7-reading-the-results)
8. [Theory](#8-theory)
   - 8.0 [**Diagram: the physics on one page**](#80-the-physics-on-one-page)
9. [The loss model](#9-the-loss-model)
10. [The 840 → 420 nm study](#10-the-840--420-nm-study)
11. [What to distrust: corrections and open items](#11-what-to-distrust-corrections-and-open-items)
12. [EMode and environment gotchas](#12-emode-and-environment-gotchas)
13. [Machines, data and git](#13-machines-data-and-git)
14. [Related documents and planned reorganisation](#14-related-documents-and-planned-reorganisation)

---

## 1. What this folder does

**Question:** for a given waveguide cross-section, which **pump-mode / second-harmonic-mode pairs**
can generate useful second-harmonic (SH) light, and how efficiently? The default target is
**λ_SH ≈ 215–235 nm from a ≈ 430–470 nm pump** in AlN. (A second target, 840 → 420 nm, is in
[section 10](#10-the-840--420-nm-study).)

It surveys two kinds of outcome:

| Channel | What happens | How it is found |
|---|---|---|
| **Guided phase matching** | the SH stays in a guided mode whose effective index equals the pump's (e.g. TM00 → TM04) | EMode mode solves across a wavelength scan; a sign change of `n_SH − n_pump` is a phase-match crossing |
| **Cerenkov / radiated SH** | the SH leaves the guide into the substrate or a slab at a fixed angle; no phase matching needed | a driven 2-D finite-difference solve on the pump's exported field (no EMode) |

For each match it computes the nonlinear overlap, effective areas, normalised conversion
efficiency (NCE, %/W/cm²), losses at pump and SH, an optimum length and a loss-limited peak
efficiency. **Mode labels:** `TMmn` / `TEmn` where **m = lateral nodes, n = vertical nodes**.
Axes: x lateral, y vertical, z propagation; the AlN c-axis is **y**.

The project is organised as a *study matrix* of geometry families (ridge, rib, strip-loaded,
embedded-in-SiN, Cerenkov on thick AlN) with rows numbered in PLAN.md (see
[section 5](#5-geometry-families-and-the-study-matrix)).

## 2. Quick start: "I want to…"

**One-time setup per virtual environment** (from the repo root): `pip install -r requirements.txt`, then `pip install -e .` — installs the shared `emode_common` package that every script imports (without it: `ModuleNotFoundError: emode_common`).

Everything is run from **inside this folder**. Use the project's virtual environment,
`UVPY_venv` (`C:\Users\brent\Documents\Python Virtual Environments\UVPY_venv\Scripts\python.exe`),
**not** the base Python, which lacks matplotlib. EMode is single-seat: close any EMode session on
the other machine first.

| I want to… | Run | Needs EMode? |
|---|---|---|
| **Use the launcher notebook** | open `SHG_Survey_Runner.ipynb`: environment check, a **new-study wizard** (fill in a form -> generated config + smoke twin -> launch), monitor, results tables, field images, Cerenkov, the three loss cases vs GL04. See [2.1](#21-the-launcher-notebook). `SHG_Survey_Driver.ipynb` is the earlier, loaded-family-specific version with materials/geometry checks. | via the notebook |
| Run a survey for a config | `python survey.py <run_name> <config_module>` (see [6.1](#61-run-a-survey)) | **yes** |
| See what a finished run found | `python summarize_run.py <run_name>` | no |
| Plot the cross-section of every geometry | `python plot_geometry.py <run_name>` | no |
| Plot fields of the best crossings | `python plot_crossing.py <run_name> 20` | no |
| Plot a dispersion diagram | `python plot_dispersion.py <run> <h> <w>` | no |
| Recompute loss/labels after a code change | `python reprocess_run.py <run_name> [config_module]` | no |
| Radiated-SH (Cerenkov) rate for every pump | `python cerenkov_run.py <run_name> [--all] [--d=10]` | no |
| Ask "what if SH loss were 5–10× pump loss?" | `python guided_sh_loss_ratio.py`, `guided_sh_loss_literature.py`, `guided_loss_cases.py` | no |
| Find phase-matching near a width for 840 → 420 nm | [section 10](#10-the-840--420-nm-study) | yes (survey) |
| Check that the code still works | the `test_*.py` files ([6.6](#66-tests)) | no |
| Rebuild a PDF/Word report | `python build_<name>_report.py` | no |

### 2.1 The launcher notebook

`SHG_Survey_Runner.ipynb` is the entry point if you do not want to use a terminal. Open it in VS Code with the
`UVPY_venv` kernel and run top to bottom:

| Section | What it does |
|---|---|
| 0 | environment check (is `emode_common` installed? is `emodeconnection` importable?) + the fast self-tests |
| **A1** | **new-study wizard**: set `STUDY_NAME`, `FAMILY`, `FIXED_PARAMS`, `SWEEP` (lists -> every combination is a geometry), the SH window, mode counts, `LOSS_CASE`. It writes `survey_config_<name>.py` and a one-geometry `_smoke` twin, builds every geometry (so a wrong parameter name fails here, not hours later), shows which are new vs already done, and a rough run time |
| A2 | launch **detached** (commented out by default so a stray re-run cannot start a second sweep): smoke first, then the full study; monitor cell |
| B–E | tables, summary, geometry/dispersion/field images, Cerenkov, raw field arrays — for any run on this machine (defaults to the newest) |
| F | the three reference loss cases vs measured GL04 (no EMode), optional GL04/Liu validations (EMode) and literature-chart rebuild |

The generated config is ordinary Python — edit it for anything the form lacks (other families' parameters, custom
`d_tensors_pm`, a custom pump list). Run outputs live in `runs/` and are not synced by git, so which runs the
results sections can show depends on the machine.

## 3. File tree

About 100 Python files live here. Grouped by role (annotations are one-liners; the first docstring
line of each file says more):

```
shg_mode_survey/
├── MANUAL.md  README.md  PLAN.md                            documentation
├── SHG_Survey_Runner.ipynb  SHG_Survey_Driver.ipynb          notebooks
│   (PayneLacey_Primer.md, payne_lacey_explorer.ipynb and the literature chart/report scripts moved to ../loss_studies/literature_study/ on 2026-12-08)
│
├── ── CORE (libraries and the main driver) ──────────────────────────────────────────
│   survey.py              main driver: solve pumps, scan SH, find/screen/refine crossings, checkpoint
│   survey_config.py       default SETTINGS + GEOMETRIES (edit a COPY of this)
│   (geometry, shg_physics and loss_model moved to ../emode_common/ on 2026-12-08; import them as
│    `from emode_common import geometry as geo`. Install once with `pip install -e .` at the repo root.)
│   plot_utils.py          shared plotting helpers
│
├── ── CERENKOV / RADIATED SH (all EMode-free) ───────────────────────────────────────
│   cerenkov_fdfd.py       driven 2-D vector FDFD solver with PML (the engine)
│   cerenkov_run.py        driver: radiated-SH rate for every exported pump
│   cerenkov_cases.py  _scan.py  _scenarios.py  _fom.py  _bandwidth.py  _pump_loss.py  _audit.py
│   cerenkov_1d.py  cerenkov_1d_map.py     independent 1-D layered reference / slab proxy
│
├── ── POST-PROCESSING OF A RUN (EMode-free) ─────────────────────────────────────────
│   summarize_run.py  reprocess_run.py  extract_subfigure_data.py  nce_decomposition.py
│   plot_crossing.py  plot_dispersion.py  plot_geometry.py  dn_trace_report.py  tm10_near_tm00.py
│   make_840_420_charts.py
│
├── ── LOSS STUDIES / SCENARIOS ──────────────────────────────────────────────────────
│   guided_sh_loss_ratio.py  guided_sh_loss_literature.py  guided_loss_cases.py  tm10_vs_tm00_loss_cases.py
│   compare_pump_loss_assumptions.py
│   compute_scattering_reference.py  compute_scattering_models_vs_lambda.py  [EMode]
│   plot_loss_overview.py
│   gamma_for_literature.py  validate_survey_loss_vs_liu.py  validate_survey_loss_vs_gl04.py  [EMode]
│
├── ── REPORTS (PDF / Word) ──────────────────────────────────────────────────────────
│   build_assumptions_report.py  build_field_guide_report.py  build_study_plan_report.py
│   build_subfigure_report.py  build_hybrid_subfigure_report.py  build_aln_loss_report.py
│
├── ── CONFIGS: survey_config_*.py  (44 files) ───────────────────────────────────────
│   _ridge_sweep   _rib_unloaded   _loaded   _loaded_sin   _loaded_scaln_{low,mid,high}
│   _hybrid   _hybrid_sweep   _hybrid_vertical   _pedestal*  (ARCHIVAL, see 5)
│   _cerenkov_scaln_{angle,phase2,fixwin,hw,bw}   _grid  _wide
│   _840_420  _840_420_fine  _840_420_sens  _840_420_sens2
│   every one has a  *_smoke.py  twin: a one-geometry sanity run to do BEFORE the full sweep
│
├── ── TESTS (no EMode unless noted) ─────────────────────────────────────────────────
│   test_shg_physics  test_geometry  test_survey  test_plot_crossing  test_cerenkov_fdfd (slow)  test_cerenkov_model (slow)
│   validate_cerenkov_1d.py  validate_cerenkov_1d_periodic.py
│
├── materials/     AlN / ScAlN / SiNx / TiO2 n,k tables and the Sellmeier fit scripts; aln_fits_extended_range.json;
│                  literature_gamma.csv and scattering_*.csv (inputs to the literature study)
├── literature/    reference PDFs (not in git)   handoff/   "seed prompt" notes (840->420, TM10)
└── runs/          ALL outputs: one folder per run (see 7), plus reports, charts and CSVs   (~1.1 GB locally)
```

**What is not a script to run directly:** `cerenkov_fdfd.py` and `plot_utils.py` are libraries (and
`emode_common/geometry.py`, `shg_physics.py`, `loss_model.py`). `probe_timing.py` is a one-off.

### 3.1 How the code fits together

Read left to right and top to bottom: you define a study (by hand or with the launcher notebook's wizard),
`survey.py` turns it into a `runs/<run_name>/` folder using EMode, and everything below the folder is
EMode-free post-processing. All the physics and loss formulas live in the shared `emode_common` package.

```
DEFINE / LAUNCH                             EMode  (licence needed; minutes per geometry)
┌──────────────────────────────────────┐    ┌──────────────────────────────────────────────────────────────────────┐
│ SHG_Survey_Runner.ipynb              │    │ survey.py <run_name> <config_module>                                 │
│   0  environment check + tests       │───▶│ one geometry = one fresh EMode session (a crash costs one)           │
│   A1 new-study wizard (a form)       │    │                                                                      │
│   A2 launch detached, monitor        │    │ 1 PUMPS     solve classes 0A and 0S, track by field similarity,      │
│   B-F results, loss cases, tools     │    │             interpolate n_eff(lambda)                                │
└──────────────────────────────────────┘    │ 2 SH SCAN   class 0A only; step lambda_SH; track; a sign change of   │
                    │ writes                │             n_SH - n_pump along a track = a phase-match CROSSING     │
                    ▼                       │ 3 SCREEN    overlap + NCE from fields in memory; drop window modes   │
┌──────────────────────────────────────┐    │ 4 REFINE    top-N crossings: re-solve, full losses, export fields    │
│ survey_config_<study>.py             │    │ 5 CERENKOV  flag regions with n(lambda_SH) > n_eff,pump              │
│   SETTINGS   window, modes, mesh,    │───▶│ checkpoint: a fingerprint per geometry, so a rerun resumes           │
│              loss case ...           │    └──────────────────────────────────────────────────────────────────────┘
│   GEOMETRIES = [(family, params)]    │                                        ▼ writes
│ survey_config_<study>_smoke.py       │    ┌──────────────────────────────────────────────────────────────────────┐
│   one geometry: run it FIRST         │    │ runs/<run_name>/            (outputs are NOT synced by git)          │
└──────────────────────────────────────┘    │   geometries.csv   pump_modes.csv   crossings.csv  <- main table     │
                                            │   progress.log     traces/*.npz     exports/*.npz  (fields at 1 W)   │
                                            └──────────────────────────────────────────────────────────────────────┘
SHARED LIBRARY  (pip install -e .  once per venv)       ▲ imported by survey.py and by every script below
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ emode_common/                                                                                                    │
│ geometry        families (ridge, loaded, hybrid, pedestal), materials, core masks, chi(2) map, fingerprint       │
│ shg_physics     overlap integral, NCE, effective areas, mode labels, edge test, loss-limited efficiency          │
│ loss_model      sidewall scattering + interface/sidewall absorption + bulk film loss; the 3 reference cases      │
│ absorption_model, scattering_model (shared with loss_studies)      baseline  the canonical loss set              │
│ emode_helpers, emode_export (EMode session, field extraction)      plotting  shared plot style                   │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
POST-PROCESSING   (reads runs/<run_name>/ ; NO EMode ; safe to repeat)
  ▸ summarize_run.py                                  → summary/summary.md: tops by NCE and by peak efficiency
  ▸ plot_geometry / plot_crossing / plot_dispersion   → cross-sections, field images, n_eff(lambda)
  ▸ reprocess_run.py                                  → recompute loss / labels after a code or model change
  ▸ cerenkov_run.py                                   → driven FDFD on each exported pump -> cerenkov.csv
  ▸ nce_decomposition, guided_*, tm10_*               → loss-case and figure-of-merit studies
  ▸ build_*_report.py                                 → PDF / Word reports in runs/

VALIDATION (EMode):  validate_survey_loss_vs_gl04.py, _liu.py  ->  runs/gl04_validation.csv, liu_validation.csv
TESTS (no EMode):    test_shg_physics, test_geometry, test_survey, test_plot_crossing; python -m emode_common.loss_model
STUDY DRIVERS:       make_840_420_charts.py, dn_trace_report.py, tm10_near_tm00.py, cerenkov_*.py  (see section 3)
```

## 4. How a survey run works

`python survey.py <run_name> <config_module>` loops over the config's `GEOMETRIES`. **One geometry
is the unit of work, in a fresh EMode session**, so an EMode crash costs only that geometry.

For each geometry:

1. **Pump modes.** Solve both x-symmetry classes — `'0A'` (Ey-even: TM00, TM01, TM20, TE10…) and
   `'0S'` (Ey-odd: TM10, TE00…) — at a few pump wavelengths across the window. Keep the lowest
   `num_pump_tm` TM-like (and optionally `num_pump_te` TE-like) modes, **track** them across
   wavelength by field similarity (raw mode index reshuffles), and interpolate `n_eff(λ)`.
   Pumps with `n_eff` within `pump_group_span` share one SH solve per step.
2. **SH scan.** At each `λ_SH` step (default 1 nm over 215–235 nm) and for each pump group, solve
   **class `'0A'` only** for the `num_sh_modes` modes nearest the pump's `n_eff`. Using only the
   x-even class is not a shortcut: in an x-mirror-symmetric structure an x-odd SH mode has *exactly
   zero* overlap with any pump (see [8.3](#83-symmetry-selection-rule)). SH modes are tracked
   step-to-step; a **sign change of `n_SH − n_pump` along a track is a phase-match crossing**.
3. **Screening.** Every crossing is screened immediately from fields already in memory (overlap and
   NCE). Crossings whose SH field has not decayed by the simulation-window edge
   (`lateral_edge_ratio > max_sh_edge_ratio`, default 0.02) are **window/box-mode artifacts**, not
   confined modes, and are excluded.
4. **Refinement.** The best `refine_top_n` (default 8) crossings by screened NCE are re-solved at
   the crossing wavelength, re-identified, and given the full figures of merit, native scattering,
   post-processed absorption, loss-limited efficiency, and an exported field file (`.npz`). The
   rest stay in `crossings.csv` with `status = screened`.
5. **Cerenkov flags** per pump: for every material region, is `n_region(λ_SH) > n_eff,pump`? If so
   the Cerenkov angle is `acos(n_eff,pump / n_region)` and the region is flagged bulk or finite.

**Checkpoint / resume.** Each geometry has a **fingerprint** (a hash of family + parameters +
material equations + d-tensors + solver settings). A geometry marked `ok` with the same fingerprint
is skipped; `failed` ones are retried. **Changing any setting, except the absorption mechanisms and
the `loss_model` key, changes the fingerprint and forces a re-solve** — that is how stale results
are avoided. Old rows stay in the CSVs. (Roughness is in the fingerprint; the absorption
mechanisms are not, because they are cheap to reprocess from the exported fields.)

**Timing** (desktop, 10 nm mesh, 21-step window, 5 pumps): about 5 min per ridge geometry (pumps
≈ 35 s, SH scan 3–4 min, refining 8 crossings ≈ 70 s). `cerenkov_run.py` is about 40 s per pump.
Knobs: `lambda_step` (2 nm halves the scan but risks losing mode tracks), `num_sh_modes`,
`refine_top_n`, `resolution`.

**Run order that avoids wasted hours:** run the `*_smoke.py` config first (one geometry), check the
cross-section (`plot_geometry.py`) and the field plots, then run the full sweep.

## 5. Geometry families and the study matrix

`geometry.make_geometry(family, params)` builds each structure. Implemented families:

| Family | Structure | Notes |
|---|---|---|
| `ridge` | trapezoidal AlN ridge, fully etched, on sapphire, conformal SiO₂ top clad | the baseline; `h_core`, `w_core` (the **bottom** width), `sidewall_angle` (default 5°) |
| `loaded` | AlN film with an optional strip (TiO₂/SiN/ScAlN) on top, optional partial etch | `h_s = 0` gives a bare rib; `etch_depth = 0` gives a strip-loaded guide |
| `hybrid` | AlN core **embedded inside** a SiNx shell (Honda et al. 2025 structure) | see the 2026-10-10 correction, [section 11](#11-what-to-distrust-corrections-and-open-items) |
| `pedestal` | AlN ridge stacked **on top of** a SiNx rib | **archival**: the first (mislabelled) "hybrid" results. Do not re-run. |

**Every run folder, with what it is, size and loss vintage: [`runs/RUNS_INDEX.md`](runs/RUNS_INDEX.md)** (regenerate with `python make_runs_index.py`).

**Study matrix** (row numbers are PLAN.md's "Simulation Study Plan"; run folders under `runs/`):

| Row | Structure | Run folder(s) | Config |
|---|---|---|---|
| 1 | AlN ridge, h 300/350/400 × w 300–800 | `row1_ridge`, `row1_ridge_v1` | `survey_config_ridge_sweep` |
| 1.2 | AlN rib, no strip | `row1_2_rib_unloaded` | `survey_config_rib_unloaded` |
| 3 | TiO₂ strip | `row3_loaded_tio2` | `survey_config_loaded` |
| 4 | SiN strip | `row4_loaded_sin` | `survey_config_loaded_sin` |
| 5.1 / 5.3 / 5.2 | ScAlN strip, 9 / 23 / 41 % Sc | `row5_loaded_scaln_{low,mid,high}` | `survey_config_loaded_scaln_*` |
| 6a / 6b | AlN core in SiN shell, lateral / vertical sweeps | `row6_hybrid_lateral`, `row6_hybrid_vertical` | `survey_config_hybrid_*` |
| 8 | ScAlN ridge on thick AlN, Cerenkov | `cerenkov_hw`, `cerenkov_fixwin`, `cerenkov_bw_*` | `survey_config_cerenkov_scaln_*` |
| — | 840 → 420 nm ridge study | `ridge_840_420*` | `survey_config_840_420*` |
| 2, 7, 9, 10 | ScAlN ridge, embedded ScAlN, GaAlN Cerenkov, substrate swap | **not run** | — |

All rows: Al₂O₃ substrate, SiO₂ top clad, 5° sidewalls; pump 430–470 nm, SH scanned 215–235 nm
(except the 840 → 420 study).

**Headline findings as of the November 2026 deck** (check PLAN.md before quoting; the loss numbers
rest on the assumptions in [section 9](#9-the-loss-model)):

- The plain AlN ridge is the benchmark: loss-limited peak ≈ 1.3×10⁻² %/W near h = 350, w = 400 nm
  (TM00 → TM04, label approximate). The highest *lossless* NCE (14.9, TM10 → TM60) has an SH that
  scatters ≈ 1,100 dB/cm.
- Strip and shell loading do not pay: TiO₂, SiN and the SiN shell absorb the SH strongly; ScAlN
  strips scale as 1/s² with the ScAlN absorption.
- The Honda-type TM00 → TM20 mechanism was **not found** in the embedded family (0 of 376 refined
  crossings); the closest analogues carry extra vertical nodes.
- A thin ScAlN-core Cerenkov ridge beats ScAlN-strip guided designs by ≥ 16× and approaches the
  ridge only if the (disputed) d33 enhancement is real. **d33 of ScAlN is the decisive unknown.**

## 6. Running things

### 6.1 Run a survey

1. Copy a config (e.g. `survey_config_ridge_sweep.py`), edit `GEOMETRIES` and `SETTINGS`. A config
   normally starts `from survey_config import SETTINGS as _BASE` and overrides only what differs.
2. Run its smoke twin first.
3. Start the real run **detached** so closing the terminal does not kill it (PowerShell):
   ```
   Start-Process -FilePath "C:\Users\brent\Documents\Python Virtual Environments\UVPY_venv\Scripts\python.exe" `
     -ArgumentList '-u','survey.py','<run_name>','<config_module>' `
     -WorkingDirectory (Get-Location) -WindowStyle Hidden `
     -RedirectStandardOutput survey_stdout_<run_name>.log -RedirectStandardError survey_stdout_<run_name>.err.log
   ```
   (`SHG_Survey_Runner.ipynb` section A does the same from a cell.)
4. Watch `runs/<run_name>/progress.log` — one line per stage, with an ETA after each geometry.
5. Interrupted or crashed: **start the same command again.** `ok` geometries are skipped.
   Adding `--pumps-only` to the command solves and exports the pump modes only (no SH scan); the
   Cerenkov configs use this, since the radiated-SH calculation needs only the pump fields.

### 6.2 Post-process a run (no EMode)

```
python summarize_run.py <run>          # runs/<run>/summary/: summary.md, ranking CSVs, plots
python plot_geometry.py <run>          # summary/geometry/: cross-section of every geometry
python plot_crossing.py <run> 20       # plots/: pump |E|, SH Re(Ey)/Re(Ex), nonlinear drive, for the top 20
python plot_dispersion.py <run> <h> <w> [traces_run] [out.png]
python reprocess_run.py <run> [config] # recompute losses/labels from exports after a code or loss change
python dn_trace_report.py <run>        # closest approach / zero crossing of every SH track vs the pump
```

`traces/` and `exports/` are required by several of these and are **not in git** (section 13).

### 6.3 Cerenkov / radiated SH

```
python cerenkov_run.py <run> [--all] [--d=10] [--config=<module>] [--aniso-substrate]
```
Reads the run's pump exports and writes the radiated-SH rate κ (%/W/cm) per pump; about 40 s per
pump. Scenario tools build on it: `cerenkov_cases.py` (loss-case × d33 grid), `cerenkov_scan.py`,
`cerenkov_fom.py` (common figure of merit vs guided rows), `cerenkov_bandwidth.py`,
`cerenkov_pump_loss.py`, `cerenkov_audit.py` (flags artifacts such as clipped windows or unbound
pumps). Independent checks: `validate_cerenkov_1d.py`, `validate_cerenkov_1d_periodic.py`.

### 6.4 Loss scenarios (EMode-free; read `crossings.csv`)

`guided_sh_loss_ratio.py` (sensitivity to SH-loss ÷ pump-loss), `guided_sh_loss_literature.py`
(literature-informed SH loss), `guided_loss_cases.py` (ScAlN-strip rows under the Cerenkov loss
cases), `tm10_vs_tm00_loss_cases.py`, `compare_pump_loss_assumptions.py`, `nce_decomposition.py`
(exact dB-additive split of NCE into factors, for the waterfall chart).

### 6.5 Reports and charts

`build_*_report.py` rebuild the PDFs/Word files in `runs/`; `plot_loss_overview.py` rebuilds the
loss overview chart; `make_840_420_charts.py` the 840 → 420 charts. The literature chart, spreadsheet and
Word report (`plot_loss_literature.py`, `build_loss_chart_table.py`, `build_literature_report.py`,
`plot_scattering_models.py`) now live in `../loss_studies/literature_study/` -- see its section in
`../loss_studies/MANUAL.md`.

### 6.6 Tests

```
python test_shg_physics.py     # seconds. NCE vs the textbook plane-wave limit, selection rules
python test_geometry.py        # seconds. masks tile correctly, material fits sane
python test_survey.py          # seconds. checkpoint CSV handling
python test_plot_crossing.py   # needs matplotlib (UVPY_venv)
python test_cerenkov_fdfd.py   # slow (~2 min). FDFD vs analytic line-source radiation
python test_cerenkov_model.py  # slow (> 5 min). window fix, substrate options
python -m emode_common.loss_model   # self-test of the shared loss model (from anywhere)
```
All fast tests passed on 2026-12-08.

## 7. Reading the results

Each run is `runs/<run_name>/`:

| File | Content |
|---|---|
| `geometries.csv` | per geometry: fingerprint, status (`ok`/`failed` + error), number of crossings, seconds |
| `pump_modes.csv` | per pump: label, `n_eff`, loss, effective area, Cerenkov flags, export path |
| `crossings.csv` | **every guided phase match** (the main table) |
| `progress.log` | one line per stage, ETA |
| `traces/<fp>.npz` | `n_eff(λ)` of the pumps and all SH tracks — for dispersion diagrams (git-ignored) |
| `exports/*.npz` | fields normalised to 1 W, for refined pairs and every pump (git-ignored) |

**Key `crossings.csv` columns.** `pump_label`, `sh_label` (TMmn; high-order labels are approximate
and may carry a `?`); `wavelength_sh` (the crossing); `n_eff_pump`, `n_eff_sh`;
`eta_pct_per_W_cm2` (**NCE, lossless**); `overlap_shape`, `overlap_linear_emode`;
`A_eff_pump_um2`, `A_eff_sh_um2`; `pump_/sh_scattering_dB_per_m`, `pump_/sh_absorption_dB_per_m`,
`sh_calibrated_dB_per_m`; `L_opt_mm`, `peak_efficiency_pct_per_W` (**loss-limited peak**);
`share_d33/d31/d15` (which tensor element carries the overlap); `status` (`refined` or
`screened`); `sh_edge_ratio` (window-artifact test); `export_path`.

**Which ranking to trust.** *NCE ignores loss, so it ranks the absorbing designs first* (it put the
TiO₂ strip, ScAlN 41 % strip and the embedded SiN rows on top). The **loss-limited peak
efficiency** is the decision metric, and it inherits every assumption in
[section 9](#9-the-loss-model). Screened rows have an in-scan NCE estimate and **no** loss-limited
peak.

## 8. Theory

### 8.0 The physics on one page

How one pump/SH pair becomes a number. Each box is expanded below (8.1-8.6) and in section 9 (the loss model).

```
PHYSICS OF ONE SURVEY RESULT      pump (ω) at 430-470 nm   ->   second harmonic (2ω) at 215-235 nm

┌──────────────────────────────────────┐    ┌──────────────────────────────────────────────────────────────────────────────────┐
│        SiO2 top clad                 │    │ 1  PHASE MATCHING  (a "crossing")                                                │
│   ┌──────────────────────────┐       │    │ n_eff,pump(2λ) = Re n_eff,SH(λ): scan λ_SH and track each mode                   │
│   │       ╱‾‾‾‾‾‾‾╲          │       │    │ by FIELD SIMILARITY. A sign change of  n_SH - n_pump  along a tracked pair       │
│   │      ╱   AlN    ╲   y    │       │    │ is one crossing. (Raw mode index reshuffles with width -- never trust it.)       │
│   │     ╱  (c // y)  ╲  ↑    │       │    └──────────────────────────────────────────────────────────────────────────────────┘
│   └────┴──────────────┴─→ x──┘       │                                              ▼
│        sapphire substrate            │    ┌──────────────────────────────────────────────────────────────────────────────────┐
│                                      │    │ 2  SELECTION RULE                                                                │
│ Pump mode (TM00 ...) and SH mode     │    │ pump x pump is x-even, so the SH mode must be x-even (class 0A, even m);         │
│ overlap inside the AlN core.         │    │ an x-odd SH mode has zero overlap. Valid only for x-symmetric structures;        │
│ The structure is mirror-symmetric    │    │ there is no vertical rule (the substrate breaks y-symmetry).                     │
│ in x: the selection rule.            │    └──────────────────────────────────────────────────────────────────────────────────┘
└──────────────────────────────────────┘                                              ▼
                                            ┌──────────────────────────────────────────────────────────────────────────────────┐
┌──────────────────────────────────────┐    │ 3  NONLINEAR DRIVE AND OVERLAP        (wurtzite 6mm tensor, c // y)              │
│ SCREENS: applied to crossings        │    │ P_x = 2 ε₀ d15 Ex Ey     P_z = 2 ε₀ d15 Ez Ey                                    │
│ between steps 1 and 3                │    │ P_y = ε₀ [ d31 (Ex² + Ez²) + d33 Ey² ]       AlN: d33 = 4.7 pm/V                 │
│                                      │    │ O = integral over the core of  E_SH* . P_NL / ε₀  dA                             │
│ - window/box mode: SH field has      │    │ NCE  η = (ω_SH ε₀ / 4)² |O|²     in %/W/cm²  (lossless; so it                    │
│   not decayed at the window edge     │    │ ranks absorbing designs first -- do NOT pick designs by NCE alone)               │
│   (lateral_edge_ratio > 0.02)        │    └──────────────────────────────────────────────────────────────────────────────────┘
│ - SH n_eff below a cladding index    │                                              ▼
│   = radiation, not a guided mode     │    ┌──────────────────────────────────────────────────────────────────────────────────┐
│ - NCE below refine_min_nce_pct       │    │ 4  LOSS   (where the decision metric is made)                                    │
│   is not refined                     │    │ pump  α_p = sidewall scattering + interface/sidewall absorption                  │
└──────────────────────────────────────┘    │                 (+ bulk film loss in the as-grown reference case)                │
                                            │    scattering: EMode volume-current method, σ 1.0 nm, Lc 50 nm                   │
                                            │    absorption: 7 mechanisms (α0 + depth profile) integrated over the mode        │
                                            │ SH    α_s = scattering + absorption + flat 100 dB/cm (an ASSUMPTION;             │
                                            │                 your rule: 5-10 x the pump loss)                                 │
                                            │ L_eff = e^(-α_s L/2) (e^(Δ L) - 1) / Δ,   Δ = α_s/2 - α_p                        │
                                            │ L_opt = the L that maximises L_eff       (L_eff -> L when lossless)              │
                                            └──────────────────────────────────────────────────────────────────────────────────┘
                                                                                      ▼
                                            ┌──────────────────────────────────────────────────────────────────────────────────┐
                                            │ 5  RESULT        peak efficiency = η · L_eff,max²      [%/W]                     │
                                            │ Biggest movers: SH loss assumption, pump-loss case, sidewall angle, d33          │
                                            │ (ScAlN d33 is disputed: ~0 to 60 pm/V in the literature).                        │
                                            └──────────────────────────────────────────────────────────────────────────────────┘

ALTERNATIVE CHANNEL: Cerenkov (radiated SH) -- evaluated per pump by cerenkov_run.py; needs no guided SH match
┌────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ condition:  n_region(λ_SH) > n_eff,pump in some region (substrate / top clad / side); the SH leaves at angle   │
│    acos(n_eff,p / n_region).                                                                                   │
│ The pump drives a polarisation sheet fixed at k_z = 2 β_p, so the SH cannot be a guided mode: it radiates at   │
│    a constant rate per unit length.                                                                            │
│ Driven 2D vector FDFD with PML (cerenkov_fdfd.py):  curl curl E - k0² eps E = k0² P_NL / ε₀  ->  κ_C in        │
│    %/W/cm.                                                                                                     │
│ P_SH(L) = κ_C P_p0² (1 - e^(-2 α_p L)) / (2 α_p): linear in L (guided SHG grows as L²).                        │
│ Needs a bound pump and a nonlinear layer in a cladding whose SH index is close to n_eff,pump; an absorbing     │
│    core kills it.                                                                                              │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

WHERE EACH PIECE LIVES
  1, 2  survey.py (tracking, crossings, sh_bc)       3  emode_common/shg_physics.py, geometry.py (chi(2) map)
  4     emode_common/loss_model.py, absorption_model.py, scattering_model.py, baseline.py
  Cerenkov  cerenkov_fdfd.py, cerenkov_run.py          DETAIL: section 8 (equations), 9 (loss model), 11 (what to distrust)
```

### 8.1 Nonlinear overlap and NCE

For modes normalised to 1 W and an undepleted pump at perfect phase matching, coupled-mode theory
gives

```
dA_SH/dz = (ω_SH ε₀ / 4) · O · A_p²           O = ∫ E_SH* · (d : E_p E_p) dA        [over χ(2) regions]
NCE  η_norm = (ω_SH ε₀ / 4)² |O|²             [1/(W m²)],  reported in %/W/cm²
```

where the nonlinear polarisation uses the full wurtzite (6mm, c ∥ y) tensor:

```
P_x = 2 ε₀ d15 Ex Ey        P_z = 2 ε₀ d15 Ez Ey        P_y = ε₀ [ d31 (Ex² + Ez²) + d33 Ey² ]
```

This reduces to the textbook `8π² d² / (ε₀ c n_p² n_SH λ_p² A)` for plane waves (tested in
`test_shg_physics.py`). Working values: AlN d33 = 4.7 pm/V, d31 ≈ d15 ≈ 0.1 pm/V (Kleinman symmetry
assumed unless data says otherwise). In pure AlN the d31 channels are about (0.1/4.7)² ≈ 5×10⁻⁴ of
d33 — not competitive; in ScAlN, d31 ≈ 5 pm/V matters for TE pumps. The literature on ScAlN d33
**disagrees** (sputtered: 15.8 to 62 pm/V for 10–36 % Sc; MBE: ≈ 0 within error), which is the
largest single uncertainty in the ScAlN rows.

### 8.2 Phase matching, tracking and effective areas

A crossing is where `n_eff,pump(2λ) − Re n_eff,SH(λ)` changes sign as `λ_SH` is scanned. Because
raw mode indices reshuffle (they can jump by 7+ for a modest width change), modes are matched
step-to-step by **field similarity**, not by index. Effective areas `A_eff = (∫|E|² dA)² / ∫|E|⁴ dA` (µm², whole window)
are reported for pump and SH. Perfect phase matching (zero pump linewidth) is assumed;
real bandwidth is a separate estimate (`cerenkov_bandwidth.py` compares Cerenkov with guided
tolerance).

### 8.3 Symmetry selection rule

If the structure is x-mirror-symmetric, pump ⊗ pump is always x-even, so the SH mode **must** be
x-even (even `m`) for *every* pump mode and every tensor component. The survey therefore solves
only the `'0A'` class for SH modes and logs the rest as symmetry-forbidden (numerical residue
≈ 10⁻¹⁶ relative). There is no vertical selection rule (the substrate breaks y-symmetry). **The rule
is valid only for symmetric geometries**; an offset strip, unequal sidewalls or a tilted c-axis
must disable it (`sh_bc` in `survey.py`).

### 8.4 Loss and optimum length

With power-loss coefficients `α_p` (pump) and `α_s` (SH), undepleted pump:

```
P_SH(L) = η_norm · P_p² · L_eff²
L_eff(L) = e^(−α_s L/2) · (e^(ΔL) − 1) / Δ,      Δ = α_s/2 − α_p          (L_eff → L when lossless)
```

The code scans `L` from 1 µm to 0.2 m, finds the `L` that maximises `L_eff` (`L_opt_mm`), and
reports the **peak efficiency** `η_norm · L_eff,max²`. NCE itself is unchanged by loss.

### 8.5 Cerenkov (radiated SH) — the driven solve

The pump (1 W, field `E_p`, index `n_p`) drives a polarisation sheet that is **fixed** at axial
wavevector `k_z = 2β_p`, so the SH cannot be a guided mode and leaves transversely at a constant
rate per unit length. The solver (`cerenkov_fdfd.py`) solves, on the cross-section with
stretched-coordinate PML on all sides,

```
curl curl E − k0² ε(x,y) E = k0² P_NL / ε₀             (∂z → i k_z, ε complex at λ_SH)
dP_SH/dz = κ_C · P_pump²                                κ_C reported in %/W/cm
P_SH(L)  = κ_C P_p0² (1 − e^(−2 α_p L)) / (2 α_p)       linear in L, unlike L² for guided SHG
```

κ is the Poynting flux through a box just inside the PML, split by side (substrate / top clad /
left / right), and cross-checked against the work done by the source
`(ω/2) ∫ Im(P_NL* · E) dA`. **Validation:** matches analytic line-source radiation to < 1 %, and
flux equals source work to 0.1 %. If a guided SH mode has `n_eff ≈ n_p`, the driven problem
resonates; that is the guided phase-matched case and the solver reports the field energy to flag it.

**Physical caveats found along the way:** emission from a high-index AlN core into sapphire is
strongly suppressed even when index-allowed (the SH transverse wavelength inside the core, about
130 nm, is far shorter than the source, so emission cancels; κ ≈ 10⁻⁵ %/W/cm in a test). Efficient
Cerenkov needs the nonlinear layer embedded in a cladding whose SH index is close to `n_eff,pump`.
Absorption in the core matters: with absorbing ScAlN, ≈ 99.9 % of generated SH is absorbed and only
a skin near the substrate interface radiates, which is why thin cores win. The pump must also be
**bound** (`pump_is_bound`; for the ScAlN-on-AlN rows TM00 needs Sc ≳ 27.5 %).

### 8.6 Window / box-mode artifacts

The simulation window has hard walls. An SH "mode" whose field has not decayed by the window edge
(`lateral_edge_ratio`) is a box mode of the window — part of the radiation continuum — not a
confined mode, and mimics a real one. **98.2 % of screened crossings in the loaded family were
such artifacts.** They are rejected at screening time (`max_sh_edge_ratio = 0.02`), so the refine
budget goes to real candidates. SH modes whose `n_eff` is below the largest cladding/substrate
index at that wavelength are likewise radiation, belong to the Cerenkov channel, and are excluded
from guided matching.

## 9. The loss model

Loss enters the headline metric (loss-limited peak efficiency), so it is the most assumption-laden
part of the project. Full detail and the physics of each term:
[../loss_studies/MANUAL.md](../loss_studies/MANUAL.md). In summary:

| Term | Pump (~450 nm) | SH (~225 nm) |
|---|---|---|
| Roughness scattering | EMode-native `em.scattering()` (σ = 1.0 nm sidewall since 2026-12-08, was 2.5; 0.3 nm top/bottom; Lc 50 / 10 nm) | same, on the SH mode |
| Interface / sidewall absorption | post-processed `absorption_model` mechanisms (`pump_absorption_mechanisms`) | none (`sh_absorption_mechanisms = []`) |
| Bulk absorption of strip/shell materials | — | from fitted n,k: TiO₂, SiNx, ScAlN (Bäumler fit, extrapolated), confinement-weighted |
| AlN's own SH absorption | — | **flat 100 dB/cm, confinement-weighted** (an empirical calibration, range 15–680 dB/cm) |

**What is measured and what is assumed:**

- **SH loss is an assumption, not a measurement.** 100 dB/cm is ≈ 5.4× the ridge's modelled pump
  loss (19.6 dB/cm); the working rule is **SH loss = 5–10× pump loss**. Adding the 100 dB/cm term
  lowers the ridge peak efficiency by 1.6× (median), up to 10.8×. Treat results as sensitivity
  studies (`guided_sh_loss_ratio.py`).
- **AlN's own measured k was rejected as the SH loss** (the ellipsometry value implies ≈ 10⁵ dB/cm,
  3–4 orders above what devices permit); the device-calibrated 100 dB/cm replaces it.
- **Strip and shell materials absorb the SH hard:** k at 225 nm is 3–5 orders above the assumed AlN
  loss, so *any* SH overlap with TiO₂, SiN or ScAlN carries ≈ 10⁵–10⁶ dB/cm.
- **Scattering vs wavelength is unresolved.** For a fixed ridge (Lc = 50 nm) EMode scattering
  *falls* toward the UV (8.0 → 4.6 dB/cm, 450 → 220 nm) while Payne-Lacey *rises* ≈ 1.5×; the
  literature trend is steeper (≈ λ⁻⁴). The TM04 / TM00 loss ratio is 9× at Lc = 2 nm, 4× at 10 nm,
  2× at 50 nm, so a 5–10× SH/pump ratio needs a short correlation length.

**Pump absorption baseline (set 2026-12-08, corrected the same day).** `survey_config.py` carries the same
canonical set as `loss_studies` (`emode_common/baseline.py`): the model **as it stood when it was matched to the
GL03 post-anneal straight-guide losses** (Drive sheet "Loss Model (9-2026, monarch) Charts"). Seven mechanisms
(four at the growth interface, three at the sidewalls) and **sidewall roughness σ = 1.0 nm** (Lc 50 nm; top/bottom
0.3 nm, 10 nm). The first 2026-12-08 version was copied from the deck table (σ = 2.0 nm, α₀ written as X/4); it does
not reproduce the match (it gave 31 / 17 / 7 dB/cm at 250 / 350 / 700 nm against the measured 27.0 / 20.1 / 13.4)
and was replaced. The recovered values (read from a screenshot of the matching code, and checked against the
sheet's model columns to within 0.2 dB/cm at h = 340, 380 and 600 nm) are: dislocations exp 2 000 dB/m, L 40;
C step 3 500, L 50; Si step 3 500, L 50; O step 5 000, L 50 (the four interface terms); oxidation ingress exp
2 000, L 40; sidewall contamination step 2 000, L 40; sidewall damage 0, L 50. Before 2026-12-08 the survey used
the same four interface terms with no sidewall terms and σ = 2.5 nm. Roughness is in the geometry fingerprint,
the absorption list is not: runs solved earlier are kept but never resumed. **Existing survey runs and
`reprocess_run.py` outputs describe the old baseline until re-solved.**

**Validation of the corrected baseline** (2026-12-08; EMode, h = 350 nm ridge, TM00; `validate_survey_loss_vs_gl04.py`,
`validate_dense_loss_curves.py`, `validate_survey_loss_vs_liu.py`). Predicted vs measured loss, dB/cm. The
widths are the bottom width of the ridge (`w_core`).

| 450 nm, by width | GL03 post-anneal (straight, 13 dB coupling assumed) | **model** (scat + abs) | GL04 as-grown (straight, 14.5 dB coupling) |
|---|---|---|---|
| 250 nm | 27.0 | **27.1** (4.4 + 22.7) | 29.5 |
| 350 nm | 20.1 | **19.0** (1.9 + 17.2) | 27.9 |
| 700 nm | 13.4 | **12.6** (0.3 + 12.2) | 25.7 |
| 1200 nm | 14.4 | **11.5** (0.1 + 11.3) | 25.4 |

| 350 nm wide, by wavelength | GL04 cutback slope | **model** |
|---|---|---|
| 450 nm | 26.0 ± 4.2 | **19.0** |
| 532 nm | 17.3 ± 4.6 | **20.1** |
| 635 nm | 7.8 ± 3.7 | **20.7** |

| Liu 2018 (single-crystal MOCVD AlN) | measured | **model** (scat + abs) |
|---|---|---|
| TE 390 nm, 800 nm wide | 8.0 | **11.0** (1.4×) |
| TE 455 nm, 800 nm wide | 3.5 | **11.5** (3.3×) |
| TE 390 nm, 400 nm wide | 20.2 | **41.9** (2.1×) |
| TM 390 nm, 600 nm wide | 9.6 | **7.1** (0.7×) |

What this shows:

1. The baseline reproduces **GL03 post-anneal** across width: 27.1 / 19.0 / 12.6 against 27.0 / 20.1 / 13.4 at
   250 / 350 / 700 nm (the 1200 nm point, 14.4, is under-predicted at 11.5). This is the set the model was tuned
   on, so it is a fit, not a test.
2. It is **far below GL04 as-grown** for every width wider than the narrowest: GL04 is nearly width-independent
   (≈ 25–30 dB/cm); the baseline falls from 27 to 11 dB/cm. One parameter set does not describe both lots.
3. The model has **no wavelength decrease** (19.0 → 20.7 dB/cm, 450 → 635 nm; the absorption terms rise slightly
   with wavelength through the step-profile overlap), whereas GL04 falls 26 → 7.8. That needs the
   `absorption_lambda` exponent or the bulk film term (case `asgrown_gl04`).
4. Against the published low-loss Liu devices the baseline over-predicts the TE points by 1.4–3.3× and
   under-predicts the TM point (0.7×): it sits between a good published device and our as-grown GL04.
5. The `gl04_*` presets from November were fit to a different baseline (σ = 2.5 nm, interface-only) and cannot be reused;
   the reference cases below were refit on this one.

**Risks of treating the baseline as an "annealed GL03" model:**

- *What the GL03 anneal comparison does and does not show.* GL03 is the only annealed lot and our best in-house
  material (450 nm slope 32.3 → 20.0 dB/cm after anneal; device id5.2 excluded as known defective). Per-device
  drops do not grow with length, the re-polish was done in the same step, and only post-anneal data exist at
  other wavelengths, so the drop cannot be attributed to the anneal alone and no before/after wavelength
  comparison is possible.
- *The width trend comes from placeholders.* Only the C and O interface terms have literature anchors. Si
  impurities and the three sidewall mechanisms are engineering placeholders, yet the sidewall terms supply a
  large share of the absorption in narrow guides. The match is a tuned fit and may not transfer to the rib,
  loaded or hybrid families, where the sidewall exposure differs.
- *Optimistic for as-grown material and wide guides*, and flat in wavelength (items 2-3).
- *The SH calibration needs re-checking.* The flat 100 dB/cm SH loss was inverted from measured device output using the
  pump loss of the time (≈ 15.8 dB/cm for the ridge h = 350, w = 500, TM00 → TM04 device). The corrected baseline gives
  14.5 dB/cm there, so the drift is small, but the inversion has not been redone; treat 100 dB/cm as an assumption (rule:
  SH loss = 5-10× pump).
- *Mixed provenance.* Existing survey runs were solved at σ = 2.5 nm with the old absorption set. Absorption can
  be refreshed with `reprocess_run.py`, but scattering cannot; reports, charts and the spreadsheet that embed the
  old model's predictions (Literature_Loss_Report, loss_overview chart, the Liu "×N" labels, aln_loss_report)
  describe the old baseline until rebuilt.

**The three reference loss cases (2026-12-08).** `loss_model.CASES` now holds three named pump-band
cases, each an EMode-free fit to measured data (SH-band loss is untouched; set it separately,
e.g. as 5-10x pump):

| Case | Anchor | Settings |
|---|---|---|
| `asgrown_gl04` (pessimistic) | GL04 as-grown: ~25 dB/cm, nearly width-independent (7 points, χ² = 0.42) | scattering ×1 (chosen, not fitted), absorption ×0.15, bulk film loss C = 24.5 dB/cm · Γ_core, shared wavelength exponent p = 3.31. |
| `gl03_best_inhouse` (central) | GL03 post-anneal straight-guide loss 27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm (and the 350 nm cutback slope 20.0 ± 6.4): the best material made in-house (name does not claim the anneal caused it) | the baseline unchanged (27.1 / 19.0 / 12.6 dB/cm there) |
| `best_published_liu` (optimistic) | Liu 2018 TE points | baseline ×0.47 on scattering and absorption (model/measured 0.65 / 1.56 / 0.98; the TM point stays under-predicted at 0.35) |

Why `asgrown_gl04` needed a new term: GL04 loss is flat in width, while the baseline is
localised (27 dB/cm at w = 250 nm, 11 at 1200 nm), and rescaling scattering, absorption and a wavelength exponent alone
does not reproduce it (χ² ≈ 61 for the best 3-parameter fit). The bulk film loss term (formerly `volume_scattering`; it already existed in
`loss_model`, off by default) is weighted by core power, so it is nearly width-independent; with it the
fit works. **Logging.** Since 2026-12-08 the survey writes three separate pump loss columns -- `pump_scattering_dB_per_m` (sidewall only), `pump_absorption_dB_per_m` (localized absorption mechanisms + bulk material terms) and `pump_bulk_film_loss_dB_per_m` -- and the same three for SH (`sh_bulk_film_loss_dB_per_m`); `pump_modes.csv` has `bulk_film_loss_dB_per_m`. The column is 0 unless `loss_model` enables `bulk_film_loss` (only `asgrown_gl04` does). Total loss = scattering + absorption + bulk film. Every script that sums losses (`nce_decomposition`, `extract_subfigure_data`, `tm10_near_tm00`, `guided_loss_cases`, `guided_sh_loss_ratio`, `guided_sh_loss_literature`, `build_aln_loss_report`) adds the bulk film columns when present (missing = 0, so older runs are unchanged); `summarize_run` lists them. Any new script that totals loss must do the same. Caveats: the flatness rests on the assumed 14.5 ± 1 dB coupling loss; the data constrain
the data cannot measure sidewall roughness: scattering ×0 to ×1.5 all fit (χ² 0.33-0.54; absorption and C trade against it) and ×2 fits worse (χ² 2.4), so ×1 was chosen, with absorption ×0.15 and C = 24.5; lowering C does not make room for more scattering (it steepens the width trend: C = 15 gives χ² 4.6); much of this case is a modelling choice rather than a measurement; the 450/532/635 nm slopes fix only the combined wavelength slope: absorption and bulk-film exponents are degenerate (p_abs 0→6 with p_vol 6.6→2.4 all give χ² 0.33–1.2), so the shared p = 3.29 is one point on that line; the bulk term could equally be uniform defect absorption as film scattering. The
anneal effect itself: GL03 450 nm slope fell 32.3 → 20.0 dB/cm (id5.2 excluded: known defective device),
but the paired per-device total drops do not grow with length and the re-polish was done in the same step;
no pre-anneal data exist at 532/635 nm, so it can't be checked there.
The November `gl04_*` / `target_anneal_*` presets are kept as `STALE_CASES` only to reproduce old
outputs. Use `loss_model.case('<name>')` to get a config and put it in `SETTINGS['loss_model']`; this
key, like the absorption mechanisms, is excluded from the fingerprint.

**Validation against measurements** (read-only checks that nothing is recalibrated):
`validate_survey_loss_vs_gl04.py` runs the survey's own pump-loss model at the geometry of our
GL04 gauge lot (c-plane AlN on sapphire, 350 nm core, PECVD SiO₂ clad, TM, widths 250/350/700/1200
nm, 450/532/635 nm) and compares with the measured cutback and straight-guide loss;
`validate_survey_loss_vs_liu.py` does the same for Liu et al., Optica 5, 1279 (2018). Both need
EMode and write `runs/gl04_validation.csv` / `runs/liu_validation.csv`.

## 10. The 840 → 420 nm study

A separate target: an AlN ridge phase-matching an **840 nm pump to 420 nm SH**. The survey's default
AlN dispersion (a literature fit tuned to 215–470 nm) is **wrong at 840 nm** (its n_e rises beyond
≈ 600 nm: 2.206 vs a measured 2.106), so these configs use the extended-range fit of the GL04 wafer
(AM171, 300–1700 nm, rms 0.0005 o / 0.0007 e) from `materials/aln_fits_extended_range.json`, key
`'AM171 new model 2.4.26 | 300-1700 nm'`. **The loss terms are tuned for 450/225 nm and are not
meaningful here — read the phase-matching width and NCE only.**

| Config / run | What |
|---|---|
| `survey_config_840_420_smoke` | one geometry (w = 500) timing/sanity check (≈ 370 s) |
| `survey_config_840_420` → `ridge_840_420` | h = 350, w = 250–1000 nm step 50, window 400–440 nm, TM00 pump, 50 SH modes |
| `survey_config_840_420_fine` → `ridge_840_420_fine` | w = 510–540 nm step 10 |
| `survey_config_840_420_sens`, `_sens2` | sensitivity to height, sidewall angle and dispersion offsets |

**Result (2026-11-19).** The only TM-like crossing in range is **TM00 → TM20**: SH at 407.0 nm for
w = 500; the fine scan gives 413.6 / 420.3 / 427.0 / 433.8 nm for w = 510 / 520 / 530 / 540, so
**420.0 nm at w ≈ 519.6 nm** (d λ_SH/dw = 0.675 nm/nm; NCE ≈ 26 %/W/cm² there). Sapphire sets the
guidance limit: the pump `n_eff` must exceed ≈ 1.79 at the phase-matching point (w ≤ 300 is
unguided). **Sensitivities at w = 520:** sidewall angle dominates (≈ 4 nm SH per degree, about
6 nm of width per degree), then height (±10 nm → ∓2.7 nm SH, equivalent to ≈ 4 nm of width), then
dispersion scatter (n_e ± 0.004 → ± 1.0 nm). **Measure the real etch angle:** the 5° default is not
a measurement. Not done: a 2-D width × height map, a TM10 pump, loss assessment, other substrates.

Tools: `dn_trace_report.py <run>` (closest approach of every SH track to the pump) and
`make_840_420_charts.py` → `runs/840_420_charts/`.

## 11. What to distrust: corrections and open items

**Errors found and fixed — results from before these dates are wrong or superseded:**

| Issue | Effect | Resolution |
|---|---|---|
| `Hybrid.build()` never set the AlN core's `position`, so EMode stacked it on top of the shell instead of embedding it (found 2026-10-10) | all 52 early "hybrid" geometries described a different structure | fixed; the old runs are kept as the archival `pedestal` family; re-run as row 6 (47 geometries) |
| Window / box-mode crossings counted as real (loaded family) | 98.2 % of screened crossings were artifacts | screened at source; ridge re-verified clean (0 window-limited) |
| AlN's measured k used as SH loss | 3–4 orders too high | replaced by the calibrated 100 dB/cm |
| Cerenkov: 2000 nm substrate "gain" | a 10–200× jump was window clipping (top clad cut off) | the window now auto-expands; κ(2000) = κ(1000) to < 1 % |
| Cerenkov: lossless core model | κ unconverged (≈ 10× spread) and unphysical | absorbing-core model; earlier κ superseded |
| Cerenkov: unbound pump modes | box modes counted as pumps | filter on `pump_is_bound` |
| EMode v1.0.0 returned NaN scattering for loaded modes | scattering missing | fixed by updating to v1.0.4 |

**Open items:**

1. **SH loss at 215–235 nm is unmeasured** (100 dB/cm is calibrated, range 15–680 dB/cm).
2. **d33 of ScAlN** is disputed in the literature; the 41 % Sc value used in rows 5.2 and 8 is
   extrapolated.
3. **ScAlN k(225 nm)** is extrapolated from digitised Bäumler data, not measured on our films;
   guided-strip efficiency scales as 1/s².
4. **EMode vs Payne-Lacey scattering trend with wavelength** disagree (section 9).
5. **High-order mode labels are approximate.** Labels like TM60 or TM107 come from node counting;
   treat a `?` as real.
6. **Row 5 `geometries.csv` records `strip_material = TiO2`** although the strip equations are
   ScAlN (a label default, not a physics error).
7. **Not run:** rows 2, 7, 9, 10; TE pumps and lossless-resonance engineering in the Cerenkov sweep;
   extraction design for Cerenkov (z-periodic 3-D model).
8. **The loss-presets refit** is outstanding after the absorption baseline switch; the GL04 check
   (section 9) shows a simple rescale of the new baseline does not fit GL04 (χ² ≈ 143).
9. `shg_physics.bulk_loss_dB_per_m` is unused dead code from an abandoned approach (kept for a
   future Im(n_eff) source such as PML leakage).

## 12. EMode and environment gotchas

(Full detail: `../phase_matching_pipeline/reference/EMode_Troubleshooting_Log.md`.)

- **Single-seat licence.** "No licenses are available" usually means the other machine has a live
  session. `launch_session(..., clear='all')` kills other EMode sessions *on this machine*.
- **EMode.exe is unstable under repeated calls in one process.** That is why each geometry gets a
  fresh session and the run checkpoints per geometry; just re-run after a failure.
- **Facts established for EMode 1.0.4:** `boundary_condition='0A'` returns exactly the x-even class
  and `'0S'` the x-odd class (fields come back unfolded on the full window); `max_effective_index`
  is a **target** (EMode returns the `num_modes` modes nearest it, not those below it);
  `integral(Sz) = 1` with `Sz = Re(E × H*)` (no ½) — the survey renormalises to 1 W; there is no
  permittivity export (masks come from the geometry builder); **PML combined with a symmetry
  boundary crashes the FDM**, which is why leaky SH modes are handled by the driven FDFD instead;
  profile labels must not contain `.`; equation strings must avoid scientific notation
  (`'disallowed character'`).
- **`em.plot(file_name=...)` needs an absolute path.**
- **A complex `refractive_index_equation` crashes `em.FDM()`**, and `add_material(loss=...)` never
  reaches a plain FDM solve; bulk absorption is therefore applied as a post-solve perturbation
  (`survey.bulk_absorption_loss`).
- **EMode version.** This machine (BRENT2) runs 1.0.4; a newer version is offered. Results were
  produced on 1.0.4; upgrading may change them, so re-run `test_*` and a smoke run first.
- **A notebook open in VS Code keeps its own in-memory copy.** After an external edit use *File:
  Revert File*; never edit a notebook on disk while it is executing.
- **The base Python has no matplotlib.** Use `UVPY_venv`.

## 13. Machines, data and git

- Tracked in git: all scripts, configs, and each run's `geometries.csv`, `pump_modes.csv`,
  `crossings.csv`, `progress.log`; the reports and summary CSVs in `runs/`.
- **Not in git:** `runs/*/exports/` (hundreds of MB per sweep) and `runs/*/traces/`; `*.eph`
  simulation files; `survey_stdout*.log`. Anything needing fields (`plot_crossing.py`,
  `reprocess_run.py`, `cerenkov_run.py`, `plot_dispersion.py`) works only on the machine that ran
  the survey, or after copying those folders across. Some stored crossings (e.g. 140 of 280 in
  the TM10 comparison) have no local export for this reason.
- `runs/` is about 1.1 GB locally. Long sweeps may move to a third machine; copy `exports/` and
  `traces/` back by hand if you want to post-process them elsewhere.
- Shared-drive data (not in the repo): the GL03/GL04 cutback workbooks under
  `G:\Shared drives\Corp Main\Engineering\LAB Studies\on Samples\GaugeLots\` and the literature PDFs.

## 14. Related documents and planned reorganisation

- [README.md](README.md) — terse run reference. [PLAN.md](PLAN.md) — dated design/findings log.
  [../loss_studies/literature_study/PayneLacey_Primer.md](../loss_studies/literature_study/PayneLacey_Primer.md) — status of the scattering model.
- `handoff/` — seed notes for resuming specific threads: `SHG_840_420_thread.md`, `TM10_pump_thread.md` (the literature-loss one is now `../loss_studies/literature_study/Literature_loss_thread.md`).
- `runs/field_guide_report.pdf`, `runs/input_assumptions_report.pdf`, `runs/simulation_study_plan.pdf`
  — printed records. `../loss_studies/literature_study/out/Literature_Loss_Report.docx` — the intrinsic-loss literature study.
- Slide decks (Google Drive; November 2026): **"SHG Surveys"** (`shg_survey_v2.4`) and **"Loss in
  AlN Waveguides"**.
- **Done 2026-12-08:** the intrinsic-loss literature study moved to `../loss_studies/literature_study/`.
  The EMode-dependent pieces (Γ for published geometries, scattering-vs-wavelength computations, the
  GL04/Liu validations) stay here. The moved scripts still import survey code through a temporary path
  hack until the shared-code package exists.
