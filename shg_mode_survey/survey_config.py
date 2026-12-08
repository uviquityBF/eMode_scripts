"""Settings + geometry list for survey.py. Edit freely; changing anything that affects results
changes each geometry's fingerprint, so those geometries are recomputed on the next run
(absorption mechanisms are excluded from the fingerprint -- they're cheap to reprocess from the
exported fields).
"""

import numpy as np

SETTINGS = {
    # SH window and scan
    'lambda_sh_min': 215.0,          # [nm]
    'lambda_sh_max': 235.0,          # [nm]
    'lambda_step': 1.0,              # [nm] SH scan step (tracking needs ~<= 1 nm)
    'pump_points': 5,                # pump wavelengths solved across the window (then interpolated)
    # modes
    'num_pump_tm': 3,                # lowest-order TM-like pump modes kept
    'num_pump_te': 2,                # lowest-order TE-like pump modes kept (d31/d15 channels)
    'num_pump_candidates': 6,        # modes solved per symmetry class when picking pumps
    'num_sh_modes': 30,              # SH modes per step, nearest the pumps' n_eff
    'num_sh_refine_modes': 12,       # SH modes solved when re-identifying at a crossing
    'sh_window_margin': 0.10,        # warn if the SH n_eff span doesn't cover pumps +/- this
    'pump_group_span': 0.10,         # pumps within this n_eff spread share one SH solve per step
    # refinement (re-solve at the crossing + losses + field export) for the best screened ones
    'refine_top_n': 8,               # per geometry
    'refine_min_nce_pct': 0.01,      # [%/W/cm^2] don't refine below this screened NCE
    # a crossing whose screened SH field hasn't decayed to this fraction of its own peak by the
    # simulation window's edge is a window/box-mode artifact (quantized by the window's hard
    # walls, not real lateral confinement -- see shg_physics.lateral_edge_ratio), excluded from
    # refine_top_n's candidate pool so the refine budget isn't spent on it. Same default as
    # summarize_run.py's MAX_SH_EDGE_RATIO, which independently re-checks at full refined
    # resolution as a second pass -- found 2026-10-05 after a sweep's reported best crossing
    # (NCE 293 %/W/cm^2) turned out to be exactly this; see PLAN.md.
    'max_sh_edge_ratio': 0.02,
    # numerics
    'resolution': 10.0,              # [nm] x and y
    # roughness (EMode-native scattering), [vertical (sidewall), horizontal (top/bottom)]
    'roughness_rms': [2.0, 0.3],     # [nm]  sidewall sigma 2.0 since 2026-12-08 (was 2.5), matching loss_studies and the GL03-matched absorption set; NOTE roughness is in the geometry fingerprint, so older runs (solved at 2.5) are not reused
    'correlation_length': [50.0, 10.0],  # [nm]
    # chi(2), pm/V (PLAN.md tensor table); d_ref is used for A_SHG
    'd_tensors_pm': {'AlN': {'d33': 4.7, 'd31': 0.1, 'd15': 0.1}},
    'd_ref_material': 'AlN',
    # post-processed absorption [dB/m in-layer alpha0, nm lengths].
    # PUMP: CANONICAL GL03-matched set, adopted 2026-12-08 so the survey and loss_studies use ONE absorption model
    # (Drive doc 'Loss Model (9-2026, monarch) Summary & Results' > Actual Inputs Used; alpha0 written there as X/4; identical to
    # loss_studies/plot_loss_vs_dimensions.MECHANISMS). Before this the survey used an interface-only baseline (2000 exp/40,
    # 3500 step/50, 3500 step/50, 5000 step/50; no sidewall terms) -- kept in git history; its GL04 validation is in
    # runs/gl04_validation_2026-11-03_old_baseline.csv. NOTE: the gl04_asgrown / target_anneal_* presets in loss_model.CASES were
    # fit against THAT old baseline (absorption_scale 2.3 etc.) and are not valid for this set until refit.
    # Sidewall roughness was changed from 2.5 to 2.0 nm on 2026-12-08 to match (the GL03-matched set was tuned at sigma 2.0).
    # That changes every geometry's fingerprint, so runs solved earlier at 2.5 are kept but never resumed/skipped.
    # SH: unknown at 225 nm yet, so none.
    'pump_absorption_mechanisms': [
        {'name': 'Dislocations (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 1.0e4 / 4, 'L': 40.0},
        {'name': 'C impurities (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 1.5e4 / 4, 'L': 20.0},
        {'name': 'Si impurities (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 1.0e4 / 4, 'L': 20.0},
        {'name': 'O impurities (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 2.0e4 / 4, 'L': 20.0},
        {'name': 'Oxidation ingress (sidewall)', 'localization': 'sidewall', 'shape': 'exp', 'alpha0': 2.0e4 / 4, 'L': 20.0},
        {'name': 'Sidewall contamination (Si)', 'localization': 'sidewall', 'shape': 'step', 'alpha0': 1.5e4 / 4, 'L': 15.0},
        {'name': 'Sidewall damage', 'localization': 'sidewall', 'shape': 'exp', 'alpha0': 0.0e4 / 4, 'L': 50.0},
    ],
    'sh_absorption_mechanisms': [],
    # Optional extra loss switches (see loss_model.py); ABSENT = the model exactly as before. Not part of the
    # geometry fingerprint. Example:
    # 'loss_model': {'bulk_film_loss': {'enabled': True, 'C_dB_per_cm': 5.0, 'p': 4.0, 'bands': ('pump',)},
    #                'absorption_lambda': {'p': 2.0, 'lam_ref_nm': 450.0}, 'scattering_scale': 1.0},
}

# (family, params) -- Step 1: existing ridge only.
GEOMETRIES = [('ridge', {'h_core': 350.0, 'w_core': 400.0})]

# A wider trial grid (used by run name 'row1_ridge_v1', formerly 'trial_grid', via
# survey_config_grid.py if desired -- superseded 2026-10-13 by survey_config_ridge_sweep.py):
TRIAL_GRID = [('ridge', {'h_core': float(h), 'w_core': float(w)})
              for h in (300.0, 350.0, 400.0) for w in np.arange(300.0, 801.0, 100.0)]
