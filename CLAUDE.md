# eMode_scripts

EMode Photonix (`EMode.exe`) photonics simulation scripts, run via the `emodeconnection` Python
package. Primary work happens across two machines (a laptop and this desktop) that share this repo
via git — `git pull` before starting work, `pip install -r requirements.txt` in the notebook venv if it
changed. **Once per machine/venv, from the repo root: `pip install -e .`** — this installs the shared
`emode_common` package (see below); without it nothing imports. **The notebooks/scripts run in `UVPY_venv`** (`C:\Users\brent\Documents\Python Virtual
Environments\UVPY_venv`), not the base Python (which has no matplotlib).

**Start here when returning to the project without Claude:** each deliverable has a `MANUAL.md` with
a file tree, run commands, theory and open items — `loss_studies/MANUAL.md` and
`shg_mode_survey/MANUAL.md`. `shg_mode_survey/SHG_Survey_Runner.ipynb` is the existing launcher
notebook for surveys; `loss_studies/Loss_vs_Dimensions_Dev.ipynb` (Section 8) is the day-to-day
loss-assumption notebook.

## Repo layout

- `emode_common/` — **shared code package** (installed with `pip install -e .`; created 2026-12-08, replacing the
  `sys.path` hacks): `emode_helpers`, `emode_export`, `absorption_model`, `scattering_model`, `loss_model`,
  `geometry`, `shg_physics`, `baseline` (the ONE canonical loss baseline — GL03-matched absorption set + roughness),
  `plotting`. Import as `from emode_common import geometry as geo`. Self-test: `python -m emode_common.loss_model`.
- `phase_matching_pipeline/` — the active deliverable. `General_PhaseMatching_Pipeline.ipynb` is the
  main notebook (imports `emode_helpers` from the shared `emode_common` package). `reference/` holds prior/ad-hoc
  work kept for context only (not meant to be the active flow): the predecessor
  `PhaseMatching_Table.ipynb`, `EMode_Troubleshooting_Log.md`, `EMode_Function_Reference.md`,
  `TM04_TM40_Summary.md`, raw width/modal-index data CSVs, and a standalone copy of
  `emode_helpers.py` so those notebooks still run if reopened.
- `legacy_scripts/` — everything predating this Claude-assisted work (the original `AlN_2D_*`
  scripts/notebooks etc.). Not maintained, kept for reference only.
- `loss_studies/` (renamed from `loss_vs_dimensions/` 2026-12-08; also holds `literature_study/`, the intrinsic-loss literature search/chart/report, moved from the survey 2026-12-08) — separate deliverable: fundamental-TM00 propagation loss vs. core
  height/width. `sweep_loss_vs_dimensions.py` solves the lossless mode once per (h, w), gets
  native-EMode sidewall scattering loss (`roughness_rms`/`correlation_length` + `em.scattering()`
  — each result row records the roughness/correlation values that produced it, so the
  checkpoint auto-invalidates old points if those constants change), and exports the mode's
  field data (Ex/Ey/Ez/Sz + geometry) for two independent, EMode-free post-processing models
  that never need another EMode call to re-explore assumptions: `absorption_model.py` (arbitrary
  sidewall-/interface-localized non-uniform material-absorption profiles, pure numpy) and
  `scattering_model.py` (a Payne-Lacey-*adapted* sidewall-scattering estimate computed from the
  real exported mode profile rather than Payne & Lacey's idealized 1D-slab formulas — its
  overall absolute scale needs calibrating against the EMode-native value before trusting
  absolute numbers; see its module docstring — `calibrate_scattering.py` fits this
  `calibration_factor` by least-squares against every point in a completed sweep's
  `scattering_vertical_dB_per_m` (the sidewall-only component; `em.scattering()`'s
  `roughness_rms`/`correlation_length` are `[vertical (sidewall), horizontal (top/bottom)]` per
  EMode's docs, and `scattering_sum == scattering_vertical_edges + scattering_horizontal_edges`
  — confirmed live, so comparing the adapted sidewall-only model against the combined total
  would be an apples-to-oranges mismatch), reports a per-point table, and persists the fit to
  `scattering_calibration.json` for reuse). Imports `emode_helpers` from
  `emode_common`. `emode_export.py` (now in `emode_common/`) field-extraction shapes/units are confirmed
  against a live `inspect_emode_outputs.py` run (see its module docstring); only
  `build_core_mask_from_geometry`'s trapezoid convention was cross-checked visually, not against
  EMode's own permittivity export. See `loss_studies/MANUAL.md`.
- `shg_mode_survey/` — deliverable (ridge, rib, loaded, embedded-in-SiN and Cerenkov families all
  built; read `shg_mode_survey/MANUAL.md` first, then `PLAN.md` for the dated history and
  `README.md` for terse commands — incl. the EMode facts found while building it, e.g.
  `'0A'`/`'0S'` symmetry classes, `max_effective_index` as a target):
  per-geometry survey of pump/SH mode pairs for SHG at λ_SH ≈ 215–235 nm — guided phase
  matching (full-tensor overlap, effective areas, NCE, pump+SH loss) plus Cerenkov/leaky
  radiative SH via a driven 2D FDFD solve. Step 1 = existing ridge geometry; Step 2 = geometry
  families (rib/loaded/hybrid, AlScN stacks) + sweeps. Mode labels TMmn = m lateral, n
  vertical nodes.
