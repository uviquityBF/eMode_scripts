"""Charts for the 840->420 nm study -> runs/840_420_charts/*.png (EMode-free; reads stored runs + ellipsometry_data raw tables).
 a_dispersion_fit_vs_previous.png  new AM171 extended-range fit vs previous (literature) AlN equation vs raw data
 b_nce_840_420_vs_450_225.png      NCE of TM00->TM20 (840->420) vs TM00->TM04 (450->225) vs width
 c_crossing_maps.png               n_eff(lambda_SH) tracks vs pump n_eff, several widths (+ the 450->225 reference)
 d_pm_wavelength_vs_width.png      lambda_SH(w) with 420 nm target
 e_sensitivity.png                 shift of the crossing wavelength / equivalent width error per variation (if ridge_840_420_sens exists)
"""
import glob
import json
import os

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'runs', '840_420_charts')
os.makedirs(OUT, exist_ok=True)
ELLIPS = os.path.join(HERE, '..', '..', 'ellipsometry_data')
FIT = json.load(open(os.path.join(HERE, 'materials', 'aln_fits_extended_range.json')))['AM171 new model 2.4.26 | 300-1700 nm']
OLD_O = '(1+2.8032/(1-0.015287/x**2)+0.36335/(1-0.036095/x**2)-33508000/(1+367200000/x**2))**0.5'
OLD_E = '(1+0.017061/(1-0.043855/x**2)+3.1976/(1-0.022642/x**2)-57269000/(1-74226000/x**2))**0.5'
C_NEW, C_OLD, C_RAW, C_TM, C_TE, C_2 = '#1b6ca8', '#d1495b', '#555555', '#1b6ca8', '#e08a1e', '#2a9d8f'
plt.rcParams.update({'font.size': 10, 'axes.grid': True, 'grid.alpha': 0.25, 'axes.spines.top': False, 'axes.spines.right': False})


def ev(eq, x):
    return np.sqrt(np.maximum(eval(eq[:-len('**0.5')], {}, {'x': x}), 1e-6))


def load_runs(*names):
    fr = []
    for r in names:
        d = pd.read_csv(os.path.join(HERE, 'runs', r, 'crossings.csv'))
        d['run'] = r
        fr.append(d)
    d = pd.concat(fr, ignore_index=True)
    pr = d.params.apply(json.loads)
    d['w'] = pr.apply(lambda q: q['w_core'])
    d['h'] = pr.apply(lambda q: q['h_core'])
    d['lam'] = d.wavelength_sh_corrected.fillna(d.wavelength_sh)
    d['nce'] = d.eta_pct_per_W_cm2.fillna(d.eta_screen_pct_per_W_cm2)
    d['sh'] = d.sh_label.fillna(d.sh_label_screen)
    return d


# ---------------------------------------------------------------- (a) dispersion
def chart_a():
    files = sorted(glob.glob(os.path.join(ELLIPS, 'raw_data', 'AM171 new model 2.4.26', '*nk.txt')))
    arrs = [np.loadtxt(f, skiprows=2, usecols=(0, 1, 2, 3, 4)) for f in files]
    wl = arrs[0][:, 0]
    raw = {'o': np.array([a[:, 1] for a in arrs]), 'e': np.array([a[:, 3] for a in arrs])}
    x = np.linspace(0.30, 1.70, 600)
    fig, ax = plt.subplots(2, 2, figsize=(12, 7.5), gridspec_kw={'height_ratios': [2.2, 1]}, sharex='col')
    for j, (key, nm, eqn, eqo) in enumerate((('o', 'ordinary (n_o)', FIT['eq_o'], OLD_O),
                                             ('e', 'extraordinary (n_e)', FIT['eq_e'], OLD_E))):
        a, b = ax[0, j], ax[1, j]
        m, s = raw[key].mean(0), raw[key].std(0)
        a.fill_between(wl / 1000, m - s, m + s, color=C_RAW, alpha=0.25, lw=0, label='measured AM171, 9 positions (mean $\\pm$ sd)')
        a.plot(wl / 1000, m, color=C_RAW, lw=1)
        a.plot(x, ev(eqo, x), color=C_OLD, lw=2, label='previous fit (literature form, tuned 215-470 nm)')
        a.plot(x, ev(eqn, x), color=C_NEW, lw=2, label='NEW fit, 300-1700 nm (AM171)')
        for lam, t in ((0.42, 'SH 420'), (0.84, 'pump 840')):
            a.axvline(lam, color='k', ls=':', lw=1)
            a.text(lam, 0.02, t, rotation=90, va='bottom', ha='right', fontsize=8, transform=a.get_xaxis_transform())
        a.set_ylim(1.95 if key == 'o' else 2.0, 2.4 if key == 'o' else 2.5)
        a.set_title(f'AlN {nm}')
        a.set_ylabel('refractive index')
        if j == 0:
            a.legend(fontsize=8, loc='upper right')
        im = np.interp(x * 1000, wl, m)
        b.plot(x, ev(eqo, x) - im, color=C_OLD, lw=2)
        b.plot(x, ev(eqn, x) - im, color=C_NEW, lw=2)
        b.axhline(0, color='k', lw=0.8)
        b.set_ylim(-0.12, 0.2)
        b.set_ylabel('fit $-$ measured mean')
        b.set_xlabel('wavelength ($\\mu$m)')
        for lam in (0.42, 0.84):
            b.axvline(lam, color='k', ls=':', lw=1)
    fig.suptitle('AlN dispersion: new extended-range fit vs the previous equation (previous n_e rises beyond ~0.6 $\\mu$m)')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'a_dispersion_fit_vs_previous.png'), dpi=160)
    plt.close(fig)


