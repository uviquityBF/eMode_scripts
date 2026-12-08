# loss_studies — Manual

*Renamed from `loss_vs_dimensions/` on 2026-12-08. File names inside were kept as they were
(`sweep_loss_vs_dimensions.py`, `loss_vs_dimensions_results.csv`, …) because existing results and
checkpoints depend on them.*

This manual is written so you can pick the project back up **without Claude**. It says what the
folder does, what to run and in what order, what each file is for, the physics behind the numbers,
and what to be suspicious of.

**Contents**
1. [What this folder is for](#1-what-this-folder-is-for)
2. [Quick start](#2-quick-start)
3. [File tree](#3-file-tree)
4. [How the pieces fit together](#4-how-the-pieces-fit-together)
5. [Running things](#5-running-things)
6. [Theory](#6-theory)
7. [Data files and where they live](#7-data-files-and-where-they-live)
8. [Current state of the data](#8-current-state-of-the-data)
9. [How this is used by `shg_mode_survey`](#9-how-this-is-used-by-shg_mode_survey)
10. [Known limitations and open items](#10-known-limitations-and-open-items)
11. [EMode gotchas](#11-emode-gotchas)
12. [Related documents](#12-related-documents)

---

## 1. What this folder is for

**Question it answers:** how does the propagation loss of the **fundamental TM00 mode** of an AlN
ridge waveguide change with **core height `h` and width `w`**, at the pump wavelength (450 nm)?

It splits loss into two mechanisms and adds them:

| Mechanism | How it is computed | Needs EMode? |
|---|---|---|
| **Roughness scattering** (sidewall + top/bottom) | EMode's built-in Volume Current Method (VCM) at each (h, w); a pure-Python Payne-Lacey-style model reproduces it once calibrated | EMode once per point; Python afterwards |
| **Material absorption**, concentrated near the growth interface and the sidewalls | Pure Python, from the exported mode profile | Never |

**The central design idea:** solve each mode in EMode **once**, with no absorption, and export its
field data. Every later question — "what if the interface absorption were twice as strong?", "what
if sidewall roughness were 3 nm?" — is answered in Python from that export in a fraction of a
second, without another EMode call and without using the single-seat EMode licence.

**Deliverable:** loss-vs-width curves (one line per height), a per-mechanism breakdown, and a 3-D
loss-vs-(h, w) surface, all in dB/cm.

## 2. Quick start

Everything is run from **inside this folder** (the scripts use relative paths for their CSV and
export folders).

**Day to day (no EMode needed)** — once a sweep and a calibration exist, which they do on the
machine that ran them (see [section 7](#7-data-files-and-where-they-live)):

1. Open `Loss_vs_Dimensions_Dev.ipynb` in the notebook environment you normally use.
2. Run the setup cell (cell 1). It imports `emode_helpers` but does not start EMode.
3. Jump to **Section 8**. Run **Cell A** (loads the results CSV, the field exports and the saved
   calibration from disk), edit **Cell B** (the single "ALL LOSS-CONTRIBUTOR ASSUMPTIONS" cell), then
   run **Cell C** and the optional plot cells below it.

**Adding geometry points (uses EMode)** — Section 3 of the notebook: edit the height/width ranges
in Cell A, run Cell B (`sw.main()`). Already-solved points are skipped.

**Command-line equivalents** (from this folder):

```
python sweep_loss_vs_dimensions.py     # EMode: solve missing (h, w) points
python calibrate_scattering.py         # fit Payne-Lacey factors, writes scattering_calibration.json
python verify_mode_profiles.py         # check every exported point is really TM00
python plot_loss_vs_dimensions.py      # quick plots  -- UNCALIBRATED, see warning below
```

> `python plot_loss_vs_dimensions.py` on its own now uses the **canonical** absorption set and loads
> `scattering_calibration.json` automatically (set 2026-12-08). If that JSON is missing it prints a
> warning and falls back to uncalibrated factors of 1.0 (trends only, not absolute values).

**Python environment.** On this project the notebooks and scripts run in the `UVPY_venv` virtual
environment (`C:\Users\brent\Documents\Python Virtual Environments\UVPY_venv`), **not** the base
Python, which has no matplotlib. From a terminal, call
`"C:\Users\brent\Documents\Python Virtual Environments\UVPY_venv\Scripts\python.exe" <script>`.
See [section 5.7](#57-running-on-a-specific-machine) for what works on which machine.

## 3. File tree

```
loss_studies/
├── MANUAL.md                       <- this file
├── Loss_vs_Dimensions_Dev.ipynb    interactive driver for everything below (9 numbered sections)
│
├── sweep_loss_vs_dimensions.py     [EMode] the sweep: solve TM00 at each (h,w), native scattering, export fields
├── emode_export.py                 [EMode-facing] pulls fields/scattering out of an EMode session; builds the core mask
├── inspect_emode_outputs.py        [EMode] one-time diagnostic that confirmed EMode's return shapes/units
│
├── absorption_model.py             [pure numpy] non-uniform absorption loss from an exported mode
├── scattering_model.py             [pure numpy] Payne-Lacey-adapted scattering (sidewall + top/bottom)
├── calibrate_scattering.py         [pure numpy] least-squares fit of the two Payne-Lacey calibration factors
├── plot_loss_vs_dimensions.py      [matplotlib] loads results, applies the assumptions dict, makes plots/CSVs
├── verify_mode_profiles.py         [matplotlib] TM00 mode-identity check over every exported point
│
├── docs/
│   ├── LossVsDimensions_Model_Guide.docx        earlier Word guide to this pipeline (Revision 2)
│   └── AlN_Absorption_Literature_Review.docx    literature support for each absorption mechanism's alpha0 / L
│
│   --- generated data (gitignored, so NOT synced by git) ---
├── loss_vs_dimensions_results.csv  one row per attempted (h,w): n_eff, native scattering, roughness used, status
├── field_exports/                  h{H}_w{W}.npz   exported mode fields -- the only input the Python models need
├── field_profile_plots/            h{H}_w{W}.png   per-point |Ex|/|Ey|/|Ez| plots from verify_mode_profiles.py
├── loss_csv_exports/               absorption_vs_hw.csv, scattering_vs_hw.csv, total_vs_hw.csv
├── scattering_calibration.json     the fitted calibration factors (fit on the common-geometry subset)
├── scattering_calibration_all105_2026-12-08.json   the previous all-points fit, kept for comparison
└── *.png, *.eph                    plots and EMode simulation files (the .eph files are gitignored everywhere)
```

Used from outside this folder: `shg_mode_survey` imports `absorption_model.py` and
`scattering_model.py` from here (see [section 9](#9-how-this-is-used-by-shg_mode_survey)).
`sweep_loss_vs_dimensions.py` and `inspect_emode_outputs.py` import `emode_helpers.py` from
`../phase_matching_pipeline/`.

## 4. How the pieces fit together

```
          EMode (licence, minutes per point)                       Python only (instant)
 ┌──────────────────────────────────────────────┐        ┌─────────────────────────────────────────┐
 │ sweep_loss_vs_dimensions.py                   │        │                                         │
 │   for each (h, w):                            │        │  field_exports/*.npz                    │
 │     solve lossless TM00 @ 450 nm              │  npz   │     │                                 │
 │     em.scattering()  -> native VCM scattering ├───────>│     ├─> scattering_model.py ──┐         │
 │     export Ex,Ey,Ez,Sz, core mask             │        │     │       ^ calibration     │         │
 │   append row to results CSV                   │  csv   │     │       │ factors         │         │
 └───────────────────────────────────────────────┘ ──────>│     │   calibrate_scattering.py         │
                                                          │     │   (fits vs the native values)     │
                                                          │     └─> absorption_model.py ──┤         │
                                                          │                               v         │
                                                          │               plot_loss_vs_dimensions.py│
                                                          │               (one `assumptions` dict)  │
                                                          │                    │                    │
                                                          │   plots, loss_csv_exports/, 3-D surface │
                                                          └─────────────────────────────────────────┘
        verify_mode_profiles.py reads field_exports/*.npz to confirm each point is TM00.
```

The single object that carries every tunable input through the plotting layer is the
**`assumptions` dict**: absorption `mechanisms`, `n_core`, `n_clad`, `n_substrate`,
`sigma_sidewall` / `Lc_sidewall`, `sigma_horizontal` / `Lc_horizontal`, `calibration_factor`,
`calibration_factor_horizontal`. The notebook builds its own copy in Section 8.

## 5. Running things

### 5.1 The sweep — `sweep_loss_vs_dimensions.py`  *(EMode)*

**What it does.** For each `(h_core, w_core)` it launches a fresh EMode session, builds the
waveguide (`emode_helpers.setup_waveguide`), assigns roughness to the core shape, solves the
**lossless** mode, runs `em.scattering()`, and exports the mode fields. It writes one results row
and one `.npz` per point.

**Fixed settings (top of the file):** pump 450 nm; AlN Sellmeier (`EQ_O`/`EQ_E`); sidewall 5°;
substrate height 1000 nm; roughness `ROUGHNESS_RMS = [2.0, 0.3]` nm and
`CORRELATION_LENGTH = [50.0, 10.0]` nm, each **`[vertical (sidewall), horizontal (top/bottom)]`**
per EMode's convention; grid 10 nm × 10 nm; `NUM_MODES = 4`; `MAX_EFFECTIVE_INDEX = 2.6`.
Defaults for the grid are `HEIGHTS = [300, 340, 380]`, `WIDTHS = 300…1000 step 50`; the notebook's
Section 3 Cell A overrides these.

**Checkpoint / resume.** A point counts as done only if its row has `status == 'ok'`, its `.npz`
exists, **and** its logged roughness/correlation match the *current* constants. So:
- an interrupted run or a transient EMode failure only costs the points not finished — re-run and it
  continues (failed points are retried automatically);
- **if you change `ROUGHNESS_RMS` / `CORRELATION_LENGTH`, every point is treated as not done** and
  gets re-solved. This is deliberate — it stops two roughness settings mixing in one file.
- a changed CSV column layout is migrated automatically (rows with the old layout are dropped).

**Live sanity check.** Each solve prints `TE_fraction`; if it exceeds `0.1` the script prints a
warning that mode 0 may no longer be the TM-dominant fundamental at that geometry. (This sweep has
no mode-tracking, unlike the survey — mode index is not a stable identifier, see
[section 11](#11-emode-gotchas).) Always follow a sweep with `verify_mode_profiles.py`.

### 5.2 Calibration — `calibrate_scattering.py`

Fits the two scale factors of the Payne-Lacey model against EMode's native scattering:

- **sidewall (vertical) factor** against `scattering_vertical_dB_per_m`
- **top/bottom (horizontal) factor** against `scattering_horizontal_dB_per_m`

They are fit **independently**. Output: per-point comparison tables plus R² for each, saved to
`scattering_calibration.json`. In code: `cs.fit_and_report()` to fit, `cs.load_calibration()` to
reload. Re-run it whenever the sweep gains points or the assumed indices change.

**Which points are fit (changed 2026-12-08).** Only the *commonly used geometries*:
`CALIBRATION_H_MAX = 400` nm and `CALIBRATION_W_MAX = 800` nm, i.e. the survey's ridge grid
(h 300 to 400 nm, w 300 to 800 nm). With the current data that is **44 of the 105 points**
(heights 300, 340, 380, 400 nm × widths 300 to 800 nm). Call
`cs.fit_and_report(h_max=None, w_max=None)` to fit every point instead. The reasons:

| | all 105 points (old) | common subset, 44 points (new) |
|---|---|---|
| sidewall factor | 0.922 (R² 0.990) | **0.859** (R² 0.996) |
| top/bottom factor | 1.302 (R² 0.983) | **1.309** (R² 0.975) |
| sidewall model ÷ EMode, on the common subset | 1.02 to 1.20, median 1.09 | **0.95 to 1.12, median 1.01** |

The tall, narrow cores (h ≥ 600 nm) were dragging the sidewall factor high, and the top/bottom
term is known to fail per-point there anyway. The top/bottom factor barely moves; its R² is a little
lower on the subset because there is less spread to explain. On the tall/narrow points the new
sidewall factor under-predicts by about 12 % (ratio 0.85 to 0.90) — expected, since they are
outside the calibration range. The saved JSON records `h_max`, `w_max`, `n_points` and
`n_points_total`.

> Why the sidewall-only comparison matters: EMode's `scattering_sum` equals
> `scattering_vertical_edges + scattering_horizontal_edges` (confirmed live). Comparing a
> sidewall-only Python model against the *combined* EMode number would be apples-to-oranges, which
> is why the two terms are fit separately.

### 5.3 Plots and exports — `plot_loss_vs_dimensions.py`

Key functions (all take the `assumptions` dict):

| Function | Produces |
|---|---|
| `load_results(csv)` | the `ok` rows; by default only the latest roughness setting, so mixed-roughness rows can't zigzag a plot |
| `plot_totals(rows, heights, assumptions, log_scale=False)` | 3-panel figure: scattering / absorption / total vs width, one line per height |
| `plot_mechanism_breakdown(rows, heights, assumptions)` | per-mechanism absorption contributions |
| `plot_loss_surface(rows, assumptions, quantity='total')` | 3-D loss-vs-(h, w) surface. `quantity` is `'total'`, `'scattering'` (sidewall + top/bottom), `'scattering_vertical'` (sidewall only), `'absorption'`, or the name of a single mechanism |
| `export_loss_csvs(rows, assumptions, out_dir='loss_csv_exports')` | three matrices (h down rows, w across columns, dB/cm per cell) |

### 5.4 Mode-identity check — `verify_mode_profiles.py`

For every `.npz` in `field_exports/`, plots `|Ex|`, `|Ey|`, `|Ez|` into `field_profile_plots/` and
prints the energy fractions in each component. A clean TM00 has `|Ey|` dominant (the one-lobe
profile centred in the core), `|Ex|` showing a weak four-lobe pattern and `|Ez|` a weak two-lobe
pattern. Any point whose TE-like fraction exceeds **10 %** is flagged `<-- FLAGGED`. It uses an
E-field energy proxy, not EMode's own `TE_fraction`; the plots remain the more trustworthy check.

### 5.5 One-time diagnostic — `inspect_emode_outputs.py`

Solves one mode and prints the shape/type of everything the sweep extracts. It was run once
(2026-09-21) and its findings are written into `emode_export.py`'s docstring. Re-run it only if
EMode or `emodeconnection` is upgraded and extraction starts failing. **It uses `clear='all'`,
which kills any other EMode session on the machine** — close other EMode notebooks first.

### 5.6 The notebook — `Loss_vs_Dimensions_Dev.ipynb`

| § | Section | Cost |
|---|---|---|
| 1 | Verify the core-geometry mask convention (solve one point, overlay the analytic mask) | EMode |
| 2 | Re-run the EMode-output diagnostic (optional) | EMode |
| 3 | **Run the sweep** — Cell A edits the ranges, Cell B runs `sw.main()` | EMode |
| 4 | Fit the scattering calibration factors | Python |
| 5 | Plot results (calibrated Payne-Lacey total) | Python |
| 6 | Explore absorption assumptions (older scratch cell, superseded by §8) | Python |
| 7 | Payne-Lacey (adapted) vs EMode-native scattering — calibration cross-check | Python |
| 8 | **Live loss-contributor assumptions — the main day-to-day workflow** | Python |
| 9 | Verify TM00 mode identity across the sweep | Python |

Run the setup cell first. Section 8 is self-contained (its Cell A loads everything it needs from
disk), so Sections 1-7 can be skipped once a sweep and calibration exist. Sections 4 and 5 also
define a `calibration` variable, but Section 8 does not depend on them. The notebook expects its
working directory to be this folder.

### 5.7 Running on a specific machine

*Checked 2026-12-08 on BRENT2 (the laptop):*

| Task | Works here? | Notes |
|---|---|---|
| Python-only work: calibration, plots, CSV export, mode-identity check, notebook §4-§9 | **Yes** | Needs `UVPY_venv`; the 105 field exports, results CSV and calibration file are present on this machine. |
| EMode work: the sweep, notebook §1-§3, `inspect_emode_outputs.py` | **Yes** | EMode 1.0.4 is installed at `C:\Program Files\EMode Photonix\EMode\EMode.exe`, `emodeconnection` is in `UVPY_venv`, and a test launch and close succeeded (about 46 s, licence available). EMode reports a newer version (1.0.8) is available; it was not upgraded. |

Things to watch: the licence is **single-seat**, so it fails if the desktop has a live EMode session;
the generated data folders are not synced by git, so a machine that never ran the sweep needs them
copied across (section 7); and `inspect_emode_outputs.py` uses `clear='all'`, which kills any other
EMode session on the machine it runs on.

## 6. Theory

### 6.1 Why post-process instead of asking EMode for loss?

A lossy mode solve gives one answer for one set of absorption assumptions. The mode *shape*,
however, barely depends on a weak absorption. So the lossless mode is solved once and the loss is
computed as a **perturbation** — the first-order result that modal loss is the field-weighted
average of the local loss.

### 6.2 Non-uniform absorption — `absorption_model.py`

For a weak, spatially varying power-absorption coefficient `α(x, y)` [dB/m], the modal loss is the
Poynting-flux-weighted average:

```
loss [dB/m] = ∫ α(x,y) · Sz(x,y) dA  /  ∫ Sz(x,y) dA
```

(only the positive part of `Sz` is used). Because the average is linear, `α` can be supplied
directly in dB/m. For a piecewise-uniform `α` this reduces to the familiar
*confinement factor × material loss*.

Each **mechanism** is a local coefficient `α₀` at a boundary that decays into the core over a
penetration depth `L`:

- **localization `'interface'`** — decays upward from the **bottom core/substrate interface only**;
- **localization `'sidewall'`** — decays inward from **both** sidewalls symmetrically;
- **shape** `'exp'`: `α(d) = α₀·exp(−d/L)`; `'step'`: `α(d) = α₀` for `d ≤ L`, else 0.

Mechanisms are independent and add. The seven defined are four at the growth interface
(dislocations, C, Si, O impurities) and three at the sidewalls (oxidation ingress, Si
contamination, etch damage). **Note the reported modal loss is far smaller than `α₀`**, because it
is averaged over the whole mode cross-section.

*Honest status of the parameters:* only some `α₀` / `L` values have literature support (C and O
near-450 nm absorption). Si impurities and **all three sidewall mechanisms are placeholders**.
Dislocations are literature-modelled as *scattering*, with a TM > TE dependence this model does not
capture. See `docs/AlN_Absorption_Literature_Review.docx`.

### 6.3 Native EMode scattering (Volume Current Method)

Each shape is given an RMS roughness and a correlation length. After the lossless solve,
`em.scattering()` treats the rough boundary as an equivalent polarization-current sheet and
computes the radiated power (Barwicz & Haus, J. Lightwave Technol. 23, 2719 (2005)). Results come
back separately for the vertical edges (sidewalls) and horizontal edges (top/bottom), in dB/m, and
are logged as `scattering_vertical_dB_per_m`, `scattering_horizontal_dB_per_m` and
`scattering_loss_dB_per_m` (their sum).

### 6.4 Payne-Lacey-adapted scattering — `scattering_model.py`

A from-scratch Python model, so that scattering can be re-evaluated for *any* roughness without
EMode. The physical structure follows Lacey & Payne (1990) and Payne & Lacey (1994): radiated power
per unit length is proportional to

1. the **roughness variance** σ²,
2. the **field intensity at the rough boundary**, and
3. the **roughness power spectral density (PSD) sampled where the guided mode can couple to
   radiation in the cladding**.

For an exponential autocorrelation `R(τ) = σ²·exp(−|τ|/Lc)` the PSD is

```
PSD(k) = 2σ²·Lc / (1 + (k·Lc)²)
```

A guided mode (`β = n_eff·k₀`) can radiate into a cladding plane wave at angle θ only if the
roughness supplies the spatial frequency `k = β − n_clad·k₀·cos θ`. The code evaluates

```
P_rad/L = C · k₀³ / (8π·η₀) · (n_core² − n_clad²)² · ∮|E|² ds · ∫₀^π PSD(β − n_clad k₀ cosθ) dθ
α [1/m] = (P_rad/L) / P_guided          loss [dB/m] = 4.343 · α
```

where `C` is the calibration factor, `η₀ = 376.73 Ω`, `∮|E|² ds` is the line integral of the total
field intensity `|Ex|²+|Ey|²+|Ez|²` along the boundary, and `P_guided` is the integrated positive
`Sz`.

- **Sidewall (vertical) term:** boundary = left and right core edge in every grid row; single
  cladding index.
- **Top/bottom (horizontal) term:** boundary = top and bottom core edge in every column, treated
  **separately** (top sees the top cladding, bottom sees the substrate — different index contrast)
  and summed.

**What is adapted, and what is uncalibrated.** Payne & Lacey solved an idealised 1-D slab
analytically. This code instead takes `|E|²` at the boundary and `P_guided` **directly from the real
2-D mode**. The leading prefactor is physically motivated but **not independently verified against
the papers**, hence the calibration factor. *Trends* (vs width, height, σ, Lc) are meaningful before
calibration; the *absolute scale* is not.

**Calibration.** `C` is fit by least squares so the model reproduces EMode's native value across the
commonly used geometries (h ≤ 400 nm, w ≤ 800 nm — see 5.2), using each point's own logged roughness. Because calibration transfers a *scale*, not a
roughness value, the calibrated model can then be evaluated at roughness values other than the
ones EMode used.

**Wavelength scaling.** The exponent `p` in `α ∝ λ⁻ᵖ` is *not* the textbook 4. For slab
AlN/SiO₂, d = 400 nm, 225→450 nm: `p ≈ 1.9` for Lc = 2 nm, ≈ 2 for Lc ≲ 10 nm, and it collapses
toward 0 or negative for Lc ≳ 30 nm. The factors multiply as:
`σ²` (cancels in ratios) × `k₀⁴/β ~ λ⁻³` × `(n₁²−n₂²)²` (grows toward UV) × `|E_wall|²/∫|E|²`
(falls toward UV at fixed width) × the PSD integral (depends on where the window sits relative to
the knee `1/Lc`). Empirical AlN loss trends are closer to `λ⁻⁴`; the sidewall models do not
reproduce that — an open question that motivated the literature study (see
[section 10](#10-known-limitations-and-open-items)).

### 6.5 The core mask

Both Python models must know where the core is. `build_core_mask_from_geometry` rebuilds it
analytically from `(h, w, sidewall_angle)`: a trapezoid whose width is `w_core` at the **bottom**
and narrows by `h·tan(angle)` per side going up, sitting directly on the substrate at
`y = SUBSTRATE_HEIGHT`. It does **not** read EMode's own permittivity map.

### 6.6 Units

`dB/m` internally; `100 dB/m = 1 dB/cm`. Grid spacing in nm in the files, converted inside the
models. Mode indices are `n_eff` (real part).

## 7. Data files and where they live

**These are gitignored, so they do not travel between machines through `git pull`.**

| File | Contents | Produced by |
|---|---|---|
| `loss_vs_dimensions_results.csv` | One row per attempted point: `h_core, w_core, n_eff, scattering_loss_dB_per_m, scattering_vertical_dB_per_m, scattering_horizontal_dB_per_m, roughness_rms, correlation_length, export_path, status` | the sweep |
| `field_exports/h{H}_w{W}.npz` | `x, y, Ex, Ey, Ez, Sz, core_mask, h_core, w_core, n_eff, wavelength_pump` — **the only input the Python models need** | the sweep |
| `scattering_calibration.json` | `calibration_factor`, `r_squared`, `calibration_factor_horizontal`, `r_squared_horizontal`, `n_core`, `n_clad`, `n_substrate`, `n_points`, `n_points_total`, `h_max`, `w_max`, `results_csv` | `calibrate_scattering.py` |
| `scattering_calibration_all105_2026-12-08.json` | The previous fit on all 105 points (sidewall 0.922, top/bottom 1.302) | a manual copy |
| `field_profile_plots/*.png` | per-point field plots | `verify_mode_profiles.py` |
| `loss_csv_exports/*.csv` | h × w loss matrices in dB/cm | `export_loss_csvs` |

To run the Python-only work on a second machine, copy `loss_vs_dimensions_results.csv`,
`field_exports/` and `scattering_calibration.json` across by hand (or re-run the sweep there). The
CSV's `export_path` column holds relative paths, so keep the folder layout.

## 8. Current state of the data

*Snapshot taken 2026-12-08 on the desktop; re-check before relying on it.*

- **105 successful points**: 7 heights (300, 340, 380, 400, 600, 800, 1000 nm) × 15 widths (300 to
  1000 nm, step 50). 105 `.npz` exports and 105 field plots.
- The CSV also holds **67 `failed` rows** (EMode launch / connection errors — the instability noted
  in [section 11](#11-emode-gotchas)); a re-run retries them, and the final results use the `ok` rows.
- Roughness assumption used throughout: `[2.0, 0.3]` nm, `Lc = [50, 10]` nm.
- Calibration (fit on the **44 common-geometry points**, h ≤ 400 nm and w ≤ 800 nm): sidewall factor
  **0.859** (R² 0.996); top/bottom factor **1.309** (R² 0.975); `n_core = 2.1109`, `n_clad = 1.47`,
  `n_substrate = 1.776`. The earlier all-points fit (0.922 / 1.302) is kept in
  `scattering_calibration_all105_2026-12-08.json`. These change whenever the fit is re-run.
- Example output with the canonical assumptions at h = 340 nm, in dB/cm (scattering / absorption /
  total): w = 300 → 10.7 / 11.2 / 21.9; w = 400 → 5.2 / 8.3 / 13.4; w = 500 → 2.9 / 6.9 / 9.8;
  w = 800 → 0.8 / 5.7 / 6.5. For comparison, measured GL03 post-anneal is about 20 dB/cm and GL04
  as-grown about 25 dB/cm at 450 nm (350 nm wide, TM) — the model sits below both.
- Git history of this folder: three commits — pipeline (2026-09), top/bottom scattering +
  verification + docs, and CSV export + updated assumptions.

## 9. How this is used by `shg_mode_survey`

The SHG survey reuses this folder's physics so the two never disagree:

- `absorption_model.py` and `scattering_model.py` are **imported by the survey** (`survey.py`,
  `geometry.py`, `loss_model.py` and several analysis scripts add `../loss_studies` to `sys.path`).
- `shg_mode_survey/loss_model.py` is a thin layer over `absorption_model.py` that adds a
  volume-scattering term, wavelength exponents, and named presets from the GL04/GL03 cutback review.
  With no options set it reproduces the original survey numbers exactly.
- The survey's pump-band absorption baseline (`survey_config.SETTINGS['pump_absorption_mechanisms']`)
  was switched on 2026-12-08 to the same GL03-matched canonical set as this folder, so the two models
  now agree on absorption and on sidewall roughness (2.0 nm in both; section 10, item 1).
- The survey applies loss to **both** the pump (≈ 450 nm) and the SH (≈ 225 nm); this folder is
  TM00 at 450 nm only.

### 9.x The intrinsic-loss literature study (`literature_study/`, moved here 2026-12-08)

What it is: a literature search for the lowest published propagation loss in AlN, SiN, TiO2, ScAlN,
SiC, AlGaN and TFLN, each converted to a material-intrinsic bound (loss / Γ_core, and the equivalent
extinction coefficient k) and plotted against wavelength, together with our own GL04/GL03 cutback data
and the survey's loss model. Reference PDFs live on the shared drive
(`...\Design & SHG Analysis (Brent)\eMode Modeling\Literature_Material_Loss\<material>\` with
`sources_*.csv`), not in git.

```
literature_study/
├── plot_loss_literature.py     the chart; writes data/literature_loss_points.csv (every plotted point),
│                               data/loss_chart_legend.json, out/loss_overview_literature[_tall].png
├── build_loss_chart_table.py   spreadsheet companion: out/loss_overview_literature.xlsx/.csv (one row per
│                               legend entry, with source, DOI, PDF name, location in the paper)
├── build_literature_report.py  rebuilds out/Literature_Loss_Report.docx from data/report_base_2026-11-06.docx
│                               plus everything added since (needs python-docx -- base Python has it, UVPY_venv does not)
├── plot_scattering_models.py   scattering vs wavelength: EMode vs Payne-Lacey (reads the survey's CSV)
├── PayneLacey_Primer.md  payne_lacey_explorer.ipynb   status of the scattering model; interactive explorer
├── Literature_loss_thread.md   seed note for resuming this thread
├── data/   the study's own inputs/outputs-as-data      out/   charts, spreadsheet, Word report
```

**Dependencies you must know about.** The scripts here still import survey code (`survey_config`,
`build_assumptions_report`, `geometry`) and read survey-owned inputs (`shg_mode_survey/materials/`,
`runs/liu_validation.csv`) via a *temporary* `sys.path`/`chdir` to `../shg_mode_survey` -- the one remaining
place where `loss_studies` reaches into the survey. It goes away with the shared-code package. Pieces that need
EMode, and therefore stay in `shg_mode_survey/`: `gamma_for_literature.py` (Γ for published geometries ->
`materials/literature_gamma.csv`), `compute_scattering_models_vs_lambda.py` / `compute_scattering_reference.py`
(-> `materials/scattering_*.csv`), `validate_survey_loss_vs_liu.py` / `_gl04.py`, `tm10_vs_tm00_loss_cases.py`,
`guided_sh_loss_*.py`.

**Rebuild order:** (EMode side, if inputs changed) `gamma_for_literature.py`, `validate_survey_loss_vs_*.py`
-> `plot_loss_literature.py` -> `build_loss_chart_table.py` -> `build_literature_report.py`.
**Stale:** the chart, spreadsheet and report in `out/` still embed the old sigma = 2.5 nm baseline and the old
presets; regenerate after the loss-case decisions settle. `payne_lacey_explorer.ipynb` defaults to sigma = 2.5.

## 10. Known limitations and open items

1. **Canonical absorption set (decided 2026-12-08): the values "matched to GL03".** They come from
   the "Actual Inputs Used" block of the Drive doc *Loss Model (9-2026, monarch) Summary & Results*
   (written there as `X/4`) and match the November loss deck: dislocations 2 500 dB/m, exp, L = 40 nm;
   C 3 750, exp, 20; Si 2 500, exp, 20; O 5 000, exp, 20; oxidation ingress (sidewall) 5 000, exp,
   20; sidewall contamination (Si) 3 750, **step**, 15; sidewall damage 0, exp, 50. Sidewall roughness
   for this set is σ = 2.0 nm, Lc = 50 nm (top/bottom 0.3 nm, 10 nm). These are now the defaults in
   `plot_loss_vs_dimensions.py` and in notebook Section 8 (which previously had σ = 2.5 nm).
   **`shg_mode_survey/survey_config.py` was switched to the same set, and to σ = 2.0 nm, on 2026-12-08**
   (it previously used an interface-only baseline: 2 000 exp/40, 3 500 step/50, 3 500 step/50, 5 000
   step/50, with no sidewall terms, and σ = 2.5 nm), so both models now share one absorption model and
   one roughness. Re-running the GL04 and Liu validations on the new settings showed the baseline matches
   GL03 post-anneal at 350 nm wide (16.5 vs 20.0 ± 6.4 dB/cm) but predicts far less than GL04 as-grown
   for wide guides (5.3 vs 25.4 dB/cm at 1200 nm), and that the November `gl04_*` loss-model presets no
   longer apply. Note that the sidewall terms in this set are unsupported placeholders yet carry about
   half of the absorption at w = 300 nm (details and risks: `../shg_mode_survey/MANUAL.md`, section 9).
2. **Horizontal (top/bottom) scattering fails per-point for tall, narrow cores.** R² = 0.98 overall,
   but the calibrated model is 2–3× off EMode for `h ≥ 600 nm` at `w ≤ 400 nm`; the sidewall term
   stays within about ±20 % everywhere. Treat "total scatter" for that range with caution. Likely
   cause (unconfirmed): the boundary-intensity simplification breaks down at extreme aspect ratios.
3. **Wavelength trend of scattering is unresolved.** At a fixed ridge with Lc = 50 nm, EMode
   scattering *falls* toward the UV while the Payne-Lacey adaptation *rises* about 1.5×; the
   literature trend is steeper (≈ `λ⁻⁴`). Whether either model is "wrong" is not settled.
4. **Core mask not validated across the sweep.** It was checked visually against EMode's shape/index
   plot for one geometry only.
5. **Calibration is only as good as its inputs.** If `n_core`, `n_clad`, `n_substrate`, roughness
   statistics or wavelength change substantially, re-run the calibration.
6. **Mode-identity check is a proxy.** It uses an E-field energy fraction, not EMode's internal
   `TE_fraction`. Zero points were flagged in the current 105-point sweep.
7. **Absorption placeholders** (see 6.2), and dislocations modelled as absorption although the
   literature treats them as TM-favouring scattering.
8. **No "fresh-run" fingerprint for the sweep.** The checkpoint only invalidates on a roughness
   change. If you change the AlN Sellmeier, sidewall angle, substrate height or solver grid and
   re-run, it will silently keep the old points. Delete or rename `loss_vs_dimensions_results.csv`
   and `field_exports/` to start clean. (The same issue is on the repo-level deferred list for the
   phase-matching pipeline.)

## 11. EMode gotchas

(Full detail: `../phase_matching_pipeline/reference/EMode_Troubleshooting_Log.md`.)

- **Single-seat licence.** "No licenses are available" usually means another machine has a live
  session.
- **EMode.exe is unstable under repeated calls in one process.** The 67 failed rows in the CSV are
  this. The sweep opens a fresh session per point and checkpoints after every point, so a failure
  only costs that point — just re-run.
- **`em.plot(file_name=...)` needs an absolute path**, or it fails with `unexpectected exception`.
- **Raw mode index is not a stable identifier** across geometry. This sweep assumes mode 0 is TM00
  and only warns if `TE_fraction > 0.1`; there is no overlap tracking. Run
  `verify_mode_profiles.py` after every sweep.
- **A notebook open in VS Code holds its own in-memory copy.** If the `.ipynb` is edited on disk
  while open, use *File: Revert File* before running, or the next save overwrites the edit. Do not
  edit the notebook file while it is executing.

## 12. Related documents

- `docs/LossVsDimensions_Model_Guide.docx` — earlier Word guide to this pipeline (Revision 2);
  this manual supersedes it for operation.
- `docs/AlN_Absorption_Literature_Review.docx` — literature support for each absorption mechanism.
- `literature_study/PayneLacey_Primer.md` — short note on the scattering model's status.
- The slide deck **"Loss in AlN Waveguides"** (Google Drive; November 2026) — presentation of the
  loss model, its UV extension, and the literature review.
- `../CLAUDE.md` — repo-level notes and gotchas.
