"""The ONE canonical loss baseline, shared by loss_studies and shg_mode_survey.

CORRECTED 2026-12-08 (second time). The set below is the code as it stood when Brent matched the model to the GL03
post-anneal straight-guide losses (27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm wide; Drive sheet "Loss Model
(9-2026, monarch) Charts"): sidewall sigma = 1.0 nm (Lc 50 nm), top/bottom 0.3 nm / 10 nm, and the mechanism values
below (read from a screenshot of that code). It reproduces the sheet's model columns at h = 340, 380 and 600 nm to
within 0.2 dB/cm. The first version of this module was copied from the deck's "Final parameters" table (sigma 2.0 nm,
alpha0 written as X/4, exp shapes, L 15-20 nm); that table is NOT what produced the match, and it predicts about half
the measured GL03 loss at 700 nm wide.

Evidence level: only C and O impurities have literature anchors; Si impurities and the three sidewall mechanisms are
engineering placeholders. The set is tuned to ONE lot (GL03 post-anneal) and under-predicts GL04 as-grown for wide
guides -- see shg_mode_survey/MANUAL.md section 9 and loss_model.CASES for the three reference cases built on it.

Change the baseline HERE and both deliverables follow. (Note: roughness is part of the survey's geometry
fingerprint, so changing it makes every survey geometry look new; the absorption list is not.)

alpha0 [dB/m] is the local absorption coefficient at the interface/sidewall; L [nm] the penetration depth;
'localization' is 'interface' or 'sidewall'; 'shape' is 'exp' or 'step'.
"""
import copy

ROUGHNESS_RMS_NM = [1.0, 0.3]            # [vertical (sidewall), horizontal (top/bottom)]
CORRELATION_LENGTH_NM = [50.0, 10.0]

_CANONICAL_PUMP_ABSORPTION = [
    {'name': 'Dislocations (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 0.20e4, 'L': 40.0},
    {'name': 'C impurities (growth interface)', 'localization': 'interface', 'shape': 'step', 'alpha0': 0.35e4, 'L': 50.0},
    {'name': 'Si impurities (growth interface)', 'localization': 'interface', 'shape': 'step', 'alpha0': 0.35e4, 'L': 50.0},
    {'name': 'O impurities (growth interface)', 'localization': 'interface', 'shape': 'step', 'alpha0': 0.50e4, 'L': 50.0},
    {'name': 'Oxidation ingress (sidewall)', 'localization': 'sidewall', 'shape': 'exp', 'alpha0': 0.20e4, 'L': 40.0},
    {'name': 'Sidewall contamination (Si)', 'localization': 'sidewall', 'shape': 'step', 'alpha0': 0.20e4, 'L': 40.0},
    {'name': 'Sidewall damage', 'localization': 'sidewall', 'shape': 'exp', 'alpha0': 0.0, 'L': 50.0},
]


def pump_absorption_mechanisms():
    """A fresh (safe to edit) copy of the canonical 7-mechanism pump absorption set."""
    return copy.deepcopy(_CANONICAL_PUMP_ABSORPTION)


def roughness_rms_nm():
    return list(ROUGHNESS_RMS_NM)


def correlation_length_nm():
    return list(CORRELATION_LENGTH_NM)