# ---------------------------------------------------------------- (b) NCE comparison
def chart_b(d840):
    ref = pd.read_csv(os.path.join(HERE, 'runs', 'tm10_near_tm00.csv'))
    ref = ref[ref.role == 'REF TM00']
    t20 = d840[(d840.sh == 'TM20') & (d840.pump_label == 'TM00')].sort_values('w')
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
    a = ax[0]
    a.plot(ref.w_nm, ref.nce, 'o-', color=C_2, lw=2, ms=7, label='450 $\\to$ 225 nm: TM00 $\\to$ TM04 (best crossing per width)')
    a.plot(t20.w, t20.nce, 's-', color=C_NEW, lw=2, ms=7, label='840 $\\to$ 420 nm: TM00 $\\to$ TM20')
    for _, r in t20.iloc[::2].iterrows():
        a.annotate(f'{r.lam:.0f} nm', (r.w, r.nce), textcoords='offset points', xytext=(0, 8), ha='center', fontsize=7, color=C_NEW)
    for _, r in ref.iterrows():
        a.annotate(f'{r.lam:.0f} nm', (r.w_nm, r.nce), textcoords='offset points', xytext=(0, -13), ha='center', fontsize=7, color=C_2)
    a.set_xlabel('ridge width (nm), h = 350 nm')
    a.set_ylabel('NCE (%/W/cm$^2$), lossless')
    a.set_yscale('log')
    a.set_title('Normalized conversion efficiency vs width')
    a.legend(fontsize=8)
    a.text(0.02, 0.03, 'labels = SH phase-matching wavelength', transform=a.transAxes, fontsize=7)
    b = ax[1]
    w0 = 520.0
    r840 = float(np.interp(w0, t20.w, t20.nce))
    r225 = float(np.interp(w0, ref.w_nm, ref.nce))
    vals = [r225, r840]
    bars = b.bar(['450 $\\to$ 225 nm\nTM00 $\\to$ TM04', '840 $\\to$ 420 nm\nTM00 $\\to$ TM20'], vals, color=[C_2, C_NEW], width=0.5)
    for bb, v in zip(bars, vals):
        b.text(bb.get_x() + bb.get_width() / 2, v, f'{v:.1f}', ha='center', va='bottom', fontsize=11)
    b.set_ylabel('NCE (%/W/cm$^2$)')
    b.set_title(f'At w = {w0:.0f} nm (450$\\to$225 value interpolated): ratio {r840 / r225:.1f}$\\times$')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'b_nce_840_420_vs_450_225.png'), dpi=160)
    plt.close(fig)


# ---------------------------------------------------------------- (c) crossing maps
def trace(run, w, h=350.0):
    g = pd.read_csv(os.path.join(HERE, 'runs', run, 'geometries.csv'))
    for _, r in g.iterrows():
        q = json.loads(r.params)
        if q['w_core'] == w and q['h_core'] == h and r.status == 'ok':
            for d in (run, 'trial_grid', 'wide_window'):      # row1_ridge_v1's traces still live under its former name
                p = os.path.join(HERE, 'runs', d, 'traces', r.fingerprint + '.npz')
                if os.path.exists(p):
                    return np.load(p)
    return None


