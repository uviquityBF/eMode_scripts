# SHG Mode Survey — Plan

Status (2026-10-05): Step 1 and Step 1b implemented for the `ridge` family and trial-run; Step 2's
`loaded` family implemented, geometry-verified, and both its scattering loss (an EMode-version
bug on this machine, fixed by updating to v1.0.4) and bulk SH-absorption loss (TiO2 etc., wired as
a post-solve perturbation after EMode-side approaches proved to be dead ends) are now trustworthy.
First full `loaded` sweep (`loaded_sweep1`, TiO2 strip) ran overnight: much higher lossless NCE
than `ridge`, but loss-limited peak efficiency collapses ~40,000x below `ridge`'s best once real
TiO2 absorption is included -- TiO2 looks like the wrong strip material, not just a materials-data
gap. User review of the field plots then caught a second issue: most of that sweep's top-NCE
crossings (81% of refined, 100% in `loaded_smoke`) turned out to be simulation-window artifacts
(box modes mimicking confined ones), not real. Fixed both where it's reported
(`shg_physics.lateral_edge_ratio`, `summarize_run.py`) and at the source: `sh_scan()` now screens
for this before deciding what to refine, so `refine_top_n`'s budget goes to real candidates.
Re-ran the full sweep with the fix active: **98.2% of all screened crossings across the family
turn out window-limited**, not just the smoke-test geometry's ~99% -- but the corrected headline
NCE is unchanged at 159 %/W/cm^2 (TM00->TM05?, h_s=150/w_s=1000), confirming the fix improves
efficiency/coverage without changing the physics conclusion. `ridge`'s older committed results have
since been re-verified clean against this check (0 window-limited across `trial_grid` +
`wide_window`). A third family, `hybrid` (AlN core embedded in a SiNx shell, adapting Honda et al.
2025's TM00->TM20 mechanism to this project's UV band), is now implemented, geometry-verified, and
surveyed across 52 geometries total (three sweeps, 23546 crossings) -- **but a geometry-construction
bug (`em.shape()`'s default `position` auto-stacks a new shape on top of the last one; `Hybrid.build()`
never set it) meant the AlN core was never actually embedded in the SiNx shell in any of those 52
geometries, just stacked on top of it.** Found and fixed 2026-10-10 (see "Implementation status &
findings", same-day entry). Every `hybrid` number reported before that fix -- all three sweeps'
headlines, the "no TM00->TM20 anywhere" finding, the sub-metric breakdown artifact -- describes a
structure that was never the one intended, not the Honda et al. mechanism. Awaiting direction on
re-running the sweep campaign under the corrected geometry. Builds on `loss_vs_dimensions/` and
borrows from `phase_matching_pipeline/`.

## Goal

For a given waveguide geometry, survey **all** pump-mode / SH-mode combinations that could give
useful SHG with an SH wavelength in a user-set window (default 215–235 nm), and rank them.
Two families of outcome are of interest:

1. **Guided-to-guided phase matching**: e.g. TM00 → TM02/TM20 (hoped to overlap better than the
   current TM00 → TM04/TM40), or a higher pump mode (e.g. TM10) → some SH mode.
2. **Radiative SH (Cerenkov / leaky / slab-coupled)**: SH that leaves the waveguide rather than
   propagating in it ("Mechanism 2" in the Engineered Channel deck, slides 57–69). These are of
   value and must be flagged and quantified, not discarded.

## Conventions

- **TMmn / TEmn: m = lateral nodes, n = vertical nodes.**
- Coordinates as in EMode: x lateral, y vertical, z propagation. AlN c-axis is **y** (the
  anisotropic material is `[n_o, n_e, n_o]`), so d33 couples Ey·Ey → Py.
- Wavelengths: λ_SH in the survey window, λ_pump = 2·λ_SH.

## Project phases

### Step 1 — full per-geometry evaluation, existing ridge geometry only

For one geometry (the current trapezoidal AlN ridge on sapphire, SiO2 top clad):

- **(a) Pump modes.** Lowest N_pump modes (user-set, default 3) at λ_pump. TM by default; TE
  optional (needed for d31/d15 channels, see tensor table). Loss per mode as in
  `loss_vs_dimensions` (EMode-native `em.scattering()` + post-processed absorption), plus
  leakage loss from PML boundaries.
- **(b) SH modes.** N_SH modes (user-set, 5–10+) found by **n_eff window**, not by index:
  solve with `max_effective_index` set just above the pump n_eff so only SH modes that could
  phase-match are returned. Optionally extend the window below the highest cladding/substrate
  index to include **leaky** SH modes (PML on; filter out PML-box spurious modes by
  near-core field fraction).
- **(c) Phase-matching scan.** Sweep λ_SH across the window; track each SH mode step-to-step by
  overlap (reuse the `walk_mode_across_points` idea — raw indices reshuffle). Record a match if
  n_eff,pump(2λ) − Re n_eff,SH(λ) changes sign; refine the crossing. No match → logged as
  "no phase match in window".
- **(d) For every match:** full-tensor nonlinear overlap, effective areas of pump and SH mode,
  normalized conversion efficiency (NCE, %/W/cm²), SH-mode loss, pump loss, L_opt and peak
  achievable efficiency (see "Efficiency with loss"). SH mode labelled after the fact by
  lobe/node counting, with TE/TM fraction.
- **(e) Cerenkov / radiation flag per pump mode** (no extra solves): for **every material
  region** in the stack, check n_region(λ_SH) > n_eff,pump; report the Cerenkov angle
  θ = acos(n_eff,pump / n_region) and whether that region is **semi-infinite/bulk** (true
  radiation, e.g. thick AlN substrate) or a **finite layer** (SH couples into slab modes and
  spreads laterally — still off the waveguide, but extraction is a separate problem).
- **Symmetry pre-filter** (skip, but log as "symmetry-forbidden"): in an x-mirror-symmetric
  structure the SH mode must be x-even (even m), for **every** pump mode and every tensor
  component (pump⊗pump is always in the even class; wurtzite with c ∥ y is x-mirror
  symmetric). Numerical residue (~1e-6) from a symmetric structure is reported as forbidden,
  not as a value. No vertical selection rule (substrate breaks y-symmetry). The rule is
  **only valid for symmetric geometries** — asymmetric ones (offset loading strip, unequal
  sidewalls, tilted c-axis) must disable it.
- **TM-only filter is a setting**: on by default for guided→guided; off for radiative/leaky and
  whenever TE pumps are enabled.
- **Ranking**: by NCE and separately by loss-limited peak efficiency; always also report raw
  overlap and both effective areas.

### Step 1b — Cerenkov radiation module (driven 2D solve)

Pure post-processing of exported pump fields, no EMode calls:

1. Build P_NL(x, y) at 2ω from the pump field (Ex, Ey, Ez) and each region's d-tensor.
2. Solve the **driven** vector wave equation on the cross-section,
   ∇×∇×E − k0²ε(x,y)E = μ0ω²P_NL, with the axial wavevector fixed at k_z = 2β_pump
   (∂z → i·k_z), ε at λ_SH (complex, so SH absorption is included), and stretched-coordinate
   PML on all sides. Sparse FDFD (Yee grid) with scipy.
3. Radiated SH power per unit length = Poynting flux through a contour just inside the PML;
   cross-check with the source work −½ Re ∫ E*·J dA. Output: Cerenkov conversion rate
   κ_C = (dP_SH/dz)/P_pump² [%/W/cm]. Total over length with pump loss:
   P_SH(L) = κ_C·P_p0²·(1 − e^(−2α_p L))/(2α_p) — linear in L, unlike L² for guided.
4. Flux decomposition by direction (into substrate / into top clad / laterally into slab) so
   the bulk-vs-slab distinction is quantitative.
5. **Validation**: analytic Cerenkov SHG from a slab waveguide; then the Engineered Channel
   deck geometries (slides 63–68). Note: if a *guided* SH mode lies at k_z, the driven solve
   resonates — that is the guided phase-matched case and belongs to Step 1, so the module
   should warn when it detects it.

Rationale for driven solve over summing many leaky modes (deck slide 62, ~900 COMSOL modes):
leaky modes don't normalize cleanly and the sum converges slowly; the driven solve computes the
projection onto the whole radiation continuum directly.

### Step 2 — geometry families + sweep wrapper

Wrap Steps 1/1b in a sweep over geometry families. Candidate families:
- rib (partial etch), loaded strip, rib/loaded hybrid (etch depth 0 → loaded, no strip → rib)
- AlN / AlScN / AlN tri-layer on sapphire (deck slides 63–67)
- AlScN ridge on thick AlN, SiO2 top clad (deck slide 68)
Exact parameterization TBD — waiting on colleague's slides.

## Geometry interface (decided now so Step 2 doesn't rewrite Step 1)

- A geometry = `family` name + `params` dict. A family's **builder** function:
  - creates the EMode shapes/materials for a session;
  - returns metadata the physics needs: which regions are χ(2)-active and their d-tensors;
    region masks / boundary definitions for the absorption & scattering models; whether the
    structure is x-mirror-symmetric; bulk vs finite extent of each region (for the Cerenkov flag).
- Step 1 implements one family: `ridge` (current trapezoid: h_core, w_core, sidewall_angle,
  substrate/topclad materials & thicknesses).
- Results rows store `family`, `params` (JSON), and a **fingerprint** = hash of family + params +
  material dispersion strings + d-tensors + solver settings. On resume, rows whose fingerprint
  doesn't match current inputs are treated as not done (closes, for this pipeline, the
  "fresh-run versioning" gap noted in CLAUDE.md).
- Checkpoint/resume as in the existing pipelines: append-per-result CSV + per-mode field exports
  (.npz), so a transient EMode failure costs one point.

## Efficiency with loss

Power-loss coefficients α_p (pump), α_s (SH); phase-matched, undepleted pump:

  P_SH(L) = η_norm · P_p² · L_eff²,  L_eff = e^(−α_s L/2) · (e^(ΔL) − 1)/Δ,  Δ = α_s/2 − α_p

(L_eff → L when lossless.) Report η_norm (NCE), L_opt, and peak η_norm·L_eff,max².

## SH-wavelength loss model

1. **Bulk absorption**: complex index n + ik in EMode at λ_SH → modal absorption returned by
   the solver. Covers TiO2 strips (strongly absorbing — accepted, must enter efficiency), AlN's
   own Urbach tail near its ~6.0–6.1 eV edge, and ScAlN/AlGaN band tails.
2. **Defect/interface absorption**: reuse `absorption_model.py` machinery with UV α0 values
   (see `loss_vs_dimensions/docs/AlN_Absorption_Literature_Review.docx`).
3. **Roughness scattering**: EMode-native `em.scattering()` on the SH mode. The adapted
   Payne–Lacey model (calibrated only for TM00 at 450 nm) is a cross-check only.

## Materials

| Material | Role | Status |
|---|---|---|
| AlN (o/e Sellmeier, as in `loss_vs_dimensions`) | core / χ(2) | have n; k near 215 nm needed |
| Sapphire (Al2O3) | substrate | EMode built-in; cross-check: 1.871 @ 225 nm (deck sheet Sellmeier) |
| SiO2 | top clad | EMode built-in |
| ScAlN (various Sc) | core / strip / χ(2) | n from Bäumler 2019 (digitized in `2025_12_cerenkov` sheet); **k needed** |
| AlGaN | strip | **n, k needed** (user to supply) |
| TiO2 | loading strip | **n, k needed**; absorbs strongly at λ_SH (accepted) |

Caution: Bäumler 17% Sc index rises to ~2.96 at 225 nm vs ~2.52 for AlN — likely near the
absorption edge; k is essential for high-Sc designs even in the Cerenkov case (SH must cross
the core to escape).

## χ(2) tensor (wurtzite, 6mm; c ∥ y)

Nonzero: d33; d31 = d32; d15 = d24. P_y = ε0[d31(Ex²+Ez²) + d33 Ey²], P_x = 2ε0 d15 Ex Ey,
P_z = 2ε0 d15 Ez Ey (contracted-notation with c → y). Kleinman symmetry (d15 = d31) assumed
unless data says otherwise — questionable close to the band edge (λ_SH ≈ 215–235 nm), so
treat d15 as a separate input.

| Material | d33 (pm/V) | d31 (pm/V) | Source |
|---|---|---|---|
| AlN, bulk | 4.3 ± 0.3 (@1030 nm) | d33/(45 ± 5) ≈ 0.1 | Majkić 2017, pssb 201700077 |
| AlN (working value) | 4.7 | ~0.1 | user's current value |
| AlN, sputter film | 5.1 ± 0.4 | 0.07 | Yoshioka 2021 (APL Mater. 9, 101104) |
| ScAlN sputter, 10/20/28/36% Sc | 15.8 / 42.5 / 46.9 / 62.3 | 0.84 / 2.4 / 3.4 / 4.5 | Yoshioka 2021 |
| ScAlN MBE (ref. 22 in Lee), 10/20/30% | 1.3 / 0.0±3.5 / 0.3±1.3 | 0.84 / 1.81 / 2.59 | via Lee 2026 Table I |
| ScAlN MBE on sapphire, 10/15/20/25% | −2.45±1.9 / 5.1±1.9 / −3.1±4.6 / 3.2±1.2 | 1.61 / 3.27 / 4.93 / 1.60 | Lee et al., arXiv 2607.14590 (2026) |

Notes: literature **disagrees** on ScAlN d33 (sputtered: huge enhancement; MBE: none, but large
d31 enhancement). Lee et al. argue simplified analyses may overestimate d33 in high-index films.
Implication for the survey: d-tensors must be per-material inputs, and **TE-pump → TM-SH via
d31** (P_y = d31·Ex²) becomes interesting in ScAlN, where d31 ≈ 5 pm/V ≈ AlN's d33. In pure
AlN, d31 channels are ~(0.1/4.7)² ≈ 5e-4 of d33 — not competitive.

## Implementation notes / risks

- `emode_helpers.setup_waveguide` uses `boundary_condition='TM'` — needs PML (or a settable
  boundary) for TE pumps, leakage loss and leaky SH modes.
- Number of SH modes at 215–235 nm is large; the n_eff window is what keeps (b) tractable.
- Field exports for pump and SH must share a grid (same window/resolution) for the overlap; the
  driven solve needs ε(x, y) at λ_SH from the geometry builder (or EMode's permittivity export).
- Shared code: currently `loss_vs_dimensions` imports `emode_helpers` via a `sys.path` entry to
  `../phase_matching_pipeline/`; this pipeline will do the same for now. Consolidating into a
  `common/` folder is deferred until Step 1 shows which loss/export code is genuinely shared
  (the loss models need generalizing to arbitrary region masks anyway), to avoid touching the
  working notebooks twice.

## Open items

- [x] Geometry parameterization (colleague's slides) — `loaded` family implemented
  (`geometry.Loaded`, John Carlson deck slides 10-15) and mask/EMode-plot conventions verified
  2026-10-04 (see findings below). Other Step 2 families (rib, AlN/AlScN/AlN tri-layer, AlScN
  ridge on AlN) still TBD.
- [ ] k(λ) for AlN near 215 nm, AlGaN. ScAlN done (Bäumler 2019 digitized + damped-Sellmeier fit,
  `materials/fit_baumler_sellmeier.py`) but **not yet wired into any geometry/survey_config** --
  `d_tensors_pm`/material equations still only define AlN. TiO2 done the same way
  (`materials/fit_tio2_sellmeier.py`, Siefke et al. 2016) and **is** fully wired into
  `survey_config_loaded.py` (both n via `strip_eq` and loss via `strip_loss_eq`, see the
  bulk-absorption item below for how the loss actually reaches results).

  **AlN k candidates found 2026-10-04 (research only -- NOT wired in, needs a user decision, see
  "why" below):**
  | source | material quality | k near 215-235 nm | alpha near 225 nm |
  |---|---|---|---|
  | AlN boule/crystal patents (e.g. "Aluminum nitride crystals having low Urbach energy...") | ultra-pure bulk single crystal | ~1-5e-5 (from alpha < 10-30 cm^-1 claims) | ~15-30 cm^-1 |
  | Beliaev et al. 2021, J. Vac. Sci. Technol. A 39, 043408 -- refractiveindex.info `main/AlN/nk/Beliaev1.yml`, CC0, tabulated 211-1690 nm | 303 nm reactive-sputtered film | ~0.045-0.12 | ~25000-45000 cm^-1 |
  | (unverified -- found only as a search-engine summary, not an independently fetched citation) MOCVD epitaxial AlN on sapphire at 233 nm | epitaxial thin film | ~0.005-0.05 | ~2800-28000 cm^-1 |
  | Baumler et al. 2019 (J. Appl. Phys. 126, 045715) -- the same digitized source as `ScAlN_Baumler2019_sellmeier_fits.json`'s 0% Sc fit, i.e. *already in this repo* | thin film (growth method per that paper, not re-verified here) | 0.0058-0.019 (225/215 nm; fit from only 3 raw digitized UV samples -- sparse) | ~1.4-4.8 dB/um (~1.4-4.8e6 dB/m) |

  **2026-10-12**: found while checking an idea of the user's -- this falls *within* the existing
  range, close to the MOCVD-epitaxial estimate, not a new extreme. User also has (b) a repo of the
  team's own measured AlN ellipsometry data, not yet shared/pulled in -- likely the most directly
  relevant source once available, pending the pointer.

  **2026-10-12, later same day: the team's own ellipsometry repo, cloned.** User pointed to
  `github.com/uviquityBF/ellipsometry_data` (cloned to `C:\Users\Uviquity\Documents\GitHub\
  ellipsometry_data`, i.e. a sibling of this repo, not inside it) -- 243 measured positions across
  ~26 sample/wafer folders (sputtered AND epitaxial/MBE growth, spanning roughly a year of runs,
  Jan-Aug 2026 per folder dates), each a real WVASE ellipsometry export with both fitted n(lambda)
  equations (same functional form this project already uses, ready to drop into `core_eq_o`/
  `core_eq_e`) and tabulated raw n/k data (the fitted equations are real-only, for EMode
  compatibility -- k has to come from the raw `*-nk.txt` tables, not the fitted equation string).

  Checked k at 225 nm across all 240 anisotropic positions directly from the raw data (not the
  literature, not a cross-reference -- this project's own measured wafers): **k_e (extraordinary,
  c-axis -- the Ey-aligned, d33-relevant polarization) is ~90x higher than k_o (ordinary) at the
  median** (k_e median 0.078 vs k_o median 0.00087). This matters specifically because d33 couples
  Py = d33 Ey^2 -- Ey is the extraordinary-axis field, so k_e, not k_o, is the physically relevant
  absorption for this project's SHG mechanism, and every result so far has modeled AlN as having
  **neither** (both axes exactly lossless). If k_e is really ~0.08 at 225 nm, that's comparable to
  or larger than SiNx's own measured k there (~0.06-0.14, `fit_sinx_sellmeier.py`) -- i.e. AlN
  itself could already be the dominant SH-band loss source in every family, not just the shell/
  strip materials that have been getting all the attention.

  Sample-to-sample spread is enormous and tracks growth process, same pattern as the literature
  disagreement: `Sputter AlN-sapphire#1` positions reach k_e up to 0.41 (sputtered, highest);
  several MOCVD/MBE-labeled positions sit near zero; one position (`AM190 new model 6.25.26`)
  shows k_e = -0.025, unphysical (a negative absorption), almost certainly fit/measurement noise
  at that specific wavelength rather than a real value -- flagged, not used. **Not resolved**:
  which of the ~26 sample folders is representative of the AlN this project's actual devices will
  use is a growth-process/fab decision outside this repo's own knowledge -- needs the user's call,
  not picked here.

  These span ~4 orders of magnitude in k, entirely driven by material quality/growth method
  (single crystal vs epitaxial vs sputtered/amorphous) -- not a case where one literature value is
  simply "more accurate" than another. Picking wrong would scale pump-band bulk absorption by up
  to 10,000x. This pipeline's existing `pump_absorption_mechanisms` (interface-localized
  dislocation/impurity terms) implicitly assume a relatively clean *bulk* AlN with loss
  concentrated at growth interfaces, which points away from the sputtered/amorphous end -- but
  deciding between single-crystal-like and MOCVD-epitaxial-like values needs to know the actual
  AlN growth process this project's wafers use, which isn't in this repo. Left unresolved rather
  than guessed; the Beliaev dataset is the most concretely verified of the three (real tabulated
  data, CC0, same `fit_tio2_sellmeier.py`-style pipeline would apply) if a conservative
  (upper-bound) estimate is wanted meanwhile.
- [x] **`native_scattering()` NaN for every `loaded`-family mode was an EMode version bug, not a
  code/geometry bug.** This desktop's EMode.exe was v1.0.0.0 (`get_shape()` failed with 'NoneType'
  object is not subscriptable after `em.scattering()` succeeded -- reproduced even for `ridge`/
  `core` via the real `survey.py` code path, so it was never `loaded`-specific, just not noticed
  for `ridge` because that family's committed runs predate this machine / were run on the laptop,
  which already had v1.0.4). Updating this desktop to **v1.0.4 fixed it**: both `ridge`/`core` and
  `loaded`/`strip` scattering confirmed working 2026-10-04. A v1.0.5 is also available
  (emodephotonix.com/downloads) but not yet tried.
