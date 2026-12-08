"""SHG 840 nm -> 420 nm on the standard ridge (h~350 nm), TM00 pump only, up to 50 SH modes, w = 250-1000 nm.

AlN dispersion: NOT the survey default (literature fit, tuned to 215-470 nm; its n_e RISES beyond ~600 nm, wrong at 840 nm).
Uses the extended-range fit (300-1700 nm) of AM171 (GL04 wafer, 9 positions averaged) from the ellipsometry_data repo:
materials/aln_fits_extended_range.json, key 'AM171 new model 2.4.26 | 300-1700 nm' (rms 0.0005 o / 0.0007 e). Valid only 300-1700 nm.

Loss terms are tuned for 450/225 nm and are not meaningful here -- read phase-matching width and NCE only.
"""
import json
import os

import numpy as np

from survey_config import SETTINGS as _BASE

_FIT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'materials', 'aln_fits_extended_range.json')))[
    'AM171 new model 2.4.26 | 300-1700 nm']

SETTINGS = {**_BASE,
            'lambda_sh_min': 400.0, 'lambda_sh_max': 440.0, 'lambda_step': 1.0,     # pump 800-880 nm (smoke at w=500 found TM-like crossing just below 410 nm)
            'num_pump_tm': 1, 'num_pump_te': 0,                                      # TM00 only
            'num_sh_modes': 50, 'num_sh_refine_modes': 12}

GEOMETRIES = [('ridge', {'h_core': 350.0, 'w_core': float(w), 'core_eq_o': _FIT['eq_o'], 'core_eq_e': _FIT['eq_e']})
              for w in np.arange(250.0, 1000.1, 50.0)]
SMOKE = [g for g in GEOMETRIES if g[1]['w_core'] == 500.0]
