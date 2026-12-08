"""Plot the three reference pump-loss cases (lines) against measured GL03 / GL04 loss (points).

    python plot_loss_cases_vs_data.py        ->  slides/loss_cases_vs_width.png, slides/loss_cases_vs_wavelength.png

Model values: runs/gl04_validation.csv (baseline components at h = 350 nm, 12 solved cases: 4 widths x 3 wavelengths)
rescaled to each case with loss_model.rescale_baseline_totals -- no EMode needed. Lines are shape-preserving (PCHIP) curves through the solved points (also runs/gl04_validation_dense.csv, if present).
Measured values: GL03 post-anneal straight-guide loss 27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm (supplied by Brent 2026-12-08,
assumed 13 dB coupling). GL04 straight-guide totals minus an assumed 14.5 +- 1 dB coupling over 0.3 cm (error bar = the 1 dB / 0.3 cm
coupling uncertainty only); cutback slopes and GL03 from the 2026-11-17 cutback fits (MANUAL section 9).
"""
import csv, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from emode_common import loss_model as lm

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = [('asgrown_gl04', 'asgrown_gl04 (pessimistic)', 'k'),            # colour = lot: GL04 black, GL03 red, published (Liu) teal
         ('gl03_best_inhouse', 'gl03_best_inhouse (central)', '#c0392b'),
         ('best_published_liu', 'best_published_liu (optimistic)', '#2a9d8f')]
rows = []
for fn in ('gl04_validation.csv', 'gl04_validation_dense.csv'):      # the dense file adds extra widths / wavelengths (validate_dense_loss_curves.py)
    f = os.path.join(HERE, 'runs', fn)
    if os.path.exists(f):
        rows += [r for r in csv.DictReader(open(f)) if r.get('total_dB_per_cm')]
import numpy as np
from scipy.interpolate import PchipInterpolator


def smooth(xs, ys, logx=False, n=200):
    """Shape-preserving (PCHIP) curve through the solved points; no overshoot between them."""
    xs, ys = np.array(xs, float), np.array(ys, float)
    t = np.log(xs) if logx else xs
    g = np.linspace(t.min(), t.max(), n)
    return (np.exp(g) if logx else g), PchipInterpolator(t, ys)(g)


def model(case, wl, widths=None):
    pts = []
    for r in rows:
        w, l = float(r['width_nm']), float(r['wavelength_nm'])
        if l == wl if widths is None else (w == widths):
            pts.append((w, l, lm.rescale_baseline_totals(lm.CASES[case], float(r['scattering_dB_per_cm']),
                                                         float(r['absorption_dB_per_cm']), float(r['power_fraction_core']), l)))
    return sorted(pts)


def style(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.grid(alpha=.25)


# ---- 1: loss vs width at 450 nm ----------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.2, 6.4))
for c, lab, col in CASES:
    p = model(c, 450.0)
    gx, gy = smooth([x[0] for x in p], [x[2] for x in p], logx=True)
    ax.plot(gx, gy, '-', color=col, lw=2.2, label=lab)
w4, m4 = [250, 350, 700, 1200], [29.5, 27.9, 25.7, 25.4]
ax.errorbar(w4, m4, yerr=1 / 0.3, fmt='o', color='k', ms=7, capsize=3, label='GL04 as-grown: straight-guide totals\n(error bar = 1 dB coupling uncertainty only)')
ax.errorbar([350], [26.0], yerr=[4.2], fmt='D', mfc='white', color='k', ms=7, capsize=3, label='GL04 as-grown: cutback slope (350 nm)')
ax.plot([250, 350, 700], [27.0, 20.1, 13.4], 's', color='#c0392b', ms=8, label='GL03 post-anneal: straight-guide totals\n(implied by an assumed 13 dB coupling; no error bars)')
ax.errorbar([325], [20.0], yerr=[6.4], fmt='s', color='#c0392b', ms=8, capsize=3, label='GL03 post-anneal: cutback slope (350 nm, offset left)')
ax.errorbar([325], [32.3], yerr=[7.2], fmt='s', mfc='white', color='#c0392b', ms=8, capsize=3, label='GL03 pre-anneal: cutback slope (350 nm)')
ax.set_xscale('log'); ax.minorticks_off(); ax.set_xticks([250, 350, 500, 700, 1200]); ax.set_xticklabels(['250', '350', '500', '700', '1200'])
ax.set_xlabel('waveguide width [nm]  (h = 350 nm, TM00, 450 nm)'); ax.set_ylabel('pump loss [dB/cm]'); ax.set_ylim(0, 40)
ax.set_title('Reference loss cases vs measured loss: width dependence'); style(ax)
ax.legend(fontsize=8, loc='upper center', bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'slides', 'loss_cases_vs_width.png'), dpi=200); plt.close(fig)

# ---- 2: loss vs wavelength, 350 nm wide --------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.2, 6.4))
for c, lab, col in CASES:
    p = model(c, None, widths=350.0)
    gx, gy = smooth([x[1] for x in p], [x[2] for x in p])
    ax.plot(gx, gy, '-', color=col, lw=2.2, label=lab)
ax.errorbar([450, 532, 635], [26.0, 17.3, 7.8], yerr=[4.2, 4.6, 3.7], fmt='D', mfc='white', color='k', ms=7, capsize=3,
            label='GL04 as-grown: cutback slope')
ax.errorbar([450], [20.0], yerr=[6.4], fmt='s', color='#c0392b', ms=8, capsize=3, label='GL03 post-anneal: cutback slope (450 nm only)')
ax.errorbar([450], [32.3], yerr=[7.2], fmt='s', mfc='white', color='#c0392b', ms=8, capsize=3, label='GL03 pre-anneal (450 nm only)')
ax.set_xlabel('wavelength [nm]  (w = 350 nm, h = 350 nm, TM00)'); ax.set_ylabel('pump loss [dB/cm]'); ax.set_ylim(0, 40)
ax.set_xticks([450, 532, 635]); ax.set_title('Reference loss cases vs measured loss: wavelength dependence'); style(ax)
ax.legend(fontsize=8, loc='upper center', bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, 'slides', 'loss_cases_vs_wavelength.png'), dpi=200); plt.close(fig)
print('saved slides/loss_cases_vs_width.png, slides/loss_cases_vs_wavelength.png')