def panel(a, z, title, d=None, ylim=None):
    l = z['lambda_sh']
    pn = z['pump_n']
    sn = z['sh_n']
    te = np.nan_to_num(z['sh_te'], nan=0.5)
    for i in range(sn.shape[0]):
        a.plot(l, sn[i], color=C_TE if np.nanmean(te[i]) > 0.5 else C_TM, lw=1, alpha=0.8)
    for k in range(pn.shape[0]):
        a.plot(l, pn[k], 'k--', lw=2)
    a.plot(l, z['n_guided_cutoff'], color='0.5', lw=1.5, ls='-.')
    if d is not None:
        for _, r in d.iterrows():
            a.plot(r.lam, r.n_eff_sh, '*', color='crimson', ms=14, mec='k', zorder=5)
    a.set_title(title, fontsize=9)
    a.set_xlabel('SH wavelength (nm)')
    a.set_ylabel('n$_{eff}$')
    if ylim:
        a.set_ylim(*ylim)


def chart_c(d840):
    pan = [('ridge_840_420', 450.0), ('ridge_840_420', 500.0), ('ridge_840_420_fine', 520.0), ('ridge_840_420', 550.0),
           ('ridge_840_420', 700.0), ('ridge_840_420', 1000.0)]
    fig, ax = plt.subplots(2, 4, figsize=(17, 8))
    k = 0
    for run, w in pan:
        z = trace(run, w)
        if z is None:
            continue
        a = ax.flat[k]
        k += 1
        dd = d840[(d840.w == w) & (d840.status == 'refined')]
        panel(a, z, f'840$\\to$420 nm map, w = {w:.0f} nm, h = 350', dd, (1.70, 2.02))
    rz = trace('row1_ridge_v1', 500.0)
    if rz is None:
        rz = trace('row1_ridge', 500.0)
    if rz is not None:
        a = ax.flat[k]
        k += 1
        dr = load_runs('row1_ridge_v1')
        dr = dr[(dr.w == 500) & (dr.h == 350) & (dr.status == 'refined') & (dr.pump_label == 'TM00')]
        panel(a, rz, '450$\\to$225 nm reference map, w = 500 nm', dr, (1.76, 2.2))
    from matplotlib.lines import Line2D
    la = ax.flat[k]
    la.axis('off')
    la.legend(handles=[Line2D([], [], color=C_TM, label='SH modes, TM-like'), Line2D([], [], color=C_TE, label='SH modes, TE-like'),
                       Line2D([], [], color='k', ls='--', lw=2, label='pump n$_{eff}$ at $2\\lambda_{SH}$ (TM00 in 840 panels; several pumps in the 225 panel)'),
                       Line2D([], [], color='0.5', ls='-.', label='guided cutoff (max clad/substrate index)'),
                       Line2D([], [], marker='*', color='crimson', mec='k', ls='', ms=12, label='refined phase match')],
              loc='center', fontsize=10)
    for a in ax.flat[k + 1:]:
        a.axis('off')
    fig.suptitle('Wavelength-dependent dispersion crossing maps: phase matching where an SH track meets the pump line (above the cutoff)')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'c_crossing_maps.png'), dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- (d) lambda_PM vs width
def chart_d(d840):
    t = d840[(d840.sh == 'TM20') & (d840.pump_label == 'TM00') & (d840.status == 'refined')].sort_values('w')
    fit = np.polyfit(t.w, t.lam, 1)
    w420 = (420 - fit[1]) / fit[0]
    fig, a = plt.subplots(figsize=(7, 4.6))
    a.plot(t.w, t.lam, 'o', color=C_NEW, ms=8, label='refined TM00 $\\to$ TM20 crossings')
    ww = np.linspace(t.w.min() - 5, t.w.max() + 5, 50)
    a.plot(ww, np.polyval(fit, ww), color=C_NEW, alpha=0.6)
    a.axhline(420, color='k', ls=':')
    a.plot([w420], [420], '*', color='crimson', ms=16, mec='k', label=f'420 nm at w = {w420:.1f} nm')
    a.set_xlabel('ridge width (nm), h = 350 nm')
    a.set_ylabel('SH phase-matching wavelength (nm)')
    a2 = a.secondary_yaxis('right', functions=(lambda v: 2 * v, lambda v: v / 2))
    a2.set_ylabel('pump wavelength (nm)')
    a.set_title(f'd$\\lambda_{{SH}}$/dw = {fit[0]:.3f} nm/nm  (pump {2 * fit[0]:.2f} nm/nm)')
    a.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'd_pm_wavelength_vs_width.png'), dpi=160)
    plt.close(fig)
    return fit[0]


