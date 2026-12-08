"""The ONE canonical loss baseline, shared by loss_studies and shg_mode_survey (decided 2026-12-08).

Pump-band absorption: the "matched to GL03" mechanism set (Drive doc "Loss Model (9-2026, monarch) Summary &
Results" > Actual Inputs Used; alpha0 is written there as X/4). Sidewall roughness: sigma 2.0 nm, Lc 50 nm
(sidewall); 0.3 nm, 10 nm (top/bottom). Evidence level: only C and O impurities have literature anchors; Si
impurities and the three sidewall mechanisms are engineering placeholders. It matches GL03 post-anneal at 350 nm
wide but predicts far less than GL04 as-grown for wide guides -- see shg_mode_survey/MANUAL.md section 9 and
loss_model.CASES for the three reference cases built on top of it.

Change the baseline HERE and both deliverables follow. (Note: roughness is part of the survey's geometry
fingerprint, so changing it makes every survey geometry look new; the absorption list is not.)

alpha0 [dB/m] is the local absorption coefficient at the interface/sidewall; L [nm] the penetration depth;
'localization' is 'interface' or 'sidewall'; 'shape' is 'exp' or 'step'.
"""
import copy

ROUGHNESS_RMS_NM = [2.0, 0.3]            # [vertical (sidewall), horizontal (top/bottom)]
CORRELATION_LENGTH_NM = [50.0, 10.0]

_CANONICAL_PUMP_ABSORPTION = [
    {'name': 'Dislocations (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 1.0e4 / 4, 'L': 40.0},
    {'name': 'C impurities (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 1.5e4 / 4, 'L': 20.0},
    {'name': 'Si impurities (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 1.0e4 / 4, 'L': 20.0},
    {'name': 'O impurities (growth interface)', 'localization': 'interface', 'shape': 'exp', 'alpha0': 2.0e4 / 4, 'L': 20.0},
    {'name': 'Oxidation ingress (sidewall)', 'localization': 'sidewall', 'shape': 'exp', 'alpha0': 2.0e4 / 4, 'L': 20.0},
    {'name': 'Sidewall contamination (Si)', 'localization': 'sidewall', 'shape': 'step', 'alpha0': 1.5e4 / 4, 'L': 15.0},
    {'name': 'Sidewall damage', 'localization': 'sidewall', 'shape': 'exp', 'alpha0': 0.0e4 / 4, 'L': 50.0},
]


def pump_absorption_mechanisms():
    """A fresh (safe to edit) copy of the canonical 7-mechanism pump absorption set."""
    return copy.deepcopy(_CANONICAL_PUMP_ABSORPTION)


def roughness_rms_nm():
    return list(ROUGHNESS_RMS_NM)


def correlation_length_nm():
    return list(CORRELATION_LENGTH_NM)
