"""Sensitivity of the TM00->TM20 840->420 nm crossing at the nominal geometry (h=350, w=520, sidewall 5 deg, AM171 fit) to height,
sidewall angle and AlN n_e/n_o dispersion offsets. One geometry per variation, window 400-440 nm, 30 SH modes (crossing is mode #3).
Offsets are applied as '+c' on the index (n = (...)**0.5 + c)."""
from survey_config_840_420 import SETTINGS as _S, GEOMETRIES as _G

SETTINGS = {**_S, 'num_sh_modes': 30}
_b = {**_G[0][1], 'w_core': 520.0}


def _off(eq, c):
    return f"({eq})+{c}" if c >= 0 else f"({eq}){c}"


VARIANTS = {
    'h340': {'h_core': 340.0}, 'h360': {'h_core': 360.0},
    'sw0': {'sidewall_angle': 0.0}, 'sw10': {'sidewall_angle': 10.0},
    'ne+0.004': {'core_eq_e': _off(_b['core_eq_e'], 0.004)}, 'ne-0.004': {'core_eq_e': _off(_b['core_eq_e'], -0.004)},
    'no+0.001': {'core_eq_o': _off(_b['core_eq_o'], 0.001)}, 'no-0.001': {'core_eq_o': _off(_b['core_eq_o'], -0.001)},
}
GEOMETRIES = [('ridge', {**_b, **v}) for v in VARIANTS.values()]