# ---------------------------------------------------------------- (e) sensitivity
def chart_e(slope, d840):
    import importlib
    base = d840[(d840.w == 520) & (d840.sh == 'TM20') & (d840.status == 'refined')].iloc[0]
    rows = [dict(variant='baseline (h350, sw5)', lam=float(base.lam), nce=float(base.nce))]
    for run, cfgname in (('ridge_840_420_sens', 'survey_config_840_420_sens'), ('ridge_840_420_sens2', 'survey_config_840_420_sens2')):
        if not os.path.exists(os.path.join(HERE, 'runs', run, 'crossings.csv')):
            continue
        sc = importlib.import_module(cfgname)
        s = load_runs(run)
        s = s[(s.sh == 'TM20') & (s.status == 'refined')]
        for name, (fam, prm) in zip(sc.VARIANTS, sc.GEOMETRIES):
            m = s[s.params.apply(lambda t: (lambda q: q['h_core'] == prm['h_core'] and q['sidewall_angle'] == prm.get('sidewall_angle', 5.0)
                                            and q['core_eq_e'] == prm['core_eq_e'] and q['core_eq_o'] == prm['core_eq_o'])(json.loads(t)))]
            if len(m):
                rows.append(dict(variant=name, lam=float(m.lam.iloc[0]), nce=float(m.nce.iloc[0])))
            else:
                rows.append(dict(variant=name + ' (no crossing in window)', lam=np.nan, nce=np.nan))
    r = pd.DataFrame(rows).iloc[1:].reset_index(drop=True)
    r = r[~r.variant.str.contains('no crossing') | ~r.variant.str.replace(' (no crossing in window)', '', regex=False).isin(r.variant)]
    r = r.dropna(subset=['lam']).reset_index(drop=True)
    r['dlam'] = r.lam - base.lam
    r['dw_equiv'] = -r.dlam / slope
    r['dnce_pct'] = 100 * (r.nce / base.nce - 1)
    r.to_csv(os.path.join(OUT, 'sensitivity_table.csv'), index=False)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.3))
    y = np.arange(len(r))
    ax[0].barh(y, r.dlam, color=[C_NEW if v > 0 else C_OLD for v in r.dlam])
    ax[0].set_yticks(y, r.variant)
    ax[0].axvline(0, color='k')
    ax[0].set_xlabel(f'shift of SH phase-matching wavelength at w = 520 nm (nm); baseline {base.lam:.2f} nm')
    for yy, v, we in zip(y, r.dlam, r.dw_equiv):
        ax[0].text(v, yy, f' {v:+.1f} nm  (= {we:+.0f} nm width)', va='center', fontsize=8)
    ax[0].set_title('Crossing shift (width equivalent = width change that restores 420 nm)')
    ax[1].barh(y, r.dnce_pct, color='0.55')
    ax[1].set_yticks(y, r.variant)
    ax[1].axvline(0, color='k')
    ax[1].set_xlabel('NCE change (%)')
    ax[1].set_title(f'NCE change (baseline {base.nce:.1f} %/W/cm$^2$)')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'e_sensitivity.png'), dpi=160)
    plt.close(fig)
    print(r.round(3).to_string(index=False))
    sw = {0.0: 'sw0', 2.5: 'sw2.5', 7.5: 'sw7.5', 10.0: 'sw10'}
    pts = [(5.0, base.lam, base.nce)] + [(a, float(r[r.variant == n].lam.iloc[0]), float(r[r.variant == n].nce.iloc[0]))
                                         for a, n in sw.items() if (r.variant == n).any()]
    pts.sort()
    pa = np.array(pts)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].plot(pa[:, 0], pa[:, 1], 'o-', color=C_NEW, lw=2)
    ax[0].axhline(420, color='k', ls=':')
    ax[0].set_xlabel('sidewall angle (deg from vertical)')
    ax[0].set_ylabel('SH phase-matching wavelength (nm)')
    ax[0].set_title('w = 520 nm (bottom), h = 350 nm: crossing vs sidewall angle')
    ax[1].plot(pa[:, 0], pa[:, 2], 's-', color='0.35', lw=2)
    ax[1].set_xlabel('sidewall angle (deg)')
    ax[1].set_ylabel('NCE (%/W/cm$^2$)')
    ax[1].set_title('NCE vs sidewall angle')
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'f_sidewall_angle.png'), dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    d = load_runs('ridge_840_420', 'ridge_840_420_fine')
    d = d[d.status == 'refined']
    chart_a()
    chart_b(d)
    chart_c(d)
    slope = chart_d(d)
    chart_e(slope, d)
    print('wrote', sorted(os.listdir(OUT)))