- [x] **Bulk-absorption loss (SH-wavelength loss model item 1) is now wired up, as a post-solve
  perturbation, not via EMode re-solve.** EMode-side options were dead ends, confirmed across
  v1.0.0/1.0.4/1.0.5: a complex `refractive_index_equation` crashes `em.FDM()` every time (full
  traceback points at a real defect in EMode's own `numpy_shape_utils.add_scaled`, called from
  `make_tensors` during meshing -- worth reporting to EMode Photonix); `add_material(loss=...)`
  never reaches a plain FDM solve's modal loss at all (confirmed EME-only per EMode's 1.0.5 release
  notes, not a bug for our use case). `shape(loss_dB_per_m=...)` (deprecated in EMode's own
  message) DOES work and is correctly confinement-weighted when read back via `report()` -- but
  feeding it TiO2's large SH-band bulk loss and re-solving was found to corrupt SH-mode
  re-identification at refine time (overlap_shape for a nominally-unchanged crossing dropped from
  0.051 to 0.0036, SH label changed TM165? -> TM183 -- a genuinely different candidate mode got
  matched, not just relabeled). Fixed by computing the loss as a pure first-order-perturbation
  post-solve step instead: `geometry.Loaded.lossy_mask()` (the strip region) +
  `lossy_bulk_loss_dB_per_m()` (the strip material's own bulk alpha(lambda) from `strip_loss_eq`,
  no EMode call at all) and `survey.bulk_absorption_loss()` (confinement Gamma from the
  already-solved lossless mode's own fields, via `shg_physics.power_fraction_in`, times the bulk
  value) -- no re-solve, so mode identification is untouched. Re-ran `loaded_smoke`: every label,
  NCE and overlap_shape now matches the pre-bulk-loss run exactly, confirming the fix.
  `shg_physics.bulk_loss_dB_per_m` (Im(n_eff) -> dB/m) is still unused dead code from the original
  (wrong) approach; keep it for a legitimate future Im(n_eff) source (e.g. PML leakage loss).
- [ ] d15 values (assume Kleinman for now); d-tensor dispersion to 450 → 225 nm.
- [x] Default N_pump, N_SH, λ_SH step, SH n_eff window margins -- set in `survey_config.py`
  (`num_pump_tm=3`, `num_pump_te=2`, `num_sh_modes=30`, `lambda_step=1.0 nm`,
  `sh_window_margin=0.10`) and validated by the `trial_grid`/`wide_window` runs below. **Except**:
  `num_sh_modes=30` is too narrow for the `loaded` family specifically -- every geometry in
  `loaded_sweep1` hit the "SH n_eff window too narrow" warning (21-63 group-steps affected, worst
  for h_s=150), so that family's results may be missing some crossings at the margins (see
  `loaded_sweep1` findings below).
