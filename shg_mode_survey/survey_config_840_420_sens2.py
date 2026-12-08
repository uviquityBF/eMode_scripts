"""Follow-up to survey_config_840_420_sens.py: sidewall angle 0 gave no crossing inside 400-440 nm (it moves beyond 440 nm), so scan sw = 0, 2.5, 7.5 deg at w=520 over 400-480 nm."""
from survey_config_840_420_sens import SETTINGS as _S, _b

SETTINGS = {**_S, 'lambda_sh_min': 400.0, 'lambda_sh_max': 480.0}
VARIANTS = {'sw0': {'sidewall_angle': 0.0}, 'sw2.5': {'sidewall_angle': 2.5}, 'sw7.5': {'sidewall_angle': 7.5}}
GEOMETRIES = [('ridge', {**_b, **v}) for v in VARIANTS.values()]