- `.eph` simulation files are gitignored everywhere in the repo (pattern has no leading slash, so it
  applies at any depth) — keep them out of commits regardless of which folder they land in.

## Loss-model baseline (decided 2026-12-08)

One absorption model is shared by `loss_studies` and the survey: the **canonical set matched to GL03 post-anneal**
(7 mechanisms, in `emode_common/baseline.py`), with **sidewall roughness σ = 1.0 nm** (Lc 50 nm; top/bottom 0.3 nm,
10 nm) in both. **Corrected 2026-12-08:** the first version of this baseline was copied from the Nov deck table
(σ = 2.0, α₀ as X/4), which does NOT reproduce the match; the real parameters came from a screenshot of the code
that produced the Drive "Charts" sheet. Do not take baseline values from the deck or the Drive doc text. The Payne-Lacey
calibration (`loss_studies/scattering_calibration.json`) is fit only on the common geometries
(h ≤ 400, w ≤ 800 nm). Caveats you must not lose: the baseline reproduces GL03 post-anneal straight-guide loss across width
(27.1 / 19.0 / 12.6 vs 27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm; it is a tuned fit) but predicts far less than
GL04 as-grown for wide guides; the "anneal" effect on propagation loss is not separable from the re-polish in the GL03 data (450 nm slope 32.3 -> 20.0; per-device drops don't grow with length; no pre-anneal data at other wavelengths); the three sidewall mechanisms are unsupported placeholders; the
`loss_model.CASES` now holds three refit cases (`asgrown_gl04` / `gl03_best_inhouse` / `best_published_liu`; the old `gl04_*` presets live in `STALE_CASES`); the 100 dB/cm SH loss
was inverted from device output under the old pump loss (re-check pending). Details: `shg_mode_survey/MANUAL.md` section 9.
Survey runs solved at σ = 2.5 nm have different fingerprints and are not comparable with new runs (none has been re-solved at the corrected σ yet).

## Known gotchas (from hard-won troubleshooting — see `phase_matching_pipeline/reference/EMode_Troubleshooting_Log.md` for full detail)

- **EMode license is single-seat.** "No licenses are available" on one machine usually means the
  other machine (laptop vs. desktop) has an active session, not a code bug — check there first.
- **EMode.exe is unstable under sustained/repeated calls in one long-lived process.** Transient
  `PermissionError` / `ValueError("invalid literal for int()...")` during long runs are usually this,
  not a real bug — the pipeline's checkpoint/resume design (see below) exists specifically so a
  transient failure only costs that one point, not the whole run.
- **`em.plot(file_name=...)` fails (`EModeError('unexpectected exception')`) if the path has a
  subdirectory component and isn't absolute.** A bare filename or a fully absolute path both work;
  `subdir/name` (either slash style) doesn't. Always pass an absolute path.
- **Raw mode index is not a stable identifier across geometry or wavelength** — it can shift by 7+
  from a modest width change. Always re-verify by overlap/visual survey, never assume index carries
  over; this is the whole reason the pipeline tracks mode index via `walk_mode_across_points` rather
  than reusing a fixed index across the grid.
- **VS Code's open notebook editor keeps its own in-memory buffer.** External edits to the `.ipynb`
  (including edits made by Claude) don't show up until you focus the tab and run
  `Ctrl+Shift+P` → **File: Revert File** (or close/reopen the tab) — otherwise the next run/save can
  silently clobber the edits back to the pre-edit version.

## Pipeline design notes

`General_PhaseMatching_Pipeline.ipynb` Steps 4-5 checkpoint progress to
`walked_indices_checkpoint.json` / `general_pipeline_results_partial.csv` after every point, and
resume from them automatically on re-run (skipping already-solved/successful points, retrying
failed/saturated ones). Step 5 also records a field plot per matched point in `field_plots/`
(fundamental plots are named `..._fund_TM00.png`, since the fundamental is always TM00 regardless of
the target mode). Step 7 fits `n(WL, h, w)` and `WL_pm(h, w)` surfaces from the results table using
Hermite-style least squares (value + local gradient, since EMode already computes gradients at every
grid point) — `EXCLUDED_POINTS` near the top of Step 7 lets you drop manually-identified bad points
(e.g. mode misidentification, checked via `field_plots/`) from the fits without touching the CSV.

## Deferred / pending work

- **Fresh-run versioning**: the checkpoint/resume system has no concept of "these inputs changed" —
  if you rerun after changing the ellipsometry data (`eq_o`/`eq_e` in cell 1) or non-h/w geometry
  (sidewall angle, window margins, substrate/topclad materials — currently hardcoded defaults inside
  `emode_helpers.setup_waveguide`, not exposed as notebook parameters at all), it will silently resume
  the OLD checkpoint instead of starting fresh. Needs: (1) deciding which geometry params to expose
  as notebook variables, (2) a fingerprint (e.g. hash of `anisotropic_equation` + those params) stored
  in both checkpoint files, compared on load to detect an incompatible prior run.