- [ ] **TiO2 is likely the wrong `loaded`-strip material** -- `loaded_sweep1` (first full sweep
  with real TiO2 loss, see findings below) shows it absorbs too strongly at both pump and SH bands
  to be competitive with plain `ridge`, despite much higher lossless NCE. Next experiment: swap the
  strip for a nonlinear, lower-loss material (ScAlN -- Bäumler fit already done, needs
  `strip_chi2`/`d_tensors_pm` wiring and a `strip_eq`/`strip_loss_eq` built the same way as TiO2's)
  instead of (or combined with) iterating on TiO2 geometry parameters.
- [x] **Refine-selection was spending most of its budget on window/box-mode artifacts, not just
  reporting them** -- see "Window/box-mode artifacts" / "Screen-time window/box-mode filtering"
  findings below. User chose screen-time filtering (option 2) over widening the window (option 1).
  `sh_scan()` now computes `lateral_edge_ratio` at screening time (full resolution, same field
  `eta_screen` uses -- no fidelity gap to validate) and `run_geometry()` skips window-limited
  crossings when filling `refine_top_n`. Re-ran `loaded_smoke` clean: only 4 of 317 screened
  crossings were even eligible for refinement. `loaded_sweep1`'s full 8-geometry sweep still needs
  re-running with this active -- its "159 %/W/cm^2 real best" is from report-time filtering only,
  not yet benefiting from the better-targeted refine budget. **Done**: re-ran, headline unchanged
  (159 %/W/cm^2, same crossing, independently re-solved) -- see "`loaded_sweep1` re-run" finding.
  Across the whole family, 98.2% of screened crossings turn out window-limited, not just the
  smoke-test geometry's ~99%.
- [x] **`trial_grid` verified clean against the window/box-mode check** -- see "`ridge` family
  verified clean" finding below. Local `exports/` turned out to be gone (laptop-only, gitignored),
  so this needed a fresh re-run rather than `reprocess_run.py`; 0 of 1109 newly-verified crossings
  were window-limited. `ridge`'s committed "best" numbers need no correction.
- [x] **`wide_window` re-verified, also fully clean** -- 2 geometries, 36 min, 0 window-limited
  out of 123 newly-verified crossings (0 at screening, 0 refined). Both `ridge`-family runs now
  confirmed; the "ridge doesn't produce this artifact" explanation in the `trial_grid` finding
  holds across both.
- [ ] **New `hybrid` (AlN/SiNx) geometry family needs its em.plot(component='Index') geometry
  check and smoke survey** -- `geometry.Hybrid` is written and unit-tested (masks tile correctly,
  core embeds in shell, invalid dimensions rejected) but the actual EMode build (shape `priority`
  for the AlN-over-SiNx overlap, the rectangular-shell convention) is unverified, same status
  `loaded.Loaded` started at. `survey_config_hybrid_smoke.py` is ready to run once EMode is free.
  Goal: re-attempt TM00->TM20 phase matching (per Honda et al. 2025, adapted to this project's UV
  band) where plain `ridge` found none in 215-235 nm.

## References

- Engineered Channel concept deck (B. Fisher, 2025), slides 57–69 (Mechanism 2, leaky modes,
  Cerenkov): https://drive.google.com/open?id=13qvuAlLau_AkQfryeLN-KplnEaCyg8omGNrym3DXIMQ
- `2025_12_cerenkov` sheet (COMSOL mode indices for AlN/ScAlN/AlN on sapphire; Bäumler AlScN
  indices; sapphire Sellmeier):
  https://drive.google.com/open?id=1jQ602CaZzPCRrRnDJQgsaBiBmuDJc-GB9webnkYphxE
- Bäumler et al., J. Appl. Phys. 126, 045715 (2019) — AlScN optical constants, x ≤ 0.41.
- Majkić et al., Phys. Status Solidi B (2017), 201700077 — bulk AlN d33, d31.
- Yoshioka et al., APL Materials 9, 101104 (2021) — sputtered AlScN d33/d31 vs Sc.
- Lee et al., arXiv:2607.14590 (2026) — MBE AlScN on sapphire d31/d33 vs Sc.

## Implementation status & findings (2026-10-03)

Code: `survey.py` (Step 1 driver), `shg_physics.py` (figures of merit), `geometry.py` (family
interface, `ridge`, later `loaded`), `cerenkov_fdfd.py` + `cerenkov_run.py` (Step 1b),
`summarize_run.py`, `plot_crossing.py`, `plot_geometry.py`; tests `test_shg_physics.py`,
`test_cerenkov_fdfd.py`, `test_geometry.py`, `test_plot_crossing.py`. How to run: README.md,
`SHG_Survey_Runner.ipynb`, or the Field Guide artifact (theory + architecture + operating guide
in one place — ask Claude for the link).

EMode facts established while building it (EMode 1.0.4):
- `boundary_condition='0A'` (antisymmetric Ex on the west wall) returns exactly the x-even
  class (Ey even: TM00, TM01, TM20, TE10...); `'0S'` the x-odd class (TM10, TE00...). Fields come
  back on the FULL window (already unfolded). The old pipeline's `'TM'` setting therefore only
  ever saw one class. The SH scan uses `'0A'` only = the selection rule, for free.
- `max_effective_index` is a *target*: FDM returns the `num_modes` modes nearest it.
- Mode normalization: integral of Sz = 1 (nm^2 units) with Sz = Re(E x H*) (no 1/2). E [V/m] and
  H [A/m] are mutually SI-consistent; the survey renormalizes to 0.5 Re int(E x H*) = 1 W.
- No permittivity export via `get_fields` (only E/H/S). chi(2) / absorption masks come from the
  geometry builder.
- PML combined with a symmetry boundary crashed EMode's FDM (internal broadcast error) — leaky
  SH modes in EMode are therefore not used; radiation is handled by the driven FDFD instead.
- `em.scattering(shape, mode_list=[i])` keeps the native scattering call to ~a few s.
- Profile labels must not contain '.'.

Physics/validation:
- NCE formula reproduces the textbook plane-wave limit exactly; symmetry-forbidden pairs come
  out at ~1e-16 relative. FDFD radiation matches analytic line-source results to <1% for
  Ex/Ey/Ez sources; flux = source work to 0.1%.
- h=350/w=400 ridge: TM00 -> TM04 at 228.8 nm, NCE 6.2 %/W/cm², EMode linear overlap 0.0086
  (old pipeline: ~0.0095 at nearby widths), shape overlap 0.014, L_opt 3.2 mm, peak 0.08 %/W.
- SH "modes" below the max cladding index at lambda_SH are box modes of the metal-walled window
  (radiation continuum), not guided — excluded from guided matching (they belong to Step 1b).
- Cerenkov from a high-index AlN ridge core into sapphire is strongly suppressed even when
  allowed by the index condition: inside the core the SH transverse wavelength (~130 nm) is far
  shorter than the source size, so emission cancels (kappa ~1e-5 %/W/cm in a test). Efficient
  Cerenkov needs the nonlinear layer embedded in a cladding whose SH index is close to n_eff,pump
  (the deck's AlN/AlScN/AlN designs) — a Step 2 geometry.

### Trial grid results (ridge, h = 300/350/400, w = 300–800, run `trial_grid`, 2026-10-03)

- 18 geometries in 91 min (~5 min each), 0 failures; 1109 guided crossings, 140 refined.
  Pump-export pass 16 min; Cerenkov pass ~40 s per pump.
- Best loss-limited: TM00 -> TM04, h=350, w=500 (227.9 nm): NCE 4.8 %/W/cm², L_opt 4.3 mm,
  peak 0.11 %/W; TM00 -> TM04/TM64 at h=350 holds ~0.08–0.11 %/W for w = 400–700.
  At h=400 the best partner becomes TM01 pump -> TM06 SH.
- Highest lossless NCE: TM10 -> TM60 (h=350, w=400) 14.9 %/W/cm² — but its SH mode scatters
  ~1100 dB/cm (EMode-native, 2.5 nm sidewall rms), so its loss-limited peak is ~100x lower.
  All shape overlaps are ~0.01–0.025.
- **No TM02/TM20 SH partner phase-matches anywhere in 215–235 nm.** Wide-window run
  (`wide_window`, 215–275 nm, h=300/350, w=500): lowest-order TM00 partners are TM22
  (254–263 nm) and TM40 (263–267 nm); TM02/TM20 lie beyond 275 nm. AlN's index dispersion
  450 -> 225 nm is too large for a low-order SH mode to match the pump in a plain ridge;
  bringing TM02 into the window needs dispersion engineering (Step 2 geometries / materials).
- Cerenkov (Step 1b) for all 19 index-allowed pumps: kappa_C <= 0.0019 %/W/cm (best: TM01,
  h=350 w=300, 14 deg into sapphire); energy balance within 0.3% everywhere. Negligible vs the
  guided match, as expected from the core-cancellation argument above.
- Mode labels: node counting now uses the power-weighted most common count per row/column
  and marks hybrids with '?'; `relabel_run.py` re-labels refined rows from their exports.

### Loaded-family smoke test (2026-10-04)

Ran the PLAN's open item 1 (geometry parameterization check) end-to-end for `geometry.Loaded`
(strip_eq AlN film + TiO2 strip, John Carlson deck slides 10-15). Geometry/mask conventions
verified correct (partial-etch rib width and outside-slab thickness, `strip_offset` sign -- strip
at +300 nm gave a mode x-centroid at +299.9 nm -- all matched EMode's own index plot pixel-for-pixel,
`runs/geometry_check/`). The pipeline itself runs cleanly: `loaded_smoke` found 5 pump modes, 317
guided crossings, 8 refined (best TM00->TM165? at 225.4 nm, NCE 33.4 %/W/cm^2). No bugs in
`geometry.Loaded`'s masks/build.

But two independent loss gaps mean none of that run's loss numbers (scattering or absorption) can
be trusted yet -- see the three new "Open items" entries above for detail:

1. EMode's built-in `TiO2` has k=0 everywhere (checked via `em.refractive_index`) -- fixed with a
   damped-Sellmeier fit to Siefke et al. 2016 ALD TiO2 data (`materials/fit_tio2_sellmeier.py`,
   `materials/TiO2_Siefke2016_sellmeier_fit.json`; SH-band n,k good to 1-3%, pump-band k has a
   small ~1-3e4 dB/cm residual-tail artifact, documented in the JSON). But EMode's FDM solver
   cannot actually consume a complex (lossy) `refractive_index_equation` -- it crashes
   unconditionally (`Cannot cast ufunc 'add' output from dtype('complex128') to dtype('float64')`),
   confirmed independent of boundary condition, masking, or which shape. `survey_config_loaded.py`
   currently uses the fit's real-only equation (correct n, no loss) so the smoke test can run.
2. `native_scattering()` (roughness loss) returns NaN for every `loaded`-family shape, silently
   treated as zero loss downstream -- see the matching "Open items" entry.

The one bulk-loss mechanism confirmed to actually work in this EMode build is the deprecated
`shape(loss_dB_per_m=...)` parameter (verified: a 300 nm-wide lossy strip with bulk loss=1e6 dB/m
reports a correctly confinement-weighted ~9.4e5 dB/m modal loss via `em.report()`; a 0-loss
control reports exactly 0). `add_material(loss=...)`, the documented non-deprecated replacement,
was verified to NOT reach the modal loss report at all (`report()` showed 0.000 dB/m regardless of
the material's `loss` value). Wiring real SH-band TiO2 absorption into the survey therefore means
computing bulk alpha(lambda) in Python from the n,k fit and re-setting it via the deprecated
shape-level call at every solve wavelength -- not yet implemented.

### EMode version gap resolved the scattering NaN (2026-10-04, later same day)

This desktop's EMode.exe was v1.0.0.0 while the laptop (which built this whole codebase and
produced `trial_grid`) was on v1.0.4 -- the two machines' EMode installs had silently diverged;
nothing in the repo/CLAUDE.md tracks or syncs the EMode.exe version itself (only the git repo and
`requirements.txt`-managed Python packages). Re-tested all three EMode-API findings above after
updating this desktop to v1.0.4:

- `get_shape()` after `em.scattering()`: **fixed**. Re-ran `loaded_smoke` fresh with no code
  changes -- scattering now populates for every pump and SH mode, matching `ridge`'s long-working
  behavior. The "possibly related to etch_depth == height" theory above was a red herring; it was
  never geometry-specific, just unnoticed on `ridge` because this machine hadn't run that family
  since the version gap opened. The committed `loaded_smoke` run now reflects this: best match
  TM00->TM165? @ 225.4 nm, NCE 33.4 %/W/cm^2 unchanged (lossless), but loss-limited peak efficiency
  corrected from a bogus 47.4 %/W (artifact of scattering silently reading as zero, L_opt pinned at
  the 200 mm cap) down to a physically sane 6.3 %/W/cm^2 at L_opt = 12.1 mm.
- Complex `refractive_index_equation` crashing `em.FDM()`: **still broken on v1.0.4**, now with a
  full traceback confirming a genuine EMode-side bug (see Open items). A v1.0.5 exists; not tried.
- `add_material(loss=...)`: **still broken on v1.0.4**, loss never reaches `report()`.

Net: the loaded-family pipeline's roughness-scattering loss is now trustworthy without any code
change. Bulk SH-absorption loss (TiO2 etc.) still needs the `shape(loss_dB_per_m=...)` workaround
described above, independent of EMode version.

### Bulk SH-absorption wired up, and EMode 1.0.5 checked (2026-10-04, later same day)

Updated this desktop to EMode v1.0.5: did NOT fix the complex-equation `em.FDM()` crash (identical
error, traceback now at a shifted line number confirming the surrounding code did change) or
`add_material(loss=...)` (still 0.000 in `report()`). Checked EMode's 1.0.5 release notes directly:
the material-loss fix that version shipped was scoped to **EME** ("a lossy material amplified the
mode in EME... now has an effective index with a negative imaginary part") -- not FDM. Re-verified
`n_eff_tilde` directly (not just `report()`) stays exactly `0j` for `add_material(loss=...)`
regardless of the loss magnitude (tried up to 1e8 dB/m): the material `loss` parameter is an
EME-only mechanism, not a bug we were hitting for FDM mode-solving.

So `shape(loss_dB_per_m=...)` + re-solve was the only remaining option -- tried it first (geometry
builders setting bulk alpha(lambda) on the lossy shape via `shape()`, re-solving, reading
`report()`'s "Loss (dB/m)" column). It technically worked (correct confinement-weighted values,
confirmed against a toy single-slab structure), but re-running `loaded_smoke` with it showed the
refined crossings had DRIFTED from the pre-bulk-loss run: the ~225.38 nm TM00 crossing's SH label
changed TM165? -> TM183 and its `overlap_shape` dropped 0.051 -> 0.0036, even though nothing about
the crossing's identity should have changed. Root cause: TiO2's SH-band bulk loss is enormous
(alpha ~3.4e8 dB/m, 215-235 nm) -- large enough that re-solving with it set perturbs the solver's
eigenvalue search enough to return a different candidate mode set than the lossless screening
pass, so the argmax-similarity match locks onto a different physical mode. Switched to a pure
post-solve perturbation instead (no EMode re-solve): `geometry.Loaded.lossy_mask()` returns the
strip region, `lossy_bulk_loss_dB_per_m()` computes the material's own bulk alpha(lambda) in
Python from `strip_loss_eq` (no EMode call), and `survey.bulk_absorption_loss()` multiplies by
Gamma = the already-solved lossless mode's own power fraction in that mask
(`shg_physics.power_fraction_in`). Re-ran `loaded_smoke` again: every refined crossing's label,
NCE and overlap_shape now match the original pre-bulk-loss run exactly (mode ID is untouched,
since nothing is re-solved), while `sh_absorption_dB_per_m` / `pump_absorption_dB_per_m` are now
real, nonzero, physically-scaled values (e.g. the best crossing, TM00->TM165? at 225.38 nm, now
carries ~2.6e7 dB/m of SH-band bulk absorption -- about 7.7% modal confinement in the TiO2 strip
times TiO2's bulk value).

Finding (not a bug -- this is what including real TiO2 absorption for the first time reveals):
with TiO2's actual SH-band k, **any crossing whose SH mode has more than a percent or so of its
power in the strip is efficiency-killed** -- `L_opt` pins at the 1 um floor of
`loss_limited_length`'s search grid for several of the smoke run's best-NCE crossings, meaning the
true optimum is shorter still. A `loaded` design wanting usable SHG efficiency likely needs the
*phase-matched* SH mode's field kept largely out of the strip (using the strip mainly to perturb
dispersion for phase matching, not as part of the SH mode's core), which is a real geometry-design
constraint for Step 2, not just a materials-data gap.

### First full `loaded` sweep with real TiO2 loss (`loaded_sweep1`, 2026-10-04/05 overnight)

**Correction (2026-10-05, see the "Window/box-mode artifacts" entry below): the NCE=293 %/W/cm^2
"best crossing" cited in this section is a simulation-window artifact, not a real mode** -- the
real best is TM00->TM05? at 159 %/W/cm^2 (h_s=150/w_s=1000). The peak-efficiency numbers below are
only mildly affected (the peak-efficiency #1 row survives the filter essentially unchanged) --
it's specifically the NCE ranking and the "which crossing is best" headline that were wrong. Left
as originally written below for the history; `runs/loaded_sweep1/summary/` now reflects the
corrected numbers.

Ran the 8-geometry sweep in `survey_config_loaded.py` (unetched AlN film, TiO2 strip; t_film in
{354, 600}, h_s in {70, 150}, w_s in {500, 1000} nm) with the bulk-loss wiring above. 0 failures,
80 min total, 2399 guided crossings (64 refined, 8 per geometry). `summarize_run.py` updated to
surface `pump_absorption_dB_per_m` / `sh_absorption_dB_per_m` in the peak-efficiency table (it was
still saying "no UV absorption data yet" and hiding exactly the numbers that now explain the
results) and to describe scattering/absorption generically instead of hardcoding "native
scattering + interface absorption" for pump / "native scattering only" for SH.

- **Lossless NCE is dramatically higher than the ridge family**: 0.0005-293 %/W/cm^2 across all
  refined crossings, vs. ridge's best of ~15 %/W/cm^2 (`trial_grid`). The h_s=150 nm geometries in
  particular reach NCE > 100 %/W/cm^2 repeatedly (TM00->TM123? at h_s=150/w_s=500 hits 293
  %/W/cm^2) -- the strip genuinely does pull in strongly-overlapping, low-order-ish SH modes the
  way the design intends. **[corrected below: TM00->TM123? is a window artifact; the real ceiling
  from this sweep is ~159 %/W/cm^2, still dramatically above ridge]**
- **But loss-limited peak efficiency collapses once real TiO2 absorption is included**: 2.9e-11 to
  2.8e-6 %/W across all 64 refined crossings -- the best case in the whole sweep (TM10->TM26 at
  234.9 nm, t=600/h_s=150/w_s=500, NCE 43.6 %/W/cm^2) is ~40,000x worse than ridge's best committed
  peak efficiency (0.11 %/W, `trial_grid` TM00->TM04 h=350/w=500). `L_opt` pins at the 1 um grid
  floor for nearly every top-NCE row. Root cause confirmed in the data: it's not just SH-band loss
  (expected) -- **pump-band TiO2 absorption is also substantial** (confinement-weighted
  pump_absorption_dB_per_m commonly 1e5-1.7e6 dB/m across the sweep's best-NCE rows), because the
  fitted pump-band bulk value itself is ~1.5-2.9e6 dB/m (not negligible merely because k is "small"
  relative to the SH band -- 0.01-0.03 is still ~100x the existing AlN growth-interface absorption
  mechanisms already in `pump_absorption_mechanisms`), and a loaded design's pump mode has real
  confinement in the strip by construction.
- **Conclusion: TiO2 is likely the wrong strip material for this design**, not merely "needs real
  loss data" -- with real data in hand, it absorbs too strongly at BOTH bands to be competitive
  with the plain `ridge` family, let alone better. The natural next experiment is swapping the
  strip for a nonlinear, lower-loss material that can also contribute d33/d31 (ScAlN's Bäumler fit
  is already done, `materials/fit_baumler_sellmeier.py` -- just needs `strip_chi2` wired to a
  ScAlN entry in `d_tensors_pm` and a `strip_eq`/`strip_loss_eq` built the same way as TiO2's); see
  PLAN.md's chi2 tensor section on TE-pump -> TM-SH via d31 becoming competitive in ScAlN.
- **Caveat on completeness**: every one of the 8 geometries hit the "SH n_eff window too narrow"
  warning (21-63 group-steps affected, worst for h_s=150 cases) -- `num_sh_modes=30` may be
  undercounting the true crossing set for this family, especially the higher-NCE h_s=150
  geometries. Re-running with a larger `num_sh_modes` would be worth it before treating "293
  %/W/cm^2 is the best NCE in this family" as final. (Moot for that specific number now --
  see below -- but the undercounting concern itself stands.)

### Window/box-mode artifacts in `loaded`-family results (2026-10-05)

User review of `loaded_sweep1`'s field plots caught it: several high-NCE refined crossings (the
reported #1, TM00->TM123? at 293 %/W/cm^2, among them) showed a SH field with a regular, roughly
uniform-amplitude lattice of lobes spanning the *entire* simulation window at constant spacing,
not decaying toward the walls -- a real local field enhancement near the strip riding on top of
an undecayed background, rather than a genuinely bound mode. Confirmed by contrast against a
clean case (TM00->TM05, NCE 154, smooth envelope decaying to ~0 well inside the window) -- see
`runs/loaded_sweep1/plots/`.

Root cause: `sh_scan()`'s window has reflecting (non-PML) walls for the guided-mode search (PML
is reserved for the driven Cerenkov solve, see "Implementation notes/risks"). In addition to real
bound modes, this quantizes a quasi-continuum of **box modes** of the surrounding cladding/
substrate -- states that exist only because the hard walls force a standing wave, not because
anything in the actual (physically much wider, or infinite) device would confine them there. Nowhere
in the pipeline previously checked for this; NCE and overlap_shape are computed from the field as
given and don't care whether that field is physically confined or an artifact of the box.

Fix: `shg_physics.lateral_edge_ratio(f, x)` -- the lateral intensity profile's value at the
window's outermost ~2.5%, relative to its own peak. Near 0 for a real bound mode (quasi-exponential
decay before reaching the wall); stays well above 0 for a box mode (undecaying oscillation all the
way out). Validated against the sweep's own data: a clean cluster (TM03/04/05 family) sits at
0.0005-0.016, a contaminated cluster at 0.04-0.83, with the visually-confirmed TM123? case (0.038)
right at that boundary. Computed per refined crossing (needs the full field export, so **not
decidable for screened-only crossings**) and stored as `sh_edge_ratio` / `pump_edge_ratio` (pump
is uniformly clean, ~1e-6 to 1e-14, across every crossing checked -- expected, since pump
candidates are the lowest-order real modes by construction, not a broad SH-style index-targeted
search). `survey.refine_crossing()` now computes both for every future run;
`reprocess_run.py` backfills them into existing runs from already-saved exports (no EMode needed)
-- ran for `loaded_smoke` and `loaded_sweep1`.

`summarize_run.py` now excludes refined crossings with `sh_edge_ratio` > `MAX_SH_EDGE_RATIO`
(0.02, tunable at the top of the file) from every ranking table, and states the exclusion count
plus how many screened-only crossings in that run couldn't be checked. Corrected headline numbers:
`loaded_sweep1`'s real best NCE is **159 %/W/cm^2** (TM00->TM05? at h_s=150/w_s=1000), not 293;
peak efficiency's #1 row is unaffected (TM00->TM05, 8.5e-7 %/W/cm^2, already physically clean).

**Bigger finding: refinement is spending most of its budget on these artifacts, not just reporting
them.** `refine_top_n` picks the top-N crossings *by screened NCE* for full refinement -- exactly
the number box modes inflate. Of `loaded_sweep1`'s 64 refined crossings, **52 (81%) turned out to
be window-limited**; for `loaded_smoke` specifically, **all 8 of 8** were -- that single-geometry
smoke run currently has zero verified-real refined crossings, only an unverified screened one
(NCE 0.68) as the best trustworthy entry. This means real candidates are plausibly being crowded
out of the refine budget entirely, not just outranked in the final report. Two non-exclusive
fixes, not yet implemented, needing a decision on which to pursue first:
1. **Widen the simulation window.** Box modes are an artifact of a finite box; a wider window
   pushes the spurious quasi-continuum's index spacing tighter and reduces how often one
   coincidentally sits right at a pump's crossing index with a locally-enhanced overlap. Simplest,
   but costs more per solve (bigger mesh) and doesn't eliminate the issue, just thins it out.
2. **Screen-time filtering.** `lateral_edge_ratio` only needs a field + its x grid -- in principle
   computable on `sh_scan()`'s already-in-memory downsampled (`small()`) tracking fields, before
   deciding what to refine, so `refine_top_n` could skip (or deprioritize) obviously box-mode
   candidates and spend the budget on real ones instead. Not yet tried; `small()` only keeps
   `Ex`/`Ey` (drops `Ez`) at half resolution, so the ratio would need validating at that reduced
   fidelity before trusting it to drive selection.

`cerenkov_run.py loaded_sweep1 --all` (all 40 pumps across the 8 geometries -- notably slower per
pump than ridge's ~40s, 4-7 min each here, worth a look if this module gets used routinely for
`loaded`): confirms the ridge family's conclusion holds here too -- kappa_C tops out at ~0.078
%/W/cm (TM10, t=600/h_s=150/w_s=1000), negligible next to the guided channel. 35/40 rows have
energy balance within ~3% of 1; the 5 that don't all have |kappa_C| <~1e-5 %/W/cm (near the
solver's noise floor at that signal size, same as the energy-balance caveat already noted for
ridge) -- not a new issue, just the existing caveat showing up for real on this family's first run
through Step 1b.

### Screen-time window/box-mode filtering (2026-10-05, same day, user chose option 2 of the two
candidate fixes above)

`Es`, the field `sh_scan()` already holds for a crossing at screening time, turns out to be the
*full-resolution* solve (Ex/Ey/Ez on the actual simulation grid, same field `eta_screen` itself is
computed from) -- not the downsampled Ex/Ey-only `small()` field used for step-to-step tracking,
which the previous entry's option 2 worried would need a fidelity check first. So
`shg_physics.lateral_edge_ratio(Es, x)` is computed directly, no proxy, no validation gap:
`sh_scan()` now stores it per crossing (`edge_ratio_screen`), and `run_geometry()`'s refine
selection skips any crossing above `cfg['max_sh_edge_ratio']` (0.02, new `SETTINGS` key --
deliberately part of the fingerprint, since it changes which crossings get refined) when filling
`refine_top_n`, rather than spending the budget confirming what screening already knows.
`screened_row()` now also carries `sh_edge_ratio_screen`, so **every** crossing -- not just
refined ones -- gets a verdict; `summarize_run.py` updated to use it as a fallback wherever the
full `sh_edge_ratio` isn't available (refined rows still prefer that one).

Re-ran `loaded_smoke` clean: of 317 screened crossings, only **4 were eligible** for refinement at
all (edge_ratio_screen <= 0.02) -- confirming the earlier finding that ~99% of this specific
geometry's crossings are window artifacts, not an 81%-vs-100% difference between two runs. Only 1
of those 4 got refined (the rest fell below `refine_min_nce_pct`); its screen-time and full-refine
edge ratios agree to within ~1% (0.00643 vs 0.00635), validating that the screening-stage check is
exactly as reliable as the refined one, as expected since it's the same-resolution field. That one
verified-real crossing (TM20->TM04 @ 230.99 nm) has NCE only 0.045 %/W/cm^2 -- this specific
geometry (h_s=70/w_s=500) genuinely doesn't support a good phase match once artifacts are removed;
the sweep's better geometries (h_s=150, w_s=1000) are where the real ~150 %/W/cm^2 result lives.

**Second bug found and fixed while implementing this**: `CROSS_FIELDS` (the fixed column list
`append_rows()`'s `csv.DictWriter(..., extrasaction='ignore')` uses) was never updated when
`pump_edge_ratio`/`sh_edge_ratio` were added for the post-solve-perturbation loss work, and
`sh_edge_ratio_screen` was never added either -- both silently dropped from newly-appended rows.
Worse, `append_rows()` itself had a latent bug: when it detects an older file's header needs new
columns, it rewrites the header to the union but was still *appending* new rows with the
narrower original fieldnames list, so new rows ended up with fewer CSV cells than the (correctly
upgraded) header -- not content-misaligned (pandas pads short rows at the end with NaN), but the
new fields' real data was gone for exactly the rows that should have had it. Fixed both: added the
three field names to `CROSS_FIELDS`, and `append_rows()` now uses the same unioned fieldname list
for the upgrade pass and the append pass. Added `test_survey.py` to cover the append_rows fix
directly (a synthetic two-write scenario exercising the exact bug). `loaded_smoke`'s crossings.csv
had already been corrupted this way by the first (pre-fix) re-run attempt -- deleted and re-run
clean rather than patched.

Not yet done: re-running `loaded_sweep1`'s full 8-geometry sweep with this fix active, to get a
properly-filtered-at-the-source "real best NCE" for the whole family (today's 159 %/W/cm^2 number
is from the report-time filter only -- still correct, just not benefiting from the better-targeted
refine budget this unlocks).

### `loaded_sweep1` re-run with screen-time filtering active (2026-10-05, same day)

Re-ran the full 8-geometry sweep (old fingerprints kept alongside, per the usual checkpoint
convention -- `summarize_run.py` now reports "16 geometries", 8 old + 8 new). 75 min, 0 failures.
Across the new run's 2399 screened crossings, only **44 (1.8%) were eligible for refinement**
(2355, 98.2%, window-limited at screening) -- generalizing the single-geometry smoke-test finding
(~99% artifacts) to the whole family, not an outlier. 32 of the 44 eligible ones got refined
(fewer than the old run's 64, since several geometries simply don't have 8 eligible candidates --
budget no longer being forced to fill).

**Headline NCE is unchanged: 159 %/W/cm^2 (TM00->TM05?, h_s=150/w_s=1000)** -- reassuring
cross-check that the earlier report-time-only filter had already found the correct answer; this
run's value is the same crossing, re-solved independently, confirming the fix improves efficiency
and verification coverage without changing the physics conclusion. TiO2-strip-as-wrong-material
conclusion stands unchanged.

**Open follow-up, not yet done**: the `ridge` family's committed results (`trial_grid`,
`wide_window`) predate this entire window/box-mode check and have never been verified against it
-- worth a pass before trusting their "best" rows at face value, the same way `loaded`'s needed
correcting. Likely lower risk there (ridge's window is sized differently and its best crossings
were lower-order, less suspicious node counts) but not actually checked.

### `ridge` family verified clean: `trial_grid` re-run (2026-10-05, same day)

`ridge`'s local `exports/`/`traces/` turned out to be gone -- only ever existed on the laptop
(gitignored, never committed), so `reprocess_run.py` couldn't backfill from local files the way it
did for `loaded`. Re-ran `trial_grid` fresh instead (same `max_sh_edge_ratio` fingerprint-change
mechanism as `loaded_sweep1`'s re-run triggers this automatically). 18 geometries, 131 min, 0
failures, old fingerprints kept alongside (36 geometries total now).

**Zero window-limited crossings, out of 1109 newly-verified** (0 at screening time, 0 at full
refine resolution) -- not even the oddest-looking result: the final geometry's best crossing
(TM20->TM120 @ 221.38 nm) has `sh_edge_ratio` ~3e-11, about as clean as a mode gets, despite the
suspiciously-high-sounding label. `ridge`'s committed "best" numbers across both `trial_grid` and
(by the same reasoning, though not independently re-run) `wide_window` need no correction. This is
a real structural difference from `loaded`, not a coincidence worth re-litigating every time: the
plain ridge is a simple, strongly-guiding core directly on the substrate with nothing to create a
shallow, weakly-confining background region for a box mode to hide near -- `loaded`'s unetched AlN
film (and now `hybrid`'s SiNx shell) both have exactly that kind of shallow surrounding region,
which is where every `loaded`-family window artifact was found living.

`wide_window` (2 geometries, wider 215-275 nm SH scan) re-run the same way: also fully clean, 0 of
123 newly-verified crossings window-limited. Both `ridge`-family runs are now confirmed; "ridge
doesn't produce this artifact" isn't a one-run coincidence.

### New `hybrid` (AlN/SiNx) geometry family added, `etch_depth` bug found and fixed (2026-10-05, same day)

Added a third geometry family, `geometry.Hybrid`, adapting Honda et al. 2025 (Appl. Phys. Express
18, 122001 -- AlN core embedded in a SiNx "shell" sized so SiNx occupies the region where TM20's
transverse field reverses sign, enabling TM00->TM20 phase matching that a plain ridge can't reach)
directly to this project's UV target (215-235 nm SH, 430-470 nm pump) rather than replicating the
paper's telecom demo (1550/775 nm) -- user's explicit choice between the two options. Needed a new
SiNx n+ik fit (`materials/fit_sinx_sellmeier.py`, Beliaev et al. 2022 PECVD data via
refractiveindex.info, rms n=0.0009/k=0.0012; SiNx is genuinely ~lossless in the pump band, k~0 by
450 nm in the raw data, not just a fit artifact). `'SiN'` is EMode's database name (`'SiNx'`,
`'Si3N4'` don't exist there).

Live `em.plot(component='Index')` check on the smoke geometry caught a real bug before any survey
ran: both the shell and core `em.shape()` calls were missing `etch_depth`, so `mask` alone did
nothing -- EMode rendered a flat full-window-width layer stack instead of the intended embedded
trapezoid. Root cause and fix: `etch_depth` must equal the shape's own height (same convention
`Loaded`'s `'strip'` already used) for `mask` to actually restrict a shape to finite width; without
it, a shape silently fills the whole window regardless of `mask`. Fixed in `Hybrid.build()`
(`geometry.py`); re-ran the check after the fix and confirmed the render now matches `_masks()`
exactly -- AlN trapezoid correctly embedded in the SiNx rectangle, substrate/topclad otherwise
clean. No-EMode test suite (`test_geometry.py`) re-run clean, all passing (these tests only cover
the pure-Python mask logic, which was already correct -- the bug was specifically in the EMode-side
`build()`, not something they'd have caught).

### `hybrid_smoke` + first 6-geometry `hybrid` sweep (2026-10-05, same day)

Ran `hybrid_smoke` (1 geometry, pipeline validation) then the full `hybrid1` sweep
(`survey_config_hybrid.py`'s 6 geometries: h_core in (300,350,400), w_core in (400,500), with
`sin_width = w_core+400`, `sin_height = h_core+300`). All 6 `ok`, no failures, ~46 min total.
**Zero window-limited crossings across all 2290 screened + 48 refined results** (max `sh_edge_ratio`
among refined: ~3e-15) -- `hybrid`'s shallow SiNx shell region was flagged as a plausible artifact
risk (similar in spirit to `loaded`'s unetched film, where every prior artifact was found), but
didn't produce one here, at least not at this sample size/these geometries.

Headline: **21.1 %/W/cm^2** (TM01->TM101 @ 227.41 nm, h=400/w=400/sin_w=800/sin_h=700) --
well below `ridge`'s 159 %/W/cm^2 and `loaded`'s best. More importantly: **no TM00->TM20 (or
TM00->TM02) match anywhere in the full 2290-crossing dataset** -- every top result pairs TM01 or
TM10 (not TM00) with a high-order, often uncertainly-identified SH mode (TM101, TM103?, TM411?,
TM122?, etc.), not the paper's specific TM00->TM20 mechanism.

This isn't evidence the hybrid mechanism doesn't work in the UV band -- it's evidence this specific
set of 6 geometries wasn't *designed* to trigger it. The paper gets TM00->TM20 phase matching by
choosing the SiNx shell's extent specifically so AlN sits where TM20's transverse field keeps one
sign (between its two interior nodes); `sin_width`/`sin_height` here were picked as arbitrary
margins (core size + fixed offset), not tuned to that condition. Finding the real UV-band hybrid
result (if it exists) needs a `sin_width` (and/or `sin_height`) sweep at fixed `h_core`/`w_core`,
explicitly searching for the shell extent where TM20 appears in the pump-mode list AND the AlN
core's position avoids cancelling against TM20's sign flip -- not more guesses at the margin size.
Deferred pending user direction on whether to pursue that targeted sweep.

### Targeted `hybrid` sweep: `sin_width` decoupled from `w_core`, still no TM00->TM20 (2026-10-05/06)

User asked to proceed with an extensive sweep. Built `survey_config_hybrid_sweep.py`: fixed
h_core=400/sin_height=700 (the first pass's best NCE combo), independently scanned `w_core` in
{200,300,400,500,600} nm x `sin_width` in {700,900,1100,1300,1500} nm (24 geometries, kept where
`sin_width >= w_core + 200`) -- the whole point being to actually vary the core-to-shell width
ratio, which the first pass's `sin_width = w_core + fixed_margin` construction never did. Also
raised `num_sh_modes` 30->45 (every geometry in the first pass logged "SH n_eff window too narrow",
worse for wider shells -- a real risk of the scan's per-step mode window missing whichever SH mode
actually matters). Ran clean: all 24 `ok`, 0 failures, **0 window-limited among 12442 crossings**
(max refined `sh_edge_ratio` ~4e-15) over ~4.9 hours (wall time climbs steeply with `sin_width`: a
700 nm shell takes ~8-9 min/geometry, 1500 nm climbs to ~14 min -- more lateral modes to track).

Headline across both `hybrid` sweeps combined (30 geometries, 14732 crossings total): **25.2
%/W/cm^2**, TM01->TM81 @ 232.38 nm (h=400/w=400/sin_w=700/sin_h=700 -- the narrowest shell tried in
the targeted sweep, notably *not* the widest). Still well below `ridge`'s 159 and `loaded`'s best.

**The paper's TM00->TM20 mechanism was not found.** Checked directly: zero crossings anywhere in
either sweep's combined dataset carry an exact `TM20` or `TM02` SH-mode label (confirmed via exact
regex match, not substring -- an earlier pass of this check falsely "found" TM00->TM20 hits that
turned out to be TM200/TM201/etc., i.e. m=20 not m=2, a much higher lateral order that just happens
to share a text prefix). The shells here are wide enough to guide many lateral orders (labels up to
~TM220 appear), so TM20 as a *mode* almost certainly exists at the SH wavelength in most of these
geometries -- what's missing is a *phase-matching crossing* between TM20's n_eff(lambda) curve and
any pump mode's, landing inside the narrow 215-235 nm window. That's a much more specific condition
than mode existence, and PLAN.md already has precedent for it being hard to hit: `ridge`'s own
trial_grid found "No TM02/TM20 SH partner phase-matches anywhere in 215-235 nm" despite a denser
18-geometry grid. 30 hybrid geometries, spanning only the lateral dimensions (`w_core`/`sin_width`)
at one fixed `h_core`/`sin_height`, may simply be too coarse/narrow a slice of the real design space
to land that one specific crossing -- vertical dimensions were never varied at all this round, and
they shift every mode's dispersion too.

Not yet done, deferred pending user direction: a vertical-dimension sweep (`h_core`/`sin_height`)
crossed with the lateral one would be the natural next step if the TM00->TM20 result specifically
still matters; alternatively, treating `hybrid`'s current best (TM01->TM81, 25.2 %/W/cm^2, clean)
as this family's answer and moving on is also defensible given 30 geometries of consistently modest,
sub-`ridge` NCE regardless of which modes end up matching.

### Sub-metric breakdown artifact (2026-10-06): loss is confinement-driven, overlap_shape isn't predictive

Before committing to a vertical sweep, built an exploratory artifact ("Hybrid Loss Atlas") from
`extract_subfigure_data.py` pulling apart the fields `refine_crossing()` already computes but
`summarize_run.py` only ever collapses into `eta_pct_per_W_cm2`: `overlap_shape` (dimensionless
0-1, integrated over the AlN region only, independent of loss or the d-tensor's absolute scale),
and the SH-side/pump-side scattering and absorption split. Across all 240 refined crossings
(hybrid1 + hybrid_sweep1):

- **SH-side (UV, 215-235 nm) absorption beats scattering by ~1000x median** -- and since AlN is
  modeled as lossless here (its own UV k is the still-open deferred item), 100% of that absorption
  is SiNx shell bulk loss, confirmed via `bulk_absorption_loss()`'s literal `Gamma_shell *
  alpha_SiNx(lambda)` (first-order perturbation: modal loss = the mode's own power fraction in the
  lossy region times that region's bulk material loss -- see [survey.py:167-182](survey.py#L167-L182)). Narrow
  AlN cores (w_core=200) have 2-3x *worse* SH absorption than wide ones (w_core=600) because less
  of the SH mode's power ever reaches the (lossless) AlN and more stays in the (lossy) SiNx.
- **Pump-side (true blue, 430-470 nm) loss is ~8300x smaller** than SH-side loss at the same
  crossing, and absorption only beats scattering by ~8x there (not ~1000x) -- SiNx's own measured k
  rounds to 0 in the raw literature data at these wavelengths, so pump absorption is mostly the
  fixed AlN growth-interface baseline (dislocations/impurities), not shell confinement, though the
  same weak "more power in core helps" trend still shows up via a small residual SiNx tail (likely
  a fit artifact, same caveat already flagged for TiO2's pump-band tail).
- **`overlap_shape` barely predicts final `eta`** (r ~ 0.09 across all 240 crossings): the
  narrowest cores reach the *highest* shape overlap (up to 0.81, vs ~0.05-0.10 for wide cores)
  despite having some of the *lowest* final NCE, because overlap_shape only measures field
  proportionality inside AlN, blind to how much power actually gets there or the overlap's
  absolute magnitude. None of the four w_core x sin_width geometry maps (best overlap_shape, mean
  SH power in core, lowest SH loss, best eta) peaks in the same place -- no single sub-metric picks
  the eventual NCE winner.

### Vertical-dimension sweep (`hybrid_vertical1`, 2026-10-09/10): new headline, still no TM00->TM20

User confirmed: proceed with the vertical sweep (not a re-run of the lateral grid at one new
thickness). Built `survey_config_hybrid_vertical.py`: lateral dims fixed at the lateral sweep's
best combo (w_core=400, sin_width=700), `h_core` in {250,300,350,400,450} x `sin_height` in
{500,650,800,950,1100}, kept where `sin_height >= h_core + 200` -- 22 geometries, same
`num_sh_modes=45` as the lateral sweep. Ran clean: all 22 `ok` (one transient `PermissionError`,
auto-retried per the known EMode-instability gotcha), **0 window-limited across 8814 crossings**
(max refined `sh_edge_ratio` ~7e-14).

**New headline: 35.2 %/W/cm^2** (TM01->TM81 @ 233.60 nm, h_core=300/sin_height=500 -- the
*shortest* shell tried, sitting right at this sweep's own minimum-margin floor), beating the
lateral sweep's 25.2. The top of the ranking is dominated by the smallest `sin_height` values
(500, 650) almost regardless of `h_core`, suggesting the true optimum may sit at or below 500 nm --
not explored yet, since 500 was this sweep's floor (`sin_height >= h_core + 200`), not a
physically-motivated lower bound. **Still zero exact TM20/TM02 SH-mode labels** across the
sweep's 8814 crossings (checked the same way as the lateral sweep, exact regex not substring).
Combined across all three `hybrid` runs so far (52 geometries, 23546 crossings total): headline
remains 35.2 %/W/cm^2, still clean, still no TM00->TM20 anywhere.

Not yet done: a narrower `sin_height` sweep (e.g. below 500 nm) following up on the "smaller shell
margin keeps winning" trend; re-running the sub-metric artifact against this run's data to see
whether the same loss/overlap decoupling holds vertically.

### CRITICAL: `hybrid`'s core was never actually embedded in the shell -- invalidates all 52 prior geometries (2026-10-10)

Before starting the narrower-`sin_height` follow-up, re-examined the committed geometry-check
render ([runs/geometry_check/hybrid_smoke_index.png](runs/geometry_check/hybrid_smoke_index.png))
more carefully and found the AlN core was **not actually embedded inside the SiNx shell** in any
of the three `hybrid` sweeps run so far (`hybrid1`, `hybrid_sweep1`, `hybrid_vertical1` -- 52
geometries, 23546 crossings total). The render showed the core trapezoid sitting *on top of* the
shell block (two tiers stacked vertically, a plain ridge-on-pedestal), not surrounded by shell on
the sides and above as `_masks()` computes and the Honda et al. mechanism requires.

Root cause: `em.shape()`'s `position` defaults to `(0, 'auto')`, where `'auto'` auto-stacks a new
shape on top of whatever already occupies its mask footprint (real-fab-style sequential
deposition) -- `Hybrid.build()`'s `core` shape() call never set `position` at all, so EMode
silently stacked it on top of the already-drawn `shell` instead of placing it at the substrate
baseline alongside/within the shell's footprint. Confirmed by comparing `em.plot(component=
'Index')` against the Python-side `_masks()` (which was always correct -- the bug was purely in
`build()`, same class of issue as the `etch_depth` bug found 2026-10-05, different parameter).

Fix required a second round: setting `position=(0, substrate_height)` (assuming bottom-referenced,
like the implicit stacking default) instead centered the core *on* `substrate_height`, straddling
down into the substrate -- `position`'s y-value turns out to be **center-referenced**, not
bottom-referenced. `position=(0, substrate_height + h_core/2)` is what actually lands the core's
bottom edge at the substrate line, matching `_masks()` exactly (confirmed via the geometry-check
render: core now sits bottom-flush with the shell's bottom, flanked on both sides and wrapped
above by shell, up to `sin_height`). Fixed in `geometry.py`'s `Hybrid.build()`; no-EMode test
suite re-run clean (these tests only cover `_masks()`, which was never wrong).

**This means every `hybrid` result reported so far -- the 25.2 %/W/cm^2 and 35.2 %/W/cm^2
headlines, the "no TM00->TM20 anywhere" finding across all three sweeps, and the sub-metric
breakdown artifact's loss/overlap/confinement story -- was computed for a structure that was never
the one intended.** The stacked (wrong) and embedded (correct) geometries are different
waveguides with different dispersion; nothing above should be treated as a finding about the
Honda et al. mechanism itself. Whether the *stacked* structure's own numbers are independently
interesting is a separate, unasked question -- not pursued.

One encouraging, NOT YET CONFIRMED signal: re-running the live mode check on the smoke geometry
(h=300/w=400/sin_w=800/sin_h=600) with the corrected geometry shows **TM20 appearing among the
first four computed modes** at the check's default wavelength (450 nm) -- it didn't appear at all
in the equivalent check against the old, stacked geometry. This is just a mode existing at one
wavelength, not a phase-matching crossing in the 215-235 nm SH window -- far short of confirming
the mechanism -- but it's the first time TM20 has shown up at all in this family's results, which
the stacked geometry apparently could never produce. Worth a fresh, full campaign to check
properly rather than reading into one data point.

Pending user direction on how to proceed: likely a full re-run of both the lateral and vertical
sweeps (and the narrower-`sin_height` follow-up) under the corrected geometry, effectively
restarting the `hybrid` family's sweep history from here. The three invalidated runs are left
committed (as `hybrid1`, `hybrid_sweep1`, `hybrid_vertical1`) for the record, not deleted.

### Renamed the stacked (non-embedded) structure to its own family, `pedestal` (2026-10-12)

User: keep the 52 geometries already computed under the broken geometry (real, valid results --
just for a different structure than intended), filed under an honest name rather than left
confusingly labeled `hybrid` next to the now-corrected family of the same name.

Added `geometry.Pedestal` (subclasses `Hybrid`, overriding only the geometry-placement methods --
`build`, `_masks`, `bbox`, `describe` -- since every other method, loss/chi(2)/Cerenkov/export,
already keys off `_masks()`/`bbox()` polymorphically): an AlN ridge stacked on top of an SiNx
rib/pedestal, matching exactly what every pre-fix `hybrid` run actually built (`build()` omits the
`position` override; `_masks()` places the core's trapezoid base at the shell's top instead of the
substrate line). Hit one new bug writing `_masks()`: shell's top (`yy <= y_sub+sin_height`) and
core's bottom (`yy >= y_sub+sin_height`) are both inclusive at that exact shared line, double-
counting it in `region_masks()`'s tiling check -- fixed with the same `& ~core` defensive pattern
`Hybrid`'s `_masks` already uses (even though the two "shouldn't" overlap by construction there
either). `test_geometry.py` gained a `pedestal` case in the tiling test plus
`test_pedestal_core_stacked_on_shell` (confirms core sits strictly above shell, not beside/within
it); full suite passes.

Renamed in place (`git mv`) and relabeled: `runs/hybrid1` -> `runs/pedestal1`,
`runs/hybrid_sweep1` -> `runs/pedestal_sweep1`, `runs/hybrid_vertical1` -> `runs/pedestal_vertical1`
(+ their `_smoke` counterparts), with every CSV's `family` column rewritten `hybrid` -> `pedestal`
(always the 2nd column, confirmed before the rewrite -- safe, unambiguous sed). The original
`survey_config_hybrid*.py` files are left untouched and will be reused as-is for the corrected
re-run (same parameter grids, now building the actually-embedded structure); parallel
`survey_config_pedestal*.py` copies were made purely for archival/reproducibility of the `pedestal`
runs, `family` string swapped and each docstring prefixed with a note pointing back to this entry
-- not meant to be run again, the data's already there.

### Next up

1. Housekeeping continues: review everything in `runs/` so far (ridge, loaded, pedestal) and decide
   what new report/figure outputs are useful -- user wants, concretely, a PDF version of the
   sub-metric breakdown artifact ("Hybrid Loss Atlas").
2. Plan a broader campaign (beyond `hybrid`/`pedestal`) -- candidate directions and materials-data
   gaps to be scoped with the user before anything runs.
3. Once 1-2 are settled: re-run `hybrid1`/`hybrid_sweep1` (lateral) and `hybrid_vertical1`
   (vertical, extended thinner per the "smaller sin_height keeps winning" trend) under the
   corrected geometry, then fold in whatever the broader campaign adds.

### Report-output agreement + Input Assumptions PDF (2026-10-12)

User direction on every future per-sweep results report: (1) pump/blue (430-470 nm) loss reported
with the same headline prominence as NCE, not buried as a sub-panel -- `loaded`'s TiO2 and now
`pedestal`'s SiNx both already showed lossless NCE can be badly misleading on its own; (2) a fixed
"Input Assumptions" page/reference in every report, including a cross-section diagram pulled from
EMode's own Index-component render; (3) keep the scatter-plot panel types already established
(`build_subfigure_report.py`'s loss/overlap breakdown); (4) a dB-additive stacked bar chart, one
bar per geometry, decomposing log(peak efficiency) into overlap/size/pump-loss/SH-loss
contributions -- agreed as illustrative (not exact), not yet built, pending real data to sketch it
against.

Found the authoritative source for the pump-loss absorption-mechanism assumptions: a Google Drive
memo, "Loss Model Summary & Results" (created 2026-09-22; shorthand used from here on:
`[Loss Model Summary, 2026-09-22]`), with real per-mechanism literature citations where they
exist (dislocations: Chen et al., Opt. Express 27(12), 17262, 2019 -- though literature treats
this as scattering with a TM>TE dependence, not modeled as such here; C impurities: Robinson et
al., arXiv:2606.19615, 2026; O impurities: Bickermann et al., Appl. Phys. Lett. 95, 262104, 2009;
Si impurities and all 3 sidewall mechanisms: explicitly flagged in the memo as unsupported
engineering placeholders).

That memo's own "Actual Inputs Used" table does NOT match `survey_config.py`'s actual current
values (different shapes, penetration depths, and two nonzero sidewall mechanisms the code omits
entirely) -- see `compare_pump_loss_assumptions.py`. Per user direction: rather than reconcile the
two, quantified the gap directly (ridge, h_core=350 nm, w_core=300-800 nm, reusing `trial_grid`'s
already-exported TM00 pump fields, no new EMode calls) and logged it. Result: the memo's values
give **consistently LOWER** total pump loss than the current code (ratio 0.49-0.75x across that
width range) -- not higher despite the extra sidewall terms, because the memo's exponential-decay/
shorter-penetration-depth choices for C/Si/O impurities more than offset them. Not an order-of-
magnitude gap, matching the user's own expectation -- **current `survey_config.py` assumptions
kept as-is**, no code change.

Built `build_assumptions_report.py`: an "Input Assumptions" PDF (`runs/input_assumptions_report.pdf`,
8 pages) every future results report should cite rather than re-deriving -- loss model + citations,
the pump-loss comparison above, AlN/SiNx/TiO2 dispersion overlay, ScAlN's 8-composition dispersion
sweep (index ready; UV k and chi(2) d33/d31 vs. Sc fraction still disputed, see below), a GaAlN
status page (no fit exists; documents the gap, not a fix), and the chi(2) tensor table (already in
this file, just not previously rendered into a report). Hit and worked around one odd, unexplained
bug while building it: `geo.eval_index_equation`'s restricted `eval(eq, {'__builtins__': {}}, ...)`
intermittently raised `KeyError: '__import__'` when called many times in sequence inside this
script specifically (reproducible given the exact page sequence, but not in a minimal snippet --
root cause not found); worked around with a local real-builtins eval helper in the report script
rather than risk changing the shared function used throughout the live EMode pipeline. Also found
(while building the dispersion charts) that the fitted Sellmeier forms for SiNx/TiO2/ScAlN all have
a real resonance pole near the UV band edge that dwarfs the device-relevant index range if plotted
unclipped -- y-axis limits added to keep the charts legible; the pole itself is a real feature of
the fits, not a bug.

On ScAlN/GaAlN's role in the matrix (user clarification, 2026-10-12): not only core-replacement
for d33 -- also (a) index engineering for a Cerenkov cladding (composition tunes index, not
nonlinearity) and (b) as a loading strip that reshapes the AlN mode (pulling it from the substrate
interface, or improving the AlN region's own overlap) without the strip itself needing to be
active. GaAlN specifically: NIST (Sanford et al.) gives composition-dependent d33 with a sign
change near Al fraction x~0.65, favorable (higher-d33) direction toward Ga-rich -- but GaN's
bandgap (~3.4 eV) sits well below the SH photon energy (~5.5 eV at 215-235 nm), so Ga-rich AlGaN is
almost certainly strongly absorbing exactly where this project needs transparency. Useful
composition window likely narrow, not yet checked quantitatively -- documented as an open item on
the GaAlN status page, not resolved.

### dB-additive NCE waterfall chart, built and verified (2026-10-12)

`nce_decomposition.py`: exact decomposition of loss-corrected peak efficiency into 5 dB-additive
terms (overlap shape, mode-size/field scale, SH loss, pump loss, + device length -- a 5th term
found to be mathematically necessary, not originally requested, once each geometry is evaluated at
its own optimal propagation length; see the module's docstring). Two earlier derivations were
tried and rejected after each failed its own reconstruction check against real data (~35 dB error
both times) -- comparing `L_eff` across separate `loss_limited_length()` calls that each
independently re-optimize L, then a single shared fixed length that numerically underflowed for
the dataset's higher-loss geometries. Final version: ~1e-14 dB reconstruction error (machine
precision) across all 416 `pedestal` crossings -- segments sum exactly to the total, not
approximately.

Added as a new page (`waterfall_page`) in `build_subfigure_report.py`: one stacked bar per
geometry (best crossing by eta, top 14 by peak efficiency), positive segments up / negative down
from 0, a marker confirming each bar's segments sum to its total. `runs/pedestal_subfigure_report.pdf`
regenerated with it.

### Simulation Study Plan PDF (2026-10-12)

`build_study_plan_report.py` -> `runs/simulation_study_plan.pdf` (7 pages): documents the 10-row
geometry x material design matrix before any of it runs -- the matrix table (with the `h_A` column
added per user request, and an honest `0 -> TBD*` for the embedded topologies since `h_A` is only
wired up in `loaded` today), then one page per underlying cross-section topology (Ridge,
Rib-loaded, Embedded-guided, Embedded-Cerenkov) with a diagram and which matrix rows use it, then
a proposed sequencing page. Real cross-section diagrams for the three topologies that already
exist, pulled straight from `geometry.py`'s own mask functions via `plot_geometry.py` (same
families already built/verified, not re-drawn by hand); a hand-built schematic for the one that
doesn't (embedded-Cerenkov, recreating the user's own sketch in this report's visual language).

Explicitly states the matrix is not a green light to run all ten rows unsupervised -- user
direction, 2026-10-12: each batch gets its own check-in.

### AlN sample picked, exported, plotted in the Input Assumptions PDF (2026-10-12)

User: "anything labeled AMxxxx is MOCVD" (confirms the inference above without changing the
result -- AM187 already topped the ranking among all candidates, AM-labeled or not) and "pick
whichever MOCVD data has the lowest, but non-negative k values among all the runs". Re-ran the
215-235nm scan restricted to MOCVD-labeled folders (223 positions, 24 sample folders) and checked
the full band (not just 225nm) for any negative k_e before ranking: 219 of 220 positions with
SH-band coverage are fully non-negative; the one exception (`AM190 new model 6.25.26`, k_e as low
as -0.033 in-band) is excluded as unphysical, consistent with the single-point anomaly already
flagged. **Winner: AM187 (new model, 6.4.26), position LT(6)** -- lowest mean k_e (0.0474) over
215-235nm, and the whole wafer is consistently low (all 8 measured positions land in the overall
top 8), not a single outlier measurement.

Exported to `materials/AlN_AM187_LT6_measured_nk.csv` (150-600nm, n_o/k_o/n_e/k_e from the raw
WVASE export, not the fitted real-only equation -- k isn't carried by that equation string).
Plotted directly (not yet fit to a Sellmeier/damped-oscillator form) in the Input Assumptions
PDF's section 3, overlaid against the existing hardcoded (lossless) AlN curves for direct
comparison: k_e ~0.04-0.05 at SH, ~0.012 at pump; k_o notably lower at both (~3-4x less). **Not
yet wired into any simulation** -- `core_eq_o`/`core_eq_e` in `geometry.py` are unchanged, still
real-valued.

### AlN k(lambda) fit from AM187-LT6, decoupled from n (2026-10-12)

User question: given the hardcoded n equation is itself from real (if unidentified) measured
data, and this study's focus isn't the precise phase-matching wavelength, keep hardcoded n for
continuity, or switch fully to AM187 for n/k self-consistency? **User decision: "lets proceed with
the hardcoded n and add in the k-value for AM187."**

Built `materials/fit_aln_measured_k.py`: fits AM187-LT6's measured k_o/k_e (not n -- n stays the
existing hardcoded `AlN_EQ_O`/`AlN_EQ_E`) as a sum of up to 3 bounded Lorentzian peaks,
`k(x) = sum_j A_j/(1+((x-x0_j)/w_j)^2)`, deliberately NOT via the project's usual joint
complex-eps damped-Sellmeier model (that form ties n and k together through a shared sqrt(eps),
which would have pulled n along with k -- exactly what the decision above said not to do).
Band-weighted (215-235nm x8, 430-470nm x4, matching the `N_BAND_WEIGHTS` convention already used
in `fit_sinx_sellmeier.py`/`fit_tio2_sellmeier.py`) after a first 2-peak attempt left a real,
visible gap in the 205-220nm sub-region (fit(215nm)=0.109 vs measured(216.4nm)=0.040) where the
data dips between the steep short-wavelength edge and a broader defect-band hump; 3 peaks +
band-weighting closed it. k_o's fit collapsed 2 of its 3 peaks to ~0 amplitude (that axis only has
one real feature) -- those are dropped from the printed equation rather than kept at
full-precision near-zero (`k_equation` skips any peak with A < 1e-4).

Fitted values: k_o(215/225/235nm) = 0.0206/0.0092/0.0052, k_e(215/225/235nm) =
0.0659/0.0442/0.0510; k_o(430/450/470nm) = 0.00015/0.00012/0.00011, k_e(430/450/470nm) =
0.0140/0.0125/0.0108. RMS fit error: k_o 0.0110, k_e 0.0240 (both over the full 192.5-600nm fit
range; dominated by the steep sub-200nm edge, not the bands that matter). Writes
`materials/AlN_AM187_LT6_k_fit.json` (params, fit quality, `model_values` at the 6 band-edge
wavelengths, and ready-to-use `emode_equation_complex_o`/`_e` = hardcoded real n + `1j*` fitted k,
simple sum not sqrt(eps)) and `materials/AlN_AM187_LT6_k_fit.png` (data vs. fit, both axes,
SH/pump bands shaded) for visual verification.

**Still not wired into any simulation** -- this is the standalone fit artifact only, per the
literal scope of "add in the k-value for AM187." Wiring real AlN absorption into
`geometry.py`/`survey_config*.py` (and therefore into every family's SH/pump loss calculation) is
deferred pending an explicit go-ahead -- flagged as potentially the largest-impact change in this
project so far, since AlN has been assumed lossless in every result to date.

### AlN k wired into the loss budget, additively; pedestal dropped; headline finding (2026-10-12)

User: "I want to move ahead with getting the k data into the simulation for AlN. However, i dont
want to lose the SH-loss-free results." Decided (via AskUserQuestion): k_e only (not
field-direction-resolved against k_o -- matches d33's Ey coupling and the existing isotropic-
material precedent), and reprocess every already-completed geometry rather than starting with one
family.

**Implementation** (not via EMode re-solve -- re-solving with AlN's own core loss set risks the
exact SH-mode-reidentification corruption already documented for TiO2's shell loss, more so since
AlN *is* the core): `geometry.aln_core_loss_dB_per_m(wavelength_nm)` (Beer-Lambert from the
AM187-LT6 k_e fit) wired into `survey.py`'s `bulk_absorption_loss()` as a second confinement-
weighted term, gated behind an opt-in `geom.params['aln_lossy']` flag so it's absent (not merely
False) from params for every existing/future lossless geometry -- fingerprints of all prior runs
are completely unaffected, no risk of accidentally forcing a redo. For already-completed runs,
extended `reprocess_run.py` to add `aln_pump_loss_dB_per_m`/`aln_sh_loss_dB_per_m` columns computed
purely from each refined crossing's existing field export -- discovered this needs no EMode
re-solve at all, since `power_fraction_in(mode, core_mask)` only needs the exported Sz/mask, both
already saved per refined crossing. Deliberately additive: the original
`pump_absorption_dB_per_m`/`sh_absorption_dB_per_m`/`peak_efficiency_pct_per_W` columns are
untouched (preserves the lossless baseline exactly, in the same row); AlN-lossy totals are computed
downstream (`nce_decomposition.decompose(row, include_aln=True)`).

**Export availability was the real bottleneck, not the physics.** `runs/*/exports/` is gitignored,
so field exports don't travel via git between the two machines. On this desktop: `loaded_sweep1`
96/96, `loaded_smoke` 1/1, `trial_grid` 140/280, `wide_window` 24/48, **pedestal family 0/416**
(zero on this machine). User uploaded the laptop's `runs/` to Google Drive; the MCP Drive tools
can't bulk-transfer ~2.4 MB/file x ~170 files (each landing as base64 text in-context -- totally
impractical at that scale, no mounted Drive filesystem on this machine either) -- resolved by
having the user download the Drive folder as a zip via the browser instead and copying files over
the local filesystem. That filled `wide_window` to 48/48 and `trial_grid` to 269/280 (still
missing 11) -- but **confirmed the laptop never had pedestal's exports either** (not an upload
gap): pedestal reprocessing would need a genuine from-scratch re-solve, estimated at ~9.5 hours of
EMode time (real recorded `geometries.csv` timing: pedestal1 45.6 min / 6 geoms, pedestal_sweep1
4.9 hr / 24 geoms, pedestal_vertical1 3.85 hr / 22 geoms) for the honest full redo, since
`survey.py`'s resume logic would just skip already-`'ok'` geometries rather than cheaply
backfilling just the known crossings. **User: too long, drop it** -- pedestal stays AlN-lossless
only (consistent with it being the legacy stacked geometry already superseded by the corrected
embedded `hybrid` family).

Also found while investigating the desktop's re-solve risk: this desktop's EMode is now **v1.0.5**
(user had updated it since the v1.0.0.0/v1.0.4 investigation) -- see
[[emode_desktop_version_gap]]/the memory file, updated.

**Headline finding** (`build_aln_loss_report.py` -> `runs/aln_loss_report.pdf`, 413 refined
crossings across `loaded_sweep1`+`trial_grid`+`wide_window`): NCE (`eta_pct_per_W_cm2`) is exactly
unchanged by construction (loss-independent); only loss-limited peak efficiency moves. The `ridge`
family (bare AlN, no shell/strip loss at all before this) collapses hardest -- median drop factor
1.9e5x, max 1.5e7x -- because it previously had essentially nothing in its SH-loss budget; `loaded`
(already had a lossy TiO2 strip) drops far less in relative terms -- median 3x, max 976x. All 15 of
the old top-15-by-lossless-peak-efficiency crossings fall out of the top 15 once AlN absorbs (every
one was `ridge`, previously "best" partly *because* it had no other loss masking it -- a
misleading artifact of the lossless assumption). Exact 3-term dB delta decomposition
(`nce_decomposition.decompose(row, include_aln=...)`, only `sh_loss_dB`/`pump_loss_dB`/`length_dB`
can differ) shows the drop is dominated by `length_dB` (L_opt collapsing), not the direct loss-dB
penalty terms themselves -- reconstructs the exact peak-efficiency ratio to ~1e-14 dB, verified
numerically, same rigor as the original 5-term waterfall.

### AM187 k_e rejected for SH loss; replaced with an empirically-calibrated 100 dB/cm (2026-10-12)

User pushback on the headline finding: "ridge is not so much better than the others when including
the SH band loss" -- checking the actual AlN-lossy numbers, `loaded`'s best crossing (2.29e-7 %/W)
actually beats ridge's best (6.96e-8 %/W) by ~3.3x once AlN absorbs; medians are comparable. User
declined adding this as a report callout ("i dont think its that significant actually").

User then asked for the implied SH loss in dB/cm -- revealed a transcription bug in my first answer
(wrote ~1,050 dB/cm instead of the correct ~105,600 dB/cm, a misread of the comma-formatted
number). Corrected: bulk AlN (100% confinement) implies ~107,000-167,000 dB/cm across 215-235nm;
confinement-weighted (actual simulated crossings, median ~91% core confinement) ~1e5 dB/cm median.

**User: "I don't believe those k values."** Empirical pushback: real fabricated/tested devices
produce ~200nW SH at best, ~10s of nW typically, under ~200mW incident pump (10-50% coupling,
unmeasured) over ~2mm. User's own prior modeling heuristic: SH loss ~10x pump loss (scattering-
driven assumption). Asked whether/how to bound SH loss from this empirical data.

**Inversion method**: `shg_physics.loss_limited_length`'s own closed form,
`P_SH = eta_SI * P_pump^2 * L_eff(L; alpha_p, alpha_s)^2`, inverted at the REAL fixed device length
(2mm, not an idealized L_opt -- `nce_decomposition.l_eff_at`) for the geometry closest to the real
device (`ridge h=350 w=500nm, TM00->TM04` -- also literally the top-ranked `ridge` crossing in the
dataset, and matches the user's "best results around 500nm"). Verified the closed-form IS the exact
analytic solution to the standard phase-matched, linearly-lossy, undepleted-pump coupled-amplitude
SHG equations (direct numerical ODE integration matched to 4+ significant figures everywhere,
including the rollover past L_opt the user specifically asked about from their own detailed
simulations) -- not an approximation, and NOT naive L^2 growaway from a rollover.

Result: using the geometry's own simulated `eta_SI` and native (non-AlN) pump loss, producing
200nW/20nW at 100mW/2mm requires SH loss of only ~235/~679 dB/cm respectively -- **2-3 orders of
magnitude below** the ~100,000 dB/cm AM187 implies. Scanning the full 10-50% coupling uncertainty:
15-680 dB/cm (20nW target) to 15-235 dB/cm (200nW target) depending where true coupling falls.
Separately verified SH-side EMode-native scattering IS already in the model throughout (not
missing) -- `sh_scattering_dB_per_m`, already confinement-weighted; for `ridge` it already
satisfies "SH scattering >= pump scattering" in 309/317 (97.5%) crossings (median ratio ~22x; the
25 exceptions are mild, 0.67-0.78x, and specifically tied to TM10 pump pairings).

**Decision: 100 dB/cm, confinement-weighted, SH-band only (215-235nm), ADDED on top of existing
scattering** -- not a measurement of any specific mechanism (absorption vs. under-modeled
scattering vs. something else all remain plausible), a round working number inside the empirically-
bounded range. User's own reasoning for the choice: scattering alone (11.8 dB/cm at the validated
h=350/w=500 point) under-explains the fabricated device's output once the full model is run
forward (predicts ~7,137 nW at 100mW/2mm -- ~36x over the 200nW best case -- not an under-
prediction as initially assumed; the lossless model was too OPTIMISTIC, not too pessimistic,
confirmed by direct forward calculation before settling on 100 dB/cm). Confinement-weighted per
user's explicit request (not flat/unweighted) -- same `geom.core_mask()` pattern as AlN's own
absorption, so it only costs output for crossings that actually guide significant power through
the core.

Implementation: `geometry.SH_ABSORPTION_CALIBRATED_DB_PER_CM = 100.0` +
`sh_absorption_calibrated_dB_per_m()`, wired into `survey.py`'s `bulk_absorption_loss()` as a third
opt-in term (`geom.params['sh_absorption_calibrated']`), gated to `wavelength_nm < 300` so it never
touches pump-band loss. Opt-in like `aln_lossy`, so existing/future lossless geometries'
fingerprints are unaffected. `geometry.k_from_loss_dB_per_m` added (inverse of
`material_loss_dB_per_m`) purely for plotting this dB/cm value on the same k axis as measured
ellipsometry data.

Documented in `build_assumptions_report.py`'s new section 3b (`page3b_sh_loss_calibration`): the
derivation, the working value, and a log-scale plot overlaying the calibrated 100 dB/cm curve
against AM187's measured k_e (and the existing AlN k panel on page 3, also switched to log scale
for the same reason) -- visually ~1000x apart. Updated several stale "NOT YET WIRED into any
simulation" claims on pages 1/2/3/7 that predated both the AM187 reprocessing work and this
calibration.

**Also discovered (tangential, corrected in memory):** this desktop's EMode was found to be v1.0.5
(not the v1.0.0.0/v1.0.4 previously on file) when investigating pedestal re-solve cost -- user had
updated it since the last check. Not yet re-tested whether this fixes the two bugs still open on
v1.0.4 (complex-equation FDM crash; `add_material(loss=...)` not reaching modal loss).

### Calibrated scenario folded into `aln_loss_report.pdf`; a real bug caught along the way (2026-10-12)

`nce_decomposition.decompose()` gained `include_sh_calibrated` (default `False`, every existing
caller unaffected) -- adds the calibrated absorption confinement-weighted by `sh_power_in_core`,
which is already on every refined row, so this needed no field reprocessing at all (unlike
`include_aln`). `build_aln_loss_report.py`'s title/scatter/ranking/delta-waterfall pages now
compare lossless vs. this calibrated scenario as the headline (AM187 kept in data/notes for
context only, not deleted). Effect is far more modest than AM187's, as expected: `ridge` drop
factor 1.6x median/10.8x max (was 1.9e5x/1.5e7x); `loaded` ~1.0x (its TiO2 strip already dominated
the SH loss budget, so +100 dB/cm barely registers -- a clean, independent confirmation of the
"loaded already had a lossy strip" reasoning behind the original 100 dB/cm choice). Only 6/15 of
the old top-15 fall out of the top 15 (was all 15).

**Bug caught while building this** (verify-by-rendering caught it, not reasoning on paper): the
delta-waterfall's `pump_loss_dB` segment was labeled "pinned at 0 -- calibrated absorption never
touches pump," which is FALSE. The calibrated absorption's underlying `alpha_p` input really is
never touched, but `pump_loss_dB` is evaluated AT `L_opt`, and `L_opt` shortens once SH loss rises
-- so the term shifts indirectly even with `alpha_p` fixed (mean +0.7 dB, max +4.6 dB across the
dataset, visibly non-zero in the rendered chart's orange segment). Fixed every "pinned at 0"/
"untouched" claim describing the derived dB term (the claims about the raw `alpha_p` input itself
being untouched remain true and were left as-is). The reconstruction identity itself was never
wrong (still exact to ~1e-14 dB) -- only the English description of one term was.

**Second bug caught the same way**: the reality-check page claimed the calibrated value's
prediction at 100mW/2mm (1107 nW) was "comfortably inside the 20-200 nW empirical range" -- false,
1107 nW is actually ABOVE the 200nW anchor. Fixed by computing the calibrated prediction across
the full 10/25/50% coupling range (44 / 277 / 1107 nW) instead of just the pessimistic 50% case:
tracks the benchtop "10s of nW typically" population well at low coupling, within ~1.4x of the
200nW best case at 25% coupling -- the 50%-coupling over-prediction points to that device's true
coupling being below 50%, not to 100 dB/cm being wrong.

### Figures of Merit section added to Input Assumptions (2026-10-12)

User asked for a plain explanation of "NCE does not depend on loss" after reading
`aln_loss_report.pdf`. Before writing a fresh answer, searched the existing docs (via a Explore
agent) to check whether this was already documented: a correct, complete explanation DID already
exist -- best in `aln_loss_report.pdf`'s own header text and a buried `PLAN.md` changelog line --
but scattered, and notably **absent entirely from `build_assumptions_report.py`**, the one
document whose own docstring says every other report should reference it rather than re-derive
anything. User also pointed to an earlier "SHG Mode Survey Field Guide" artifact
(claude.ai, dated 2026-10-05) which has a good narrative version of this too -- but it's an
unmanaged snapshot (no auto-regeneration) already stale relative to everything in this file from
AM187 onward, so not treated as the canonical home either.

Added an unnumbered "0. Figures of merit" page to `build_assumptions_report.py`, right after the
title page (avoids renumbering every other section's cross-references) -- phase-matched crossing,
NCE (pure mode-shape overlap, no z-dependence), loss-limited peak efficiency
(`P_SH = eta*P_pump^2*L_eff^2`), and an explicit "why NCE never moves" close: eta and L_eff are
functions of disjoint inputs (transverse mode shape vs. propagation/attenuation), so changing the
loss model structurally cannot reach eta. Content had to be trimmed twice to fit one page cleanly
(verified by rendering, not estimated on paper -- the first two drafts ran off the bottom edge).

### Field guide artifact updated; Simulation Study Plan recapped; next: run the studies (2026-10-12)

User: update the field-guide artifact (stale since 2026-10-05) and give it a PDF twin like the
other reports, recap the Simulation Study Plan given everything since, then start running the
actual studies.

**Field guide**: republished to the same URL (status table rewritten for ridge/loaded/hybrid/
pedestal/materials/EMode-env; loss model section gained the AlN measurement/rejection/calibration
story; new gotchas for the position='auto'-stacks-not-embeds bug and cross-machine binary export
transfer via Drive-zip-then-filesystem-copy; EMode version bumped to v1.0.5; figures-of-merit
section now points to build_assumptions_report.py's section 0 as canonical rather than risking a
second drifting copy). New `build_field_guide_report.py` -> `runs/field_guide_report.pdf` is a PDF
twin for the git-tracked record -- deliberately drops the artifact's operational sections (running
a survey, notebook vs. hands-off) since those aren't useful as a static page, and the
figures-of-merit theory, left to its one canonical home.

**Simulation Study Plan**: added a standing "every new run launches with
`sh_absorption_calibrated=True`" callout (page 1) and reinforced it at the two queued launch
points (rows 4 and 6). Corrected the Ridge topology page's loss-comparison claim with the real,
now-available calibrated numbers (median ~41,000x / best-to-best ~4,700x above `loaded` --
confirms, with real data, what was previously just an assumption from before any AlN-loss work).

**Next**: user's own words, "at that point I'd say we start running through the studies" --
sequencing page's existing order stands (row 6 hybrid re-run first, already queued and blocked
only on this plan's review; row 4 SiN rib-loaded second). Each batch gets its own check-in per
established user direction -- not yet started as of this entry.

### Three pre-launch questions resolved: d33 choice, per-run loss column, swept ranges (2026-10-12)

User, before actually launching anything: (1) pick a ScAlN d33 working value -- go with whichever
result predicts higher d33, flag it "at risk" given the contradicting MBE paper, specifically to
document the upside if true; (2) confirm new runs use "with SH loss" only, not a paired with/
without comparison each time; (3) suggest and document the width/thickness ranges planned per
family.

**(1) d33 decision**: Input Assumptions report section 6b. 32% Sc, d33=54.6/d31=3.95 pm/V,
interpolated (not extrapolated) from Yoshioka 2021's sputtered-film measurements at the real
28%/36% points -- chosen specifically because 32% is also one of Baumler 2019's 8 fitted index
compositions, so the value isn't floating free of any n(lambda) model. AT RISK throughout: Lee et
al. 2026 (MBE on sapphire) shows d33 scattered/suppressed instead at this composition, with d31
showing the clean enhancement there instead -- flagged as the fallback mechanism if MBE turns out
to describe the real growth process. `shg_physics.overlap_terms()` already separates d33/d31/d15
per crossing, so switching mechanisms later needs no code change. Unblocks rows 2/5/7 (study
plan); row 8 still needs the embedded-Cerenkov geometry class, which doesn't exist yet.

**(2) Confirmed**: yes, "with SH loss" (calibrated) only, going forward -- no paired lossless run
needed per geometry, since NCE (loss-independent) is recorded regardless and the one-time
`aln_loss_report.pdf` comparison already exists as the reference case. Caught a real gap while
answering this: a NEW run with `sh_absorption_calibrated=True` was folding that term invisibly
into `sh_absorption_dB_per_m`, with no way to separate it back out later -- exactly what the AM187
retroactive-reprocessing exercise needed and didn't have by default. Fixed: `survey.py`'s
`bulk_absorption_loss()` no longer includes the calibrated term; a new `calibrated_sh_loss()` is
called separately and stored as its own `sh_calibrated_dB_per_m` column.
`sh_absorption_dB_per_m`/`peak_efficiency_pct_per_W`/`L_opt_mm` keep their existing meaning (the
full total) -- purely an additive breakdown column, nothing downstream needs to change.

**(3) Swept ranges**: documented directly on each topology page in `simulation_study_plan.pdf`
(not a separate page) -- ridge h 300-400 x w 300-800nm (done, best h=350/w=500); rib-loaded
t_film {354,600} x h_s {70,150} x w_s {500,1000}nm (shared identically across rows 3/4/5 so a
material swap is the only variable); embedded-guided: lateral 24pts (w_core 200-600 x sin_width
700-1500, fixed h_core=400/sin_height=700), vertical 23pts (h_core 250-450 x sin_height 450-1100
at the lateral sweep's best point). New `survey_config_loaded_sin.py` (row 4) mirrors the TiO2
grid exactly with SiN swapped in. Both hybrid configs (`survey_config_hybrid_sweep.py`/
`_vertical.py`) were missing `sh_absorption_calibrated=True` entirely until this entry -- fixed
before anything launches; the vertical sweep also gained one point (sin_height=450) to test the
pedestal archival data's "smaller sin_height keeps winning" trend to the 200nm-margin boundary.

Still not started: the actual EMode campaign itself (row 6 first). Pending user confirmation.

**Post-run checklist for row 6 (hybrid_sweep1/hybrid_vertical1), user direction 2026-10-12:** check
`cerenkov_allowed_any` across all refined crossings once each run completes -- flag immediately if
any come back `True` (every pedestal-family crossing, same materials, came back `False`; the
embedded geometry could plausibly shift `n_eff,pump` enough to change that). Only worth running
`cerenkov_run.py`'s actual FDFD rate solve if something does flag.

### Row 6 complete, row 1 (ridge) refreshed, run directories renamed to align with study-plan rows, row 4/5 launching (2026-10-13)

**Row 6 (hybrid_sweep1/hybrid_vertical1, now row6_hybrid_lateral/row6_hybrid_vertical) finished**
overnight: 24/24 + 23/23 geometries ok, zero errors, 376 refined crossings total,
`cerenkov_allowed_any` False throughout (nothing to flag per the standing checklist). TM00->TM20
itself not found; closest analogues are TM0x->TM2(5-9), competitive NCE (up to ~12 %/W/cm^2). The
vertical sweep's new sin_height=450 boundary point did NOT continue the pedestal archival data's
"smaller sin_height keeps winning" trend -- it reverses, true optimum at sin_height=500. Full
writeup: `runs/hybrid_subfigure_report.pdf` (new report built for this run specifically, twin of
`build_subfigure_report.py` but covering the calibrated-SH-loss-aware, corrected-embedding story
the pedestal report couldn't -- also found the device-calibrated SH-loss term is only ~0.007%
median of total SH absorption in this family; native SiNx shell UV bulk absorption dominates).

**Row 1 (ridge) refresh, user-approved after reviewing the row-4-vs-row-1 tradeoff**: `trial_grid`'s
own log showed 36 "SH n_eff window too narrow" warnings across its 18 geometries -- the identical
coverage gap later found and fixed for row 6 by raising `num_sh_modes` 30->45. Re-ran the same
18-geometry grid under `survey_config_ridge_sweep.py` (`num_sh_modes=45`,
`sh_absorption_calibrated=True`) as a NEW run (`ridge_sweep1`, immediately renamed to `row1_ridge`
below) rather than reusing `trial_grid`'s name, since both settings are hashed into each
geometry's fingerprint and reusing the name would have appended new rows alongside the old ones
with no way to tell them apart. Completed clean: 18/18 ok, 183.7 min, best crossing UNCHANGED
(TM10->TM60 @ 221.6nm, h=350/w=400, NCE 14.9 %/W/cm^2) -- the coverage gap was real but didn't hide
a better point than the old data already found.

**Run directory renames**, user request ("declutter", align with study-plan rows, not a storage
concern -- explicitly keep all data): `trial_grid`->`row1_ridge_v1`, `wide_window`->
`row1_ridge_v1_wide_window`, `ridge_sweep1`->`row1_ridge`, `loaded_sweep1`->`row3_loaded_tio2`,
`hybrid_sweep1`->`row6_hybrid_lateral`, `hybrid_vertical1`->`row6_hybrid_vertical`. Used `git mv`
where the directory was git-tracked (`trial_grid`, `wide_window`, `loaded_sweep1` -- the latter via
plain `Move-Item` after `git mv` hit a transient Windows permission error, then `git add -A` to
stage the rename) and plain filesystem move for the three untracked ones (`ridge_sweep1`,
`hybrid_sweep1`, `hybrid_vertical1` -- new/this-session data, never committed). `pedestal1`/
`pedestal_sweep1`/`pedestal_vertical1` deliberately left unrenamed: that family isn't one of the
10 study-plan rows (it's the accidental stacked-not-embedded geometry from the construction bug),
so forcing a row number onto it would misrepresent the plan. Every code/doc reference to the old
names was found via a full-repo scan and updated to the new names in every file where the
reference describes CURRENT state (configs, report defaults/docstrings); references narrating
PAST events (this entry included, and e.g. `geometry.py`'s note that `pedestal1`/etc. were
`renamed from hybrid1/hybrid_sweep1/hybrid_vertical1` -- a DIFFERENT, older rename, unrelated to
today's) were left untouched, consistent with how the hybrid1->pedestal1 rename was handled.
Nothing deleted; staged via git but not committed.

**Also cleaned up** (before the renames, same session): deleted `trial_grid_pumps/`, `trial3/`,
`pedestal_smoke/`, `pedestal_sweep_smoke/`, `pedestal_vertical_smoke/`, `loaded_smoke/` -- smoke
tests and a duplicate pumps-only diagnostic run, each verified to have a corresponding full run
that already completed cleanly first (or, for `trial_grid_pumps`, identical fingerprints to
`trial_grid` itself, making it a pure duplicate). ~150MB reclaimed; some of these had git-tracked
CSV/plot files, so this shows as pending deletions in git status, fully recoverable via `git
checkout` since nothing is committed.

**Row 4 (SiN) + Row 5 (ScAlN) launching together, user direction 2026-10-13**: bumped `t_film` from
2 points {354,600} to 4 evenly-spaced points {354,436,518,600} in both -- user flagged that 2 steps
along each of 3 dimensions (8 geometries) wasn't enough resolution, specifically on film thickness.
`h_s`/`w_s` left at their original 2-point extremes for now (not a blanket 3-4x on every
dimension). 16 geometries each. New `survey_config_loaded_scaln.py` for row 5: ScAlN strip at 32%
Sc (materials/ScAlN_Baumler2019_sellmeier_fits.json, the SAME composition as the project's chosen
d33 working value, so index and chi(2) are self-consistent at one real fitted point) with
`strip_chi2='ScAlN'` -- the first row where core (AlN, d33=4.7) AND strip (ScAlN, d33=54.6,
d31=d15=3.95 pm/V, AT RISK) both contribute to the SHG overlap; `geometry.Loaded.chi2_map` already
sums per-region contributions, no code change needed. Unlike AlN's own UV k (sourced, found
absurd, REJECTED), ScAlN's complex equation here is Baumler's own real digitized SH-band k at this
composition -- used the same way TiO2/SiN's `strip_loss_eq` already is (post-solve bulk-loss
perturbation, not fed into EMode). Launch run names: `row4_loaded_sin`, `row5_loaded_scaln`.

**"Pure rib" idea raised and deferred**: user asked whether a bare partially-etched rib with NO
loading strip (sitting between row 1 and row 4) should be its own row or folded into an existing
one. Answer: naturally the B(loading)->0 extreme of the SAME Rib-loaded topology (row 1's `Ridge`
class has no partial-etch/residual-slab concept at all, so it can't express this), using the
existing `Loaded` family's `etch_depth`/h_A machinery with the strip omitted -- but `Loaded.build()`
and ~7 other methods currently assume a strip always exists, so this needs a real (if contained)
geometry.py code change, not just a new config. User: put it on hold until row 4/5 finish.

### ScAlN real-equation pole fix; row 5 launched at two Sc composition levels (2026-10-14)

**Root cause of the row-5 smoke-test crash** (previously logged as an EMode "not enough memory"
error): nothing to do with memory (machine has >1TB free, confirmed). `fit_baumler_sellmeier.py`'s
`emode_equation_real` is generated by dropping the damping term from the fitted damped-Lorentzian
model -- the damped (complex) form never truly diverges at a resonance, but the undamped form is a
genuine pole there, and several compositions' fitted resonances land inside 215-235nm (e.g. 32%
Sc had oscillators at 0.204/0.197/0.220 um). Confirmed numerically: the 32% real equation evaluated
to n=10.8 at 220nm and a complex number at 218nm -- unphysical values EMode's eigenvalue solver
correctly refused.

**Fix**: new `materials/fix_baumler_real_equation.py` refits a SEPARATE undamped real Sellmeier,
not to the raw digitized data, but to Re(sqrt(eps_damped(lam))) of the already-validated damped
model, with each oscillator's resonance position boxed (via combinatorial box-bound search) out of
[0.213, 0.237] um (215-235nm + 2nm guard) so a pole can never land there. All 8 compositions are
now pole-free in-band. Fit quality is excellent at low Sc (9%: SH-band max|err| in n ~0.016) and
degrades at high Sc (41%: ~0.21) because the TRUE resonance sits close to/inside the band at high
composition -- tried tightening the exclusion margin, made no meaningful difference (a data/physics
limitation, not a fitting-algorithm one). `emode_equation_complex` untouched (already a good fit,
never fed to EMode directly). Updates `ScAlN_Baumler2019_sellmeier_fits.json` in place, adding a
`real_equation_fix` block per composition (method, rms/max error vs. the damped model, pole check,
a `believable` flag).

**Row 5 launched at two Sc levels, per user direction** (2026-10-13/14): rather than one run at
32% Sc, two runs targeting the two purposes user described -- "a low composition that is simply
large enough to increase the index and pull the mode up" vs. "a much higher Sc concentration...
looking for the d33 boost". 

- **LOW = 9% Sc** (`survey_config_loaded_scaln_low.py`, run `row5_loaded_scaln_low`): d33=15.8,
  d31=d15=0.84 pm/V, taken directly from Yoshioka 2021's REAL measured 10%-Sc sputtered point (9%
  is close enough that no interpolation is needed) -- the lowest-risk d33 source in this project.
  Index fit is excellent at this composition.
- **HIGH = 41% Sc** (`survey_config_loaded_scaln_high.py`, run `row5_loaded_scaln_high`):
  Baumler's highest fitted composition. d33=71.9, d31=d15=5.2 pm/V -- EXTRAPOLATED (not
  interpolated) from Yoshioka's two highest real points (28%/36%), 5 points past the highest
  actually-measured composition. Materially more at-risk than the established d33=54.6 (32%,
  interpolated BETWEEN two real points) value used elsewhere -- flagged distinctly. Index fit is
  believable but notably less accurate here (SH-band max|err| ~0.21) -- treat this run's
  phase-matching wavelengths with more skepticism than row 5 low's.

Both smoke-tested clean (no crash, ~5 min each) before committing to the full 16-geometry runs.
Launched together as a chained detached campaign (`row5_loaded_scaln_low` then
`row5_loaded_scaln_high`), same t_film/h_s/w_s grid as row 4. Per user direction: review results
first; if a single composition's run time is comfortably under ~3h, consider adding a third
("middle") composition level -- not done automatically.

**Row 4 (SiN) results** (completed before this entry): 16/16 ok, 90.3 min, 9/4436 refined
(~0.2%, known `loaded`-family window-limited-exclusion pattern). Best: TM00->TM65? @ 234.3nm, NCE
9.49 %/W/cm^2 (t_film=354/h_s=150/w_s=1000). **ALL 9 refined crossings flagged
`cerenkov_allowed_any=True`** -- the first positive Cerenkov flag in the project (every
pedestal/hybrid crossing came back False). Structural, not random: every row 3/4/5 geometry has
`etch_depth=0` (fully unetched film), meaning an extended, laterally-infinite same-material AlN
slab background always exists, bounding n_eff,pump from above and making a leaky SH channel into
that same slab close to structurally inevitable -- pedestal/hybrid's embedded topologies have no
such extended core slab. `cerenkov_run.py`'s actual driven-FDFD rate solve (to quantify whether
this is a meaningful loss channel) has not been run for any family yet.

### Row 5 results: both compositions complete (2026-10-14/15)

- **row5_loaded_scaln_low** (9% Sc): 16/16 ok, 95.3 min, 22/4520 refined (~0.5%). Best NCE 1.57
  %/W/cm^2 (TM10->TM06 @ 229.1nm) -- LOWER than row4's SiN best (9.49), despite the nonzero d33;
  low-Sc's modest index increase didn't pull the mode into a favorable overlap at this grid.
- **row5_loaded_scaln_high** (41% Sc): 16/16 ok, 113.0 min, 23/5639 refined (~0.4%). Best NCE
  **2313 %/W/cm^2** (TM00->TM66? @ 231.8nm) -- ~244x row4's SiN best. Checked every refined
  crossing's sh_edge_ratio: all comfortably below the 0.02 box-mode-artifact threshold except one
  marginal case (0.029, the 2nd-best point); the headline crossing itself is clean (0.0088). The
  scaling (~244x eta vs. ~225x expected from d33's ~15x increase squared) is consistent with a
  real chi(2) effect, not an artifact -- effective mode areas are comparable to row4's, ruling out
  an artificial over-confinement explanation. Several top crossings carry '?' (uncertain ID)
  labels, tracking with the high-Sc fit's larger in-band index error -- treat exact numbers with
  more skepticism than row 5 low's, though the qualitative "d33 boost is real and large" finding
  looks solid.

Both runs: ALL refined crossings flagged `cerenkov_allowed_any=True` (3 for 3 with row 4 now --
confirms this is a structural property of the unetched `loaded` topology, not material-specific).

**Per user's stated criterion** ("if row 5 at a single composition level is less than say 3h"):
both individual runs finished well under 3h (95.3min, 113.0min) -- a third ("middle") composition
level is now in-scope per that rule. Not launched; user said to review 2-level results first.

### Study plan restructured; row 1.2 (bare rib) + row 5.3 (middle ScAlN) approved (2026-10-14)

User: proceed with the "pure rib" idea (deferred 2026-10-13), renumbered as row 1.2 in the plan;
split row 5 into 3 explicit sub-rows (5.1/5.2/5.3, two already run). Do 1.2 and 5.3 next, then
move to rows 8/9 -- geometries for 8/9 to be discussed before launching anything there.

`build_study_plan_report.py` MATRIX updated: row 1.2 added (topology='Ridge', grouped with row 1
since it's still bare AlN even though implemented via the `Loaded` family's code with no strip),
row 5 split into 5.1 (9% Sc, done)/5.2 (41% Sc, done)/5.3 (23% Sc, next). Middle composition chosen
as 23% Sc: closest Baumler-fitted point to the low/high midpoint (9%/41%), good pole-fixed index
accuracy (SH-band max|err| ~0.056, much better than 5.2's 0.21), and its d33=44.2/d31=2.8 pm/V is
INTERPOLATED (not extrapolated) from Yoshioka's real 20%/28% points -- same low-risk treatment as
the original 32% choice, unlike 5.2's extrapolated value. MATRIX grew from 10 to 13 rows;
`page2_matrix` now paginates (added 2026-10-14) rather than cramming everything onto one page --
13 rows' status text no longer fits regardless of trimming.

Next: implement `geometry.Loaded`'s no-strip code path (row 1.2), build+launch both configs.

### Row 1.2 + row 5.3 launched (2026-10-14)

Implemented `geometry.Loaded`'s no-strip mode: `has_strip` property (`h_s > 0`), `__init__` now
requires `w_rib` explicitly when there's no strip (no `w_s` to fall back to), and every method that
touches the strip (`build`, `_masks`, `scatter_shapes`, `describe`) guards on `has_strip` rather
than assuming one exists -- `chi2_map`/`eps_fn`/`region_masks`/`bbox`/`cerenkov_regions` needed NO
changes (already degrade correctly once the strip mask is all-False/strip_chi2 is None by
default). Verified pure-Python (mask/chi2/region correctness, no EMode) and against the existing
test suite (`test_geometry.py`, all pass, no regressions) before any EMode call.

New `survey_config_rib_unloaded.py` (row 1.2): t_film {300,400,500,600,700}nm x etch_fraction
{0.5, 0.7} (etch_depth = fraction*t_film, kept PROPORTIONAL so every geometry is a similarly-shaped
rib at a different size) x w_rib=500nm fixed -- 10 geometries. New
`survey_config_loaded_scaln_mid.py` (row 5.3, 23% Sc): d33=44.2/d31=2.8 pm/V interpolated, same
t_film/h_s/w_s grid as 5.1/5.2 -- 16 geometries.

Both smoke-tested clean before the full runs: row 1.2's smoke confirmed the no-strip code path end
to end against real EMode (`describe()` correctly showed `loaded(no-strip) t=500 e=350 w_rib=500`,
2 refined crossings, no crash). Launched together as a chained detached campaign
(`row1_2_rib_unloaded` then `row5_3_loaded_scaln_mid`).

Next after these: rows 8/9 (embedded-Cerenkov) -- user wants to discuss specific geometries before
building/launching anything there.

### Row 1.2 + row 5.3 results: both complete (2026-10-14)

- **row1_2_rib_unloaded**: 10/10 ok, 85.8 min, 11/2462 refined. Best NCE 2.25 %/W/cm^2 (TM10->TM04,
  t=300/e=210, i.e. etch_fraction=0.7). Key finding: `sh_absorption_dB_per_m` exactly equals
  `sh_calibrated_dB_per_m` for every refined row -- ZERO native bulk absorption, since there's no
  strip material at all (just lossless AlN + the calibrated term). SH loss ~3 orders of magnitude
  below row 4's (7800-9600 dB/m vs ~1.5-2.8e7). Cross-validated against row1_ridge (fully etched,
  also no strip): same SH-loss range (~8800-8900 dB/m), confirming this is about absence of a
  strip, not etch depth. Peak efficiency up to 0.00376 %/W -- far above any strip-loaded row, in
  the same regime as ridge's own best (0.0129 %/W, still higher -- full etch confines tighter).
  Reinforces the existing ridge-vs-loaded finding (aln_loss_report.pdf, ~41,000x) rather than
  contradicting it. ALL 11 refined crossings Cerenkov-flagged (etch_depth < t_film for every
  geometry here too, by design -- same structural cause as rows 4/5.1/5.2).
- **row5_3_loaded_scaln_mid** (23% Sc): 16/16 ok, 145.1 min, 17/5327 refined. Best NCE 11.2
  %/W/cm^2 (TM10->TM107?, 233.2nm) -- ABOVE row 4's 9.49 and row 5.1's 1.57, but nowhere near row
  5.2's 2313. Confirms the d33 boost is NOT monotonic with Sc composition in any simple way across
  this fixed geometry grid -- it depends on whether a given geometry's specific SH mode happens to
  overlap well with the strip, which 5.2's grid hit and 5.1/5.3's apparently didn't as strongly.
  ALL 17 refined crossings Cerenkov-flagged (5th family/sub-row to show this -- structural,
  confirmed consistently).

Both rows 1.2 and 5.3 now marked done in `build_study_plan_report.py`'s MATRIX; PDF rebuilt.

**Everything from the 2026-10-14 "row 1.2 + row 5.3, then discuss 8/9" plan is now complete.**
Next: rows 8/9 (embedded-Cerenkov) -- user wants to discuss specific geometries before building.

### Cerenkov study (row 8) phase 1: composition-only angle scan (2026-10-16)

User redirected the row 8 design: skip the originally-floated "ScAlN channel embedded in blanket
AlN" geometry (Hybrid-class reuse) in favor of a REAL device question -- a ScAlN RIDGE on an
actual AlN SUBSTRATE (the out-coupling direction), motivated by fabrication reality (HexaTech-grade
AlN substrates for UV transmission are the real constraint on this working at all; MOCVD AlN caps
only grow high-purity up to ~1um before cracking; a speculative surface-structuring idea to
suppress UV guided modes entirely, not yet designed). Confirmed via code read: `cerenkov_regions()`
already treats substrate as bulk/infinite regardless of simulated thickness, so no convergence
sweep is needed for this structure at all (a real simplification vs. the embedded-shell idea).

**Implemented**: `geometry.Ridge` gained `substrate_eq_o`/`substrate_eq_e` (anisotropic, per the
existing row 10 "anisotropic AlN-substrate" decision, user direction 2026-10-12) -- registers a
second custom material distinct from the core's, reusing this project's own AlN_EQ_O/AlN_EQ_E (no
new materials data). `_substrate_material_name()` keeps `build`/`region_masks`/`cerenkov_regions`
consistent. Verified against `test_geometry.py` (no regressions) before any EMode call.

**Phase 1 ran via `survey.py`'s existing `--pumps-only` mode** (no new script) -- the Cerenkov angle
(`arccos(n_eff_pump/n_substrate_at_SH)`) is pure linear optics, needs no chi(2)/d33 and no SH
phase-matching search, so this reused `characterize_pump()`'s already-built
`cerenkov_regions()`/`cerenkov_flags()` call entirely as-is. New
`survey_config_cerenkov_scaln_angle.py`: fixed ridge geometry (h=350/w=400, the established good
range), ScAlN core swept across all 8 Baumler-fitted (pole-fixed) compositions, AlN substrate.
ScAlN core treated isotropically (Baumler doesn't resolve o/e); substrate stays properly
anisotropic. Ran `cerenkov_scaln_angle_phase1`: 8/8 ok, 7.6 min total.

**Result**: Cerenkov-into-substrate confirmed across the whole range tested. Dominant TM00[A] pump
mode's angle: ~34.2 deg flat below ~20% Sc, then drops to 32.6 deg (32% Sc) and 30.3 deg (41% Sc)
-- real movement only once the core/substrate index contrast becomes significant. The 0%-Sc point
isn't fully trustworthy (core uses Baumler's digitized AlN fit, substrate uses this project's own
ellipsometry fit -- two independent measurements of nominally the same material, so its small
nonzero contrast there is likely fit noise). Also noted: TM00[S] stays pinned at ~34.56 deg across
the ENTIRE range while TM00[A]/TE00[S] both drift -- possibly a substrate-guided (not core-guided)
mode, not yet investigated.

Next: discuss phase 2 (geometric variants) with user, informed by this trend and the fabrication
comments above.

### Cerenkov study (row 8) phase 2: per-composition kappa + substrate-thickness finding (2026-10-17)

**Methodology fixes before the real campaign**: (1) added `power_in_core` to
`characterize_pump()`/`PUMP_FIELDS` (survey.py) -- the pseudo-mode fix motivated by the TM00[S]
artifact found 2026-10-16/17. (2) `cerenkov_run.py` now filters on `power_in_core >=
MIN_CORE_FRACTION` (0.05) by default before running any FDFD solve -- excluded 68/99 (69%) of all
pump candidates found in phase 2's scan as pseudo-modes, confirming this matters a lot on an
AlN-substrate structure. (3) `cerenkov_run.py`'s CLI was missing `--config=` parsing entirely
(silently always used plain 'survey_config', generic AlN d33=4.7) -- added it; caught this by the
first real run crashing immediately with a clear KeyError (no wasted time, no bad data).

**New `survey_config_cerenkov_scaln_phase2.py`**: ridge fixed at h=350/w=400 (phase 1's baseline,
per user direction to keep geometry minimal), 8 ScAlN compositions x 3 substrate thicknesses
(500/1000/2000nm, spanning below/at/above MOCVD's ~1um practical cracking ceiling -- user comment
2026-10-16) = 24 geometries. Per-composition d33/d31 table built (23/32/41% reuse rows
5.1-5.3's exact established values; 0/6/14/17% newly interpolated, 0% from AlN's own independent
value not the Yoshioka series, 41% still the only extrapolated/AT-RISK point).

**Timing lesson** (flagged live per user's 20h-budget instruction): a single default-resolution
(d_nm=10) FDFD kappa solve appeared to take >20 minutes and was killed as a result -- turned out to
be CPU contention with the concurrently-running EMode pumps-only scan, not the solver's real cost.
Once that scan finished, the identical solve took 173s. Real cost for all 31 filtered modes: ~87
min total. Resolution-convergence check (d_nm 10/15/20/30) was NON-monotonic (1.86e-4, 4.11e-4,
6.34e-4, 1.97e-4) despite a clean energy-balance check (0.993-0.999) at every resolution -- flagged
as a precision caveat on absolute kappa values (used the standard d_nm=10 throughout regardless).

**Results**: ALL 31 solves completed, balance 0.993-0.999 throughout (energy conservation holds).
Radiation goes almost entirely into the substrate (topclad components are ~1e-32 to 1e-34 --
confirms phase 1's finding that SiO2 never satisfies the Cerenkov condition). kappa spans ~7 orders
of magnitude (2.8e-7 to 1.46 %/W/cm) across the dataset.

- **Composition**: strong, consistent increase with Sc% (best kappa per composition: 9%~4e-5,
  17%~4e-3, 23%~0.01-0.22, 32%~0.002-0.48, 41%~0.036-1.46 %/W/cm) -- as expected from phase 1's
  angle trend plus the larger d33.
- **Substrate thickness -- the headline finding, needs user input before going further**: kappa
  jumps 10-200x going from 1000nm to 2000nm substrate at the SAME composition (23%: 11x; 32%:
  202x; 41%: 40x) -- 500nm and 1000nm are close to each other, but 2000nm is dramatically higher
  at every composition where the comparison exists. This sits in direct tension with the user's
  own fab-reality comment (2026-10-16): MOCVD AlN only grows high-purity up to ~1um before
  cracking, i.e. the strongest coupling found appears specifically BEYOND the practically
  achievable thickness. Not yet understood whether this is a genuine physical effect (the radiated
  field needs real "room" in the substrate to fully develop) or partly a modeling artifact tied to
  how much AlN sits under the ridge mode's evanescent tail -- only 3 thickness points sampled, no
  intermediate (e.g. 1500nm) data point exists yet to see if the trend is a smooth ramp or a
  sudden threshold. Flagged to user rather than extending the campaign unilaterally.

Not yet committed/pushed as of this entry -- planned immediately after, per user direction
2026-10-17 ("once it is done please commit and push").

### Cerenkov study (row 8): artifact audit, 2000 nm result retracted, absorbing-core model (2026-10-19)

Review of phase 1/2 (user asked how sure we are the Cerenkov results are not modeling artifacts,
what kappa is and what drives it, and whether a thicker AlN substrate matters). Work done on the
laptop; EMode re-run of the pumps was needed for the window fix, everything else is EMode-free.

**kappa definition**: dP_SH/dz = kappa * P_pump^2 (SH power radiated per unit length per W^2 pump;
1/(W m) == %/(W cm)). Radiated power grows linearly in L (guided phase-matched SH grows as L^2:
eta*L^2 vs kappa*L, crossover L = kappa/eta). Drivers: d33^2 for TM pumps (TE pumps only use
d31/d15 -> ~100-1000x smaller), pump A_eff, the transverse wavevector k_y = k0*sqrt(n_sub^2-n_p^2)
and the Fourier overlap of the source with it, and -- the big one found below -- absorption of the
generated SH inside the ScAlN core.

**Artifacts found (phase 1/2 numbers are NOT to be used as-is)**
1. *Window clipping*: Ridge.build left window_height = h_core + 2000, so at substrate_height 2000
   the core top sat AT the window edge and the SiO2 clad was cut off. All 2000 nm pumps were solved
   without a clad; the "10-200x kappa jump at 2000 nm" was this. Fixed (Ridge.window_margin
   auto-expands; check_window() raises; <=1000 nm substrates unchanged so old fingerprints/data
   stay valid). Re-run (`cerenkov_fixwin`): bound-mode n_eff now identical at 500/1000/2000 nm
   (41% TM00: 2.2766 at all three, was 2.315 at 2000) and kappa(2000) == kappa(1000) to <1%.
2. *Unbound / slab pumps*: in a bulk AlN substrate a pump is only bound if n_eff > n_AlN(450 nm)
   (n_e = 2.186 TM, n_o = 2.111 TE). Below that EMode returns box/slab modes of the finite
   substrate layer (A_eff scales with substrate thickness; n_eff drifts run to run, e.g. 23% TM00
   2.1772 vs 2.1691 for identical geometry). cerenkov_run.py now filters on `pump_is_bound`;
   cerenkov_audit.py audits any run (phase 2: 12/99 pumps unflagged; fixwin: 23/56). Consequence:
   a bulk-AlN substrate needs Sc >~ 27.5% for a TM00 pump to be bound (27.5% marginal: 2.1935).
3. *kappa not converged in the lossless-core model*: kappa vs FDFD cell d = 15/12.5/10/7.5/5 nm
   was 0.088/0.061/0.036/0.030/0.0086 (41% TM00) and non-monotonic at 32% -- ~10x spread, with
   energy balance ~1.00 throughout (balance does not detect it). Sub-pixel (4x4 supersampled)
   masks did not fix it. Cause: SH wavelength in the core is ~72-75 nm (n_core(225) ~ 3.0-3.1) =>
   7 pts/wavelength at d = 10 and a source that nearly cancels over the 350 nm core.
4. *Lossless core*: ScAlN's fitted k(225 nm) = 0.34/0.59/0.74 at 23/32/41% Sc (intensity
   absorption length 53/30/24 nm). The FDFD built the core from the real-only equation, so the
   SH generated in the core was never absorbed. With the complex core index
   (`--core-k`, Ridge.eps_fn core_eq_complex) kappa converges: 41% TM00, d = 15/10/7.5/5 ->
   0.0319/0.0263/0.0323/0.0283 %/W/cm (+-10%); source work constant to 0.5% (24.1-24.2).
   ~99.9% of the generated SH is absorbed in the core; only a skin within ~1 absorption length of
   the core/substrate interface radiates out. Previous lossless kappa values (2.4e-3, 3.6e-2,
   1.46, ...) are superseded -- they were neither converged nor physically meaningful.

**Current best numbers** (TM00 pump, 1000 nm AlN substrate, absorbing core, d = 7.5 nm,
`cerenkov_corek_d7.5.csv`): kappa_escape = 0.046 (27.5% Sc, interpolated), 0.040 (32%), 0.032
(41%) %/W/cm. Generated SH (source work) rises ~d33^2 (7.2 -> 12.7 -> 24.2 %/W/cm) but the escaping
fraction falls (0.64% -> 0.32% -> 0.13%), so kappa_escape is nearly flat / mildly DEcreasing with
Sc -- the lossless trend (strongly increasing) was fictional. TE00 pumps: 1.4e-4..1.5e-4 (~300x
smaller); TE01 (41%) 1.5e-3. Radiation goes entirely into the substrate (top clad ~1e-35). Cerenkov
angle 30-34 deg. Sensitivity to fitted k (41% TM00, d = 7.5): k x0.25 / 0.5 / 1 / 2 ->
0.0353 / 0.0373 / 0.0323 / 0.0177 -- insensitive on the low side, -45% if k is 2x worse.
CAVEATS: k(225 nm) is an extrapolated damped-Sellmeier fit to digitized Baumler data (not a
measurement of our films); d33 at 41% is extrapolated/AT RISK; ScAlN core treated isotropic;
+-10% numerical spread; single geometry (h=350, w=400).

**Substrate thickness / purity (new FDFD options, test_cerenkov_model.py, all EMode-free)**
- Bulk AlN substrate: generation is independent of thickness (kappa(1000) == kappa(2000) to 5
  digits). Thick is NOT better; the 2000 nm "gain" was the window artifact.
- Finite AlN layer on sapphire (under_n = n_o(sapphire, 225 nm) = 1.85): SH is totally internally
  reflected (~59 deg incidence vs ~44 deg critical) and stays in the layer -- zero flux downward,
  all of it leaves laterally as slab-guided light. Fabry-Perot modulation of kappa with layer
  thickness, period ~80 nm: 0.0035..0.017 over H = 500-700 nm (~5x, absorbing core), 0.020 at
  1000 nm, 0.011 at 2000 nm (lossless core: 100x swings, 0.0005..0.10). Needs extraction (scatterer/
  grating) to be useful; a 500/1000/2000 nm scan aliases this oscillation.
- Anisotropic substrate (eps_yy = n_e^2, others n_o^2) vs scalar n_e: +4.7% (lossless core, d = 10).
- Substrate extinction k: no effect on generation at the near-field box (700 nm); it only matters
  for extraction through the wafer. Rough: radiation travels at ~30 deg to the axis, so a 0.5 mm
  wafer means ~1 mm path; 3 dB over 1 mm needs alpha <~ 30 dB/cm (k <~ 1.2e-5). The project's
  calibrated 100 dB/cm film-AlN loss would transmit only ~10% over that path.

**Not done / next**: (a) pin down ScAlN k(225 nm) for our films (kappa is skin-limited, so it also
depends on the pump field right at the core/substrate interface -- check pump export resolution);
(b) h_core / w_core sweeps (skin-limited emission suggests a *thin* ScAlN layer may lose little;
nonlinear layer only at the interface?); (c) extraction design for the finite-layer case (needs
a z-periodic 3D / 2.5D model, deferred); (d) a real intermediate composition fit near 28% instead
of the 50/50 index blend; (e) the lossy-core model for rows 5/5.x guided-SH cross-check -- the
same k(225) applies to the guided SH there.
New tools: cerenkov_audit.py, cerenkov_scan.py (thickness/resolution scans from one pump),
test_cerenkov_model.py, survey_config_cerenkov_scaln_fixwin.py (run `cerenkov_fixwin`).

### Cerenkov row 8: loss-case x d33-scenario grid, 1D validation, common figure of merit (2026-10-19, later)

User direction: ScAlN k(225 nm) cannot be measured, so track three loss cases ((a) lossless = most
optimistic, (b) Baumler fit, (c) in between) and make the lossless case identifiable; also track how
much of the optimistic d33 (Yoshioka sputtered, chosen 2026-10-12 as the "at risk" optimistic source)
is present in each result (vs. MBE/Lee 2026: d33 ~ 0, d31 enhanced).

**Bookkeeping built** (all EMode-free once pump exports exist; exports are gitignored):
- `cerenkov_scenarios.py`: loss cases = multiples of the fitted k(225) (0, 0.05, 0.1, 0.25, 0.5, 1, 2;
  0 is true lossless); d33 scenarios = `yoshioka` (working value), `frac_0.75/0.5/0.25/0` (fraction of
  Yoshioka's enhancement over AlN 4.7/0.1 kept -- the "how much optimism" knob), `mbe_like` (d33 0.3,
  d31 interpolated from the MBE table in Lee 2026).
- `cerenkov_fdfd.cerenkov_tensor` + `kappa_for`: radiated power is a quadratic form in (d33, d31, d15), so
  one factorization with 3 right-hand sides stores 3x3 matrices K (per side) and W; ANY tensor scenario
  is then exact and free (`test_cerenkov_model.py::test_tensor_matches_direct`).
- `cerenkov_cases.py` -> `runs/cerenkov_fixwin/cerenkov_cases.csv` (56 solves, d = 7.5 nm, 1000 nm AlN
  substrate, bound pumps only): per pump x loss case: K, W entries, kappa/work/escape for every d33
  scenario, plus `bias_2d_over_1d` (reliability flag, below). The core real index is the pole-fixed
  equation the pump was solved with; only k is taken from the Baumler complex fit and scaled.
- `cerenkov_fom.py` -> `cerenkov_fom.csv`: kappa -> efficiency per W with pump loss, next to the guided
  rows' best loss-limited `peak_efficiency_pct_per_W`.

**Validation of the lossy-core FDFD (new `cerenkov_1d.py`: independent 1D layered-film solver with
exact outgoing BCs, energy-conserving, Richardson-converged to <1%)**:
- `validate_cerenkov_1d_periodic.py` (2D code with periodic x == exactly 1D, so only the y-direction
  discretization is tested): 2D/1D at d = 10/7.5/5/3/2 nm:
  k=0.589 (32% fit): 0.93/0.94/0.96/0.97/0.98 (converges to 1); k=0.2: 1.22/1.13/1.17/1.13/1.15 (stalls
  ~15% high); k=0.1: 2.4/1.8/2.0/1.7/1.8; k=0: 13/6/8/6/7 (n=3.0307) and ~100 (n=3.0).
  => the fitted-k case is trustworthy (~5%); weaker loss is NOT resolvable by refining d.
- Why: the lossless escaping flux is a cancellation/resonance quantity. 1D lossless flux changes 15x for a
  1% change of film index (n=3.0 vs 3.0307) -- any sub-cell interface-position difference moves it by
  large factors. The earlier "lossless" ridge kappa (0.0365 @ d=10) was numerical noise of this kind.
- `cerenkov_1d_map.py` (slab proxy; use RATIOS only): escaping flux vs film index +-2% x thickness
  350+-15 nm, normalised to the 'fit' median. Fit: 0.87-1.15 (robust). x0.5: 0.95-1.5; x0.25: 0.5-2.0.
  x0.1/x0.05: 0.03-8 (2 orders of spread). Lossless: 1e-4 to ~15-20 (median ~1-9). x2: 0.45-0.6.
  **So lossless is not reliably "most optimistic": it is a resonance that can be ~15-20x better OR ~1e4x
  worse than the fit depending on thickness/index. The robust optimistic bound is a modest ~1.0-1.2x
  (k x0.25-0.5), unless thickness/index are tuned onto a resonance.**

**Ridge results (TM00 pump, 1000 nm AlN substrate, absorbing core, d = 7.5 nm; kappa in %/W/cm,
Yoshioka d33). Cases with bias_2d_over_1d outside ~[0.8, 1.3] are flagged unreliable (*)**

| Sc | lossless | x0.05 | x0.1 | x0.25 | x0.5 | fit | x2 |
|---|---|---|---|---|---|---|---|
| 27.5% (interp.) | 0.0081* | 0.0174* | 0.0324* | 0.0517 | 0.0552 | 0.0512 | 0.0353 |
| 32% | 0.0027* | 0.0176* | 0.0334* | 0.0476 | 0.0493 | 0.0435 | 0.0259 |
| 41% (extrap. d33) | 0.0301 | 0.0253 | 0.0304 | 0.0369 | 0.0390 | 0.0334 | 0.0181 |

TE00: 1.0e-4..1.9e-4 at all loss cases (~300x smaller); TE01 (41%): 1.6e-3 (fit). Fraction of the
generated SH that escapes at 'fit': 0.65%/0.32%/0.14% (27.5/32/41%) -- the rest is absorbed in the core.
Loss moves kappa by only +-30% from x0.25 to fit and -45% at x2; low-k values are not determinable.

**d33 optimism dominates the uncertainty (TM00 kappa at 'fit', %/W/cm; 27.5% / 32% / 41%)**:
yoshioka 0.051/0.044/0.033; frac_0.75 0.031/0.026/0.020; frac_0.5 0.015/0.013/0.0095; frac_0.25
0.0053/0.0043/0.0030; frac_0 (AlN d33) 4.6e-4/3.2e-4/1.4e-4; **mbe_like 2.1e-5/3.1e-5/3.8e-5**. i.e. ~1000x
from Yoshioka to MBE-like, versus ~2x across all loss cases. TE pumps barely care (d31-driven):
1.6e-4 (yoshioka) vs 7.7e-5 (mbe_like).

**Common figure of merit** (small-conversion, per 1 W pump, pump propagation loss included; Cerenkov
= pump-loss-limited long-device value kappa/(2a), a from pump scattering+absorption ~28 dB/cm ->
L_eff,inf ~ 0.77 mm; BEFORE extraction -- both extraction paths need z-breaking structure since
kz = n_p k0 exceeds the wavevector of air/SiO2/sapphire; guided numbers already include collection):
- guided best (window-filtered): AlN ridge 1.3e-2 %/W (d33 AlN 4.7); bare rib 3.8e-3; ScAlN-41% strip
  2.0e-6 (Yoshioka, k=fit); TiO2-loaded 8.5e-7; hybrid 4e-7; SiN-loaded 2.8e-7; ScAlN 9%/23% 1.4e-7/7.8e-8.
- Cerenkov TM00, Yoshioka d33, k=fit: 4.0e-3 / 3.4e-3 / 2.8e-3 %/W (27.5/32/41%) = ~0.2-0.3x the best
  guided (plain AlN ridge) and ~1000x every guided strip/hybrid row. With frac_0.5: ~1e-3; frac_0 (AlN
  d33): 3.6e-5/2.5e-5/1.2e-5; mbe_like: ~2-3e-6 (comparable to the best guided ScAlN strip, 1000-4000x
  below the plain AlN ridge). TE00: ~1e-5 (any d33 scenario within 2x). x0.25..x0.5 loss: +/-10% on these.
- Guided rows' own tags (cerenkov_fom.GUIDED): rows 5.x use Yoshioka d33 AND the fitted ScAlN k (their
  loss-case-(b) equivalent; lossless/x0.25 variants would need reprocessing from exports -- NOT done);
  rows 1/1.2/3/4/6 use AlN d33 4.7.

**Reading**: with the project's optimistic d33, a ScAlN-core Cerenkov device is competitive with the best
guided geometry (0.2-0.3x) before extraction and orders of magnitude above the loaded/hybrid guided
rows (whose SH loss caps them at ~10 um); if d33 enhancement does not materialize (MBE-like), it falls
~1000x and is no better than the guided ScAlN strip rows. The ScAlN loss assumption barely matters
(unless a resonance is engineered). The decisive unknowns are d33 and extraction efficiency.

**Next**: (1) h_core/w_core pump-only sweep for 32/41% to map bound-pump region and kappa; (2) reprocess
guided rows 5.x with ScAlN k x0.25 / lossless and d33 scenarios for like-for-like comparison; (3) pump loss
budget (the ~28 dB/cm pump loss is from the survey's roughness/absorption model, ScAlN k(450) from the
fit is ~1e-4 -- check); (4) extraction: z-periodic 3D unit cell, only if (1)-(3) keep Cerenkov
competitive; (5) a better-conditioned discretization (or graded mesh in the core) if the low-k / lossless
ridge value is ever needed -- not required for the fit/x0.25-x2 cases.
Tools: cerenkov_1d.py, cerenkov_1d_map.py, validate_cerenkov_1d.py (wide-film 2D), validate_cerenkov_1d_periodic.py,
cerenkov_scenarios.py, cerenkov_cases.py, cerenkov_fom.py.

### Cerenkov row 8: steps 1-3 -- geometry map, like-for-like guided comparison, pump-loss budget (2026-10-19/20)

**Step 3 (pump-loss budget, `cerenkov_pump_loss.py` -> `cerenkov_pump_loss.csv`)**: the Cerenkov figure of
merit is pump-loss-limited (L_eff,inf = 1/(2a)). Decomposition per pump: EMode roughness scattering
(assumed 2.5 nm rms sidewall) + the survey's four growth-interface defect absorption mechanisms
(Dislocations/C/Si/O, generic AlN-on-sapphire baseline, here *assumed* to apply at the ScAlN/AlN-substrate
interface; sums reproduce the stored pump_absorption_dB_per_m exactly) + **ScAlN bulk absorption at the
pump wavelength, which the Ridge family OMITS (Ridge.lossy_mask is None) although the guided ScAlN-strip
rows include it**. With the Baumler fit k(450 nm) = 0.5-2e-4 that term is 5.8e3 dB/m (32%) and 1.8e4 dB/m
(41%) at 350x400 -- larger than scattering + interface (~2.8e3 / 2.6e3). The first-pass Cerenkov figure of
merit therefore overstated efficiency by ~2.7x (27.5%), ~3.1x (32%), ~7.8x (41%). Corrected; k(450) is scaled by
the same loss-case multiplier s as the SH k. `cerenkov_fom.py` now reports (a) full budget, (b) without
ScAlN k(450) (old), (c) "low-loss fabrication" (no interface defects, scattering x0.25) with k(450) kept.
Note k(450 nm) of the Baumler fit is an absorption-tail value of a Sellmeier fit (uncertain); pump loss at 41%
comes out 140-210 dB/cm (fit) and 57-80 dB/cm (x0.25) vs the ~28 dB/cm first assumed.

**Step 2 (guided ScAlN strips under the same loss cases, `guided_loss_cases.py` ->
`runs/guided_scaln_loss_cases.csv`, CSV-only because the guided rows' field exports are on the other machine)**:
sh_absorption_dB_per_m of rows 5.x is >99% strip bulk k(225), so alpha_SH(s) = s*sh_absorption + scattering +
calibrated; pump absorption bounded two ways (A unscaled, B x s); d33 term rescaled from the stored
per-tensor-term NCEs/shares (exact for Yoshioka; reduced-d33 scenarios are LOWER BOUNDS because the AlN-core
part of the d33 term cannot be separated). s=1 reproduces the stored peaks to 1-3%. Best peak efficiency
[%/W] of the 41% strip row (Yoshioka d33, pump variant A..B): lossless 1.9..22 | x0.05 7.5e-4..8.1e-4 | x0.1 2.0e-4 |
x0.25 3.2e-5 | x0.5 8.2e-6 | fit 2.05e-6 | x2 5.1e-7 (23% and 9% strips are 10-30x lower). **Guided efficiency scales
~1/s^2 with ScAlN loss; the Cerenkov device is nearly insensitive.** Crossover with the best Cerenkov geometry
(below) is at s ~ 0.015-0.04 (k(225) ~ 0.01-0.03 at 41%, absorption length >~ 1 um): Cerenkov wins over the guided
ScAlN-strip rows for every loss case except nearly lossless ScAlN.

**Step 1 (h_core x w_core sweep, `survey_config_cerenkov_scaln_hw.py`, run `cerenkov_hw`, 40 geometries)**:
Bound-pump region (TM00, n_eff > n_e(AlN,450) and core power >= 0.5): 41% Sc bound for every geometry tested
(h 200-450, w 300-800); 32% Sc TM00 unbound for h=200 at w<=400, h=250/300 at w=300 and h=300 at w=300 (only TE00 binds
there). Cerenkov kappa [%/W/cm] for the TM00 pump, Yoshioka d33, fitted k (d=10 nm; 2D/1D bias 0.90-0.93, i.e. trustworthy):

| h \ w (41%) | 300 | 400 | 600 | 800 |
|---|---|---|---|---|
| 200 | 0.159 | 0.169 | 0.125 | 0.098 |
| 250 | 0.127 | 0.096 | 0.066 | 0.050 |
| 300 | 0.073 | 0.050 | 0.033 | 0.025 |
| 350 | 0.042 | 0.027 | 0.017 | 0.013 |
| 450 | 0.017 | 0.0096 | 0.0055 | 0.0040 |

(32%: same trend, peak 0.095 at h=200 w=600; x0.25 loss: 41% peaks at 0.297 (h=200, w=400), bias 1.00.)
**kappa rises ~17x going from h=450 to h=200 and with narrower width -- consistent with skin-limited emission: a
thinner core means a larger fraction of the generated SH is within an absorption length of the substrate interface.**
Best pump-loss-limited efficiency eff_inf [%/W] per 1 W pump, TM00, Yoshioka d33, BEFORE extraction:
fit: 2.9e-3 (32%, h200 w600), 2.4e-3 (41%, h200 w300); x0.25: 8.0e-3 (32%), 9.3e-3 (41%, h200 w300) -- ~7x the
350x400 baseline and ~0.7x the best plain guided AlN ridge (1.3e-2 %/W, d33 = 4.7). By d33 scenario (best over the
sweep, fit): yoshioka 2.9e-3 | frac_0.5 8.6e-4 | AlN-like 2.2e-5 | mbe_like 2.4e-6 (TM00); TE00 (d31-driven) wins when d33 is
not enhanced: mbe_like 9.2e-6 vs 2.4e-6, yoshioka 2.0e-5. (Only TM00 @ fit/x0.25 and TE00 @ fit were run for the
sweep; d = 10 nm; the lossless / x<=0.1 cases are not resolvable by this solver, see earlier entry.)

**Conclusions / what would change them**: (1) Against the *guided ScAlN-strip* rows Cerenkov is 3e2-1e3x better at the
fitted loss and stays ahead down to k(225) ~ 1% of the fit -- so if ScAlN loss at 225 nm is anywhere near the Baumler
fit, the Cerenkov route is the better way to use a ScAlN core. (2) Against the plain guided AlN ridge it is ~0.2x (fit)
to ~0.7x (x0.25) with optimistic d33, before extraction, and ~1e3x worse if d33 enhancement does not materialize
(MBE-like) -- d33 is the decisive unknown, then extraction efficiency, then pump loss (fabrication: the "low-loss
fabrication" variant is +2-4x), then ScAlN loss (weak). (3) Best geometry is a THIN core (h ~200-250 nm), where the
pump is still bound at 41% Sc (n_eff 2.19-2.28) -- but at the edge of binding and with the extrapolated d33 at 41%.
Still open: extraction design (z-periodic 3D), reduced-d33 guided numbers are lower bounds, the ScAlN k(450 nm) fit
tail, interface-defect applicability to a ScAlN/AlN-substrate interface, and TE/TM10 pumps / lossless resonance
engineering in the sweep.
Tools added: cerenkov_pump_loss.py, guided_loss_cases.py, survey_config_cerenkov_scaln_hw(.py/_smoke.py); cerenkov_fom.py updated.

### Cerenkov row 8: does it stack up? decision matrix + bandwidth / tolerance (2026-10-20)

User: d33 and the Baumler loss curves will not be resolved soon, so drive to caveated conclusions; and
the Cerenkov channel's very wide SH bandwidth is an attraction. Added: x2-loss sweep for TM00 (all 36 bound
geometries), `cerenkov_bw_215..235` (EMode pump solves + FDFD at SH 215/220/225/230/235 for four geometries),
`cerenkov_bandwidth.py`, `runs/cerenkov_decision_matrix.csv`.

**Decision matrix** (best Cerenkov geometry over the h x w sweep, full pump-loss budget, before extraction, vs the
best guided alternative in the same scenario; guided = max(plain AlN ridge 1.29e-2 %/W, ScAlN-strip rows rescaled to
the same loss/d33 case -- lower bounds for reduced d33)):

| d33 case | loss x0.25 | fit | x2 |
|---|---|---|---|
| yoshioka | 9.3e-3 (0.72x best guided) | 2.9e-3 (0.23x) | 8.7e-4 (0.07x) |
| frac_0.5 | 2.6e-3 (0.20x) | 8.6e-4 (0.07x) | 2.6e-4 (0.02x) |
| AlN-like d33 | 6.0e-5 (5e-3x) | 2.2e-5 (2e-3x) | 6.5e-6 (5e-4x) |
| mbe_like (TE00 wins) | 9.2e-6 (7e-4x) | 9.2e-6 | 9.2e-6 |

(%/W per 1 W pump; TE00 was only run at 'fit' so its x0.25/x2 entries reuse the fit value.) Best guided is always the plain AlN
ridge (peak, perfectly phase matched, d33 = 4.7). **Versus the guided ScAlN-strip rows Cerenkov wins by 16x-2000x in every
corner.** It never beats the plain guided ridge at the ridge's single ideal operating point.

**Bandwidth** (the ideal-operating-point comparison above ignores it):
- Cerenkov kappa(SH wavelength) [%/W/cm, fit, Yoshioka]: 41% h200 w400: 0.099/0.129/0.169/0.217/0.261 at 215/220/225/230/235 nm
  (x2.6 over the window, monotonic, no cutoff); 41% h350 w400: 0.013..0.055 (x4); x0.25 loss: 0.17..0.34 (x2.0, peaks ~230 nm).
  So the acceptance is >= the 20 nm SH (>= 40 nm pump) scanned window, with kappa changing by 1.3-4x across it. Limits: (i) the
  thinnest cores stop binding the pump on the long-wavelength side (41% h200 w300 unbound from SH ~228 nm: n_eff 2.188 -> 2.179 <
  n_e(AlN) = 2.183; 32% h200 w600 core-power falls below 0.5 at 230+), i.e. thin cores trade bandwidth for peak kappa (~13-20 nm SH);
  h200 w400 and thicker cores cover the whole window. (ii) d33 held constant vs wavelength (no dispersion data); ScAlN k(lambda)
  is included (it falls with wavelength, which is why kappa rises).
- Guided phase matching (estimate from bulk AlN group-index mismatch dn_g ~ 2.4 between 225 and 450 nm; waveguide dispersion not
  included): FWHM(pump) = 0.221 lambda_p^2 /(L dn_g) = 0.015 nm for L = 1.29 mm (0.007 nm at the SH), 0.19 nm at 0.1 mm, 1.9 nm
  at 10 um, 19 nm at 1 um. The PM wavelength moves ~0.22 nm (SH) per nm of film thickness (pipeline TM04 fits) => fixed-wavelength
  pumping needs ~0.03 nm thickness uniformity for the 1.3 mm ridge. Expected efficiency of the best guided ridge with a FIXED
  pump wavelength vs thickness error sigma_h: 0.05 nm -> 4.8e-3 %/W; 0.5 nm -> 4.8e-4; 2 nm -> 1.2e-4; 5 nm -> 4.8e-5 (peak 1.29e-2
  only if every device's pump is tuned). Pulsed pumps: a 1 ps pulse (0.3 nm) uses ~6% of the guided acceptance, 100 fs (3 nm) ~0.6%;
  Cerenkov accepts the whole spectrum. Short guided devices (the loaded/hybrid rows, L_eff ~ 1-10 um) are broad (2-20 nm) but sit at
  1e-7..1e-6 %/W. Cerenkov kappa is smooth in geometry (~1%/nm in h, ~0.1%/nm in w), so +-5 nm fabrication error costs ~5%.

**Caveated conclusions**
1. Against every other geometry that has an ScAlN strip/core, loaded, or hybrid structure, a ScAlN-core Cerenkov ridge is better by
   >=16x in every d33 x loss corner we can define (typically 10^2-10^3x), before extraction.
2. Against the plain guided AlN ridge: 0.2-0.7x at its ideal tuned operating point if d33 enhancement is real (Yoshioka), 0.02-0.07x at half
   the enhancement, ~1e-3x if it is not. But once the pump is fixed-wavelength (any real fab spread, thickness error >~0.5 nm) or pulsed, the
   ridge's expected efficiency falls to ~5e-5..5e-4 %/W, which Cerenkov equals or beats with d33 enhancement >= ~25% of Yoshioka's and
   loses to only if d33 enhancement is absent (AlN-like: ~2e-5..6e-5; MBE-like: ~9e-6 via TE00).
3. Cerenkov's value proposition is therefore robustness/bandwidth (no phase matching, pulsed or broadband pump, +-nm fabrication tolerance), not
   peak efficiency; it is strongest if ScAlN enhancement is real, and no better than the best guided option otherwise.
4. Everything is before extraction (kz = n_p k0 exceeds air/SiO2/sapphire; needs z-periodic structure or a bevel), and the pump-loss
   budget (28-210 dB/cm incl. ScAlN k(450)) is the largest single lever after d33.
Open: extraction study; a measured ScAlN k(450 nm) and d33 vs wavelength; guided-mode (not bulk) group indices for the guided bandwidth; TE
pumps across the sweep; lossless-resonance engineering.

### 2026-10-29 -- SH-loss assumption: scattering-vs-wavelength models and guided-efficiency sensitivity
The 100 dB/cm SH loss in the efficiency model is NOT measured; the working rule of thumb (from Wei, previous design engineer) is
Loss_SH = 5-10 x Loss_pump (scattering ~ 1/lambda^2..3). What was checked (scripts: compute_scattering_reference.py,
compute_scattering_models_vs_lambda.py, plot_scattering_models.py, plot_loss_overview.py, plot_dispersion.py, guided_sh_loss_ratio.py):
- EMode-native (em.scattering) roughness scattering of the fundamental TM mode of ridge 350x400 vs wavelength (sidewall rms 2.5 nm, Lc 50 nm):
  peaks ~350 nm (8.5 dB/cm) and FALLS to 4.6 dB/cm at 220 nm (k0*Lc >~ 1 suppresses the roughness spectrum). Lc scan: 225 nm, Lc 20/50/150 ->
  6.7/4.9/2.0 dB/cm; sigma^2 scaling (rms /2 -> x0.27). Payne-Lacey adaptation (loss_vs_dimensions/scattering_model.py, uncalibrated) rises mildly
  toward the UV: 220/450 nm = x1.5 (Lc 50), x4.5 (Lc 10), x6.2 (Lc 2, ~lambda^-2.5); EMode: x0.58 / x1.65 / x2.3 (~lambda^-1.1). The two disagree on
  the UV trend; cause not diagnosed (candidate: boundary-field/normal-E treatment). Neither shows lambda^-4.
- TM04 (the phase-matched SH mode) tracked by field overlap from 230 nm: guided only for 220-245 nm (n_eff 2.18 -> 1.84, below sapphire by
  ~250 nm; leaky/erratic beyond, track lost >385 nm). TM04(220-240 nm)/TM00(450 nm) scattering ratio (constant 2.5 nm rms): EMode 8.9-9.5x
  (Lc 2), 4.0-4.2x (Lc 10), 1.9-2.5x (Lc 50); Payne-Lacey 6.5-8.3 / 5.6-6.6 / 3.6-4.2. The rule's 5-10x needs Lc <~ 3-10 nm in EMode.
- Guided efficiency vs Loss_SH/Loss_pump (alpha_SH = r*alpha_pump + material term; runs/guided_sh_loss_ratio.csv). The AlN ridge as run has
  r = 5.4 (SH 106 dB/cm vs pump 19.6 dB/cm); best peak 1.29e-2 %/W (as run) -> 1.8e-2 (r=5) -> 6.9e-3 (r=10) -> 2.3e-3 (r=20); r=2: 5.2e-2.
  Bare rib: 3.8e-3 as run -> 2.0e-3 (r=5) -> 7.4e-4 (r=10). Strip rows (3-6) are unaffected (SH loss set by strip material k at 225 nm).
  Cerenkov best (Yoshioka d33, before extraction) 9.2e-3 (k x0.25) / 2.9e-3 (fit) %/W overtakes the guided AlN ridge once r >~ 8 (x0.25) / r >~ 18
  (fit); the guided strips stay 10^2-10^3 x below Cerenkov for any r. Conclusions 2 above therefore carry an extra, unmeasured axis (r).

### 2026-12-08 -- one shared loss baseline (GL03-matched absorption, sigma 2.0 nm); manuals; loss_studies rename

Decisions with the user: (1) `loss_vs_dimensions/` renamed `loss_studies/`; (2) the "matched to GL03" absorption set (Drive doc
'Loss Model (9-2026, monarch)' > Actual Inputs Used) is canonical for BOTH loss_studies and `survey_config.py`; (3) survey sidewall roughness
2.5 -> 2.0 nm (changes every geometry fingerprint: older runs are kept, never resumed); (4) the Payne-Lacey calibration is fit only on the
common geometries (h<=400, w<=800 nm; 44 of 105 points: sidewall 0.859, R2 0.996; top/bottom 1.309); the all-points fit (0.922/1.302) is kept as
a dated backup. (5) The user leans toward treating the new baseline as an "annealed GL03" model -- risks listed in MANUAL.md section 9.
GL04 + Liu validations re-run on the new settings (EMode 1.0.4, BRENT2): at 350 nm wide GL04 450 nm model 16.5 dB/cm vs 26.0 +- 4.2 as-grown
(GL03 post-anneal 20.0 +- 6.4); wide guides 5.3 vs 25.4 dB/cm; wavelength trend still flat; Liu over-predicted 1.4-3.5x (was 2.2-5.3x).
The loss_model.CASES gl04_* presets are STALE (fit to the old baseline; indicative refit chi2 ~143 vs 0.44) and the 100 dB/cm SH calibration
would need ~+25-29% under the new pump loss (estimate, ridge h350/w500). Old-baseline validation results are kept as
runs/*_2026-11-03_old_baseline.csv and runs/gl04_validation_2026-12-08_sigma2.5_newbaseline.csv. New: MANUAL.md here and in loss_studies/.


### 2026-12-08 (later) -- three reference loss cases
loss_model.CASES replaced: asgrown_gl04 (bulk film loss term C=22.9 dB/cm*Gamma, abs x0.66, scat x0, p=3.24; chi2 0.37 on 7 GL04 points), gl03_best_inhouse (baseline unchanged), best_published_liu (baseline x0.40). Old presets -> STALE_CASES. GL04 loss is ~25 dB/cm and width-independent (depends on assumed 14.5 dB coupling); sidewall scattering bounded <~0.4x baseline. GL03 id5.2 is a known-defective device (excluded). Central case renamed gl03_best_inhouse (best material made; no causal claim about annealing; per-device drops don't grow with length, re-polish confounded). SH loss still to be set as 5-10x pump per case. Still to do: rerun tm10_vs_tm00_loss_cases / ridge efficiency under the three cases; rebuild reports.

### 2026-12-08 (later) -- shared code package `emode_common/`
Created `emode_common/` at the repo root (installed with `pip install -e .`, pyproject.toml): emode_helpers (from phase_matching_pipeline), emode_export / absorption_model / scattering_model (from loss_studies), geometry / shg_physics / loss_model (from the survey), plus NEW baseline.py (the one canonical GL03-matched absorption set + roughness; survey_config, plot_loss_vs_dimensions and the sweep now read it) and plotting.py (palette/style/dispersion helpers moved out of build_assumptions_report). All cross-folder sys.path hacks removed; literature_study scripts no longer import survey code. Verified: test_survey/test_geometry/test_shg_physics/test_plot_crossing + loss_model self-test pass; md5 of survey_config SETTINGS (and 840_420, ridge_sweep configs) identical before/after, so geometry fingerprints are unchanged; 23 survey modules import; 4 literature scripts run from /tmp. phase_matching_pipeline/reference keeps its own standalone emode_helpers copy.

### 2026-12-08 (later) -- baseline CORRECTED: the GL03-matched set was wrong in the first version

The first 2026-12-08 baseline was copied from the Nov deck table / Drive doc "Actual Inputs Used" (sigma 2.0 nm, alpha0 = X/4, exp shapes, L 15-20). Plotting the three loss cases against GL03 straight-guide data (27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm) showed the model gave 31 / 17 / 7. The Drive sheet "Loss Model (9-2026, monarch) Charts" holds the model columns that DID match; fitting them with the current code gave sidewall sigma 1.05 nm and absorption x2.33 (interface) / x1.30 (sidewall), and a screenshot of the matching code gave the exact set: sigma_sidewall 1.0 nm; dislocations exp 2000/40, C step 3500/50, Si step 3500/50, O step 5000/50, oxidation exp 2000/40, contamination step 2000/40, damage 0/50. It reproduces the sheet to 0.2 dB/cm (h = 340/380/600). emode_common/baseline.py, survey_config, loss_studies and the Dev notebook now use it. Re-validated with EMode: GL04 12 + 10 extra + Liu 4 cases (old sigma-2.0 CSVs kept as *_decktable). Survey geometry (h 350): 27.1 / 19.0 / 12.6 dB/cm vs GL03 27.0 / 20.1 / 13.4. Cases refit: asgrown_gl04 = scat x0, abs x0.50, C 20.4, p 3.29 (chi2 0.33); scat_hi = 0.3 / 0.39 / 21.6 / 3.29; best_published_liu = x0.47 (model/measured 0.65 / 1.56 / 0.98, TM 0.35); gl03_best_inhouse = baseline. No survey run has been re-solved at sigma 1.0 yet. Open: SH 100 dB/cm inversion to redo (pump loss 14.5 vs 15.8 at the ridge device, so the drift is small); literature out/ files and old slides still embed old-baseline numbers.

2026-12-08 (evening): asgrown_gl04 changed to scattering x1 (chosen, not fitted), absorption x0.15, C 24.5 dB/cm, p 3.31 (chi2 0.42); the scale-0 fit and the asgrown_gl04_scat_hi variant were dropped. Profile: scattering x0..x1.5 all fit (chi2 0.33-0.54), x2 fits worse (2.4); lowering C does not allow more scattering (C=15 -> chi2 4.6). Brent: "much of this is guesswork" -- the case is a modelling choice.
