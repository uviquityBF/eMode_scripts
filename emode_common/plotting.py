"""Shared plotting helpers (moved here from shg_mode_survey/build_assumptions_report.py so the survey and the
literature study use one copy): the colour palette, matplotlib style, n/k equation evaluators, axis styling,
pump/SH band shading, and the materials-dispersion data used by the loss charts.

NOTE: importing this module applies the house matplotlib style (plt.rcParams.update below), exactly as importing
build_assumptions_report did before. Material fit files are read from <repo>/shg_mode_survey/materials/ (found
relative to this package, so it works from any working directory as long as the package is installed with
`pip install -e .` from the repo root).
"""
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from emode_common import geometry as geo

MATERIALS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'shg_mode_survey', 'materials')

INK, INK_MUTED, INK_FAINT = '#161a2e', '#5c6180', '#9094ad'
BORDER = '#dcdfeb'
ACCENT = '#5b3df0'
WARN = '#c9680e'

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9, 'text.color': INK, 'axes.edgecolor': BORDER,
    'axes.labelcolor': INK_MUTED, 'xtick.color': INK_MUTED, 'ytick.color': INK_MUTED,
    'axes.grid': True, 'grid.color': BORDER, 'grid.linewidth': 0.6, 'axes.axisbelow': True,
    'figure.facecolor': 'white', 'savefig.facecolor': 'white',
})


def eval_n(eq, lam_nm):
    """Local stand-in for geo.eval_index_equation -- that function's restricted eval(eq,
    {'__builtins__': {}}, ...) was found to intermittently raise KeyError('__import__') when
    called many times in sequence within this script (reproducible, but root cause not pinned
    down -- doesn't reproduce in a minimal snippet, only here). Not worth risking a change to the
    shared geometry.py function used throughout the live EMode pipeline over a plotting script's
    quirk, so this local copy just uses real builtins instead of an empty restricted set."""
    x = lam_nm / 1000.0
    return float(np.real(eval(eq, {'__builtins__': __builtins__, 'np': np}, {'x': x})))


def eval_k(eq, lam_nm):
    x = lam_nm / 1000.0
    return float(np.imag(eval(eq, {'__builtins__': __builtins__, 'np': np}, {'x': x})))


def style_ax(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.spines['left'].set_color(BORDER)
    ax.spines['bottom'].set_color(BORDER)


def shade_bands(ax):
    ax.axvspan(215, 235, color='#eda100', alpha=0.10, lw=0)
    ax.axvspan(430, 470, color='#2a78d6', alpha=0.08, lw=0)


def precompute_dispersion_data():
    """All equation evals happen here (using the local eval_n/eval_k helpers above, not
    geo.eval_index_equation -- see that function's note), before any plotting starts."""
    lam_core = np.linspace(200, 500, 400)
    n_o = [eval_n(geo.AlN_EQ_O, l) for l in lam_core]
    n_e = [eval_n(geo.AlN_EQ_E, l) for l in lam_core]
    sinx = json.load(open(os.path.join(MATERIALS_DIR, 'SiNx_Beliaev2022_sellmeier_fit.json')))
    tio2 = json.load(open(os.path.join(MATERIALS_DIR, 'TiO2_Siefke2016_sellmeier_fit.json')))
    sinx_n = [eval_n(sinx['emode_equation_real'], l) for l in lam_core]
    sinx_k = [eval_k(sinx['emode_equation_complex'], l) for l in lam_core]
    tio2_n = [eval_n(tio2['emode_equation_real'], l) for l in lam_core]
    tio2_k = [eval_k(tio2['emode_equation_complex'], l) for l in lam_core]

    sc = json.load(open(os.path.join(MATERIALS_DIR, 'ScAlN_Baumler2019_sellmeier_fits.json')))
    lam_sc = np.linspace(207, 500, 400)
    fractions = sorted(sc['fits'].keys(), key=float)
    sc_curves = []
    for frac in fractions:
        fit = sc['fits'][frac]
        n = [eval_n(fit['emode_equation_real'], l) for l in lam_sc]
        k = [eval_k(fit['emode_equation_complex'], l) for l in lam_sc]
        sc_curves.append((frac, n, k))

    aln_meas = pd.read_csv(os.path.join(MATERIALS_DIR, 'AlN_AM187_LT6_measured_nk.csv'))

    # Equivalent k of geo.SH_ABSORPTION_CALIBRATED_DB_PER_CM (flat 100 dB/cm) -- what's ACTUALLY
    # used for SH-band loss when geom.params['sh_absorption_calibrated'] is set (see survey.py's
    # bulk_absorption_loss). Only meaningful/applied in the SH band (215-235nm) -- plotted only
    # there, not extrapolated across lam_core like the other curves.
    lam_sh_only = np.linspace(215.0, 235.0, 50)
    sh_cal_k = [geo.k_from_loss_dB_per_m(geo.sh_absorption_calibrated_dB_per_m(l), l) for l in lam_sh_only]

    return {
        'lam_core': lam_core, 'n_o': n_o, 'n_e': n_e, 'sinx_n': sinx_n, 'sinx_k': sinx_k,
        'tio2_n': tio2_n, 'tio2_k': tio2_k, 'lam_sc': lam_sc, 'sc_curves': sc_curves, 'sc_meta': sc,
        'aln_meas': aln_meas, 'lam_sh_only': lam_sh_only, 'sh_cal_k': sh_cal_k,
    }
