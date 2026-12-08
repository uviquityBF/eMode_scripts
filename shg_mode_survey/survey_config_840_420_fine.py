"""Fine width scan around the TM00->TM20 crossing found by survey_config_840_420 (w=500 -> 407.0 nm, w=550 -> ~440.5 nm): w = 510-540 nm, same settings."""
import numpy as np
from survey_config_840_420 import SETTINGS, GEOMETRIES as _G  # noqa: F401

_p = _G[0][1]
GEOMETRIES = [('ridge', {**_p, 'w_core': float(w)}) for w in (510.0, 520.0, 530.0, 540.0)]
