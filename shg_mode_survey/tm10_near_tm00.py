"""Per ridge geometry: TM00 -> TM04 reference row, then TM10 -> (any SH mode) rows whose SH phase-matching
wavelength lies within TOL nm of the reference (the 'TM10 could masquerade as / add to the TM00 peak' hypothesis).
EMode-free: reads stored crossings.csv of the ridge runs. Writes runs/tm10_near_tm00.csv and prints tables.
Usage: python tm10_near_tm00.py [tol_nm=1.5] [h=350]"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = ['row1_ridge_v1', 'row1_ridge_v1_wide_window', 'trial_grid', 'wide_window', 'row1_ridge']
TOL = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5
H = float(sys.argv[2]) if len(sys.argv) > 2 else 350.0
REF_SH = 'TM04'
WMIN, WMAX = 400.0, 700.0
MIN_REL = 0.02   # hide candidates below this fraction of the reference NCE

fr = []
for r in RUNS:
    p = os.path.join(HERE, 'runs', r, 'crossings.csv')
    if os.path.exists(p):
        d = pd.read_csv(p); d['run'] = r; fr.append(d)
d = pd.concat(fr, ignore_index=True)
d = d[(d.family == 'ridge') & d.status.isin(['refined', 'screened'])]
pr = d.params.apply(json.loads)
d['h'] = pr.apply(lambda q: q['h_core']); d['w'] = pr.apply(lambda q: q['w_core'])
d = d[(d.h == H)]
ref = d.status == 'refined'
d['sh'] = np.where(ref, d.sh_label, d.sh_label_screen.fillna(d.sh_label))
d['nce'] = np.where(ref, d.eta_pct_per_W_cm2, d.eta_screen_pct_per_W_cm2)
d['lam'] = np.where(ref & d.wavelength_sh_corrected.notna(), d.wavelength_sh_corrected, d.wavelength_sh)
_bf = lambda c: d[c].fillna(0.0) if c in d.columns else 0.0   # bulk film loss columns exist only after 2026-12-08
d['sh_loss_dBcm'] = (d.sh_scattering_dB_per_m + d.sh_absorption_dB_per_m + _bf('sh_bulk_film_loss_dB_per_m')) / 100.0
d['pump_loss_dBcm'] = (d.pump_scattering_dB_per_m + d.pump_absorption_dB_per_m + _bf('pump_bulk_film_loss_dB_per_m')) / 100.0
d['peak'] = d.peak_efficiency_pct_per_W
d['edge'] = d.sh_edge_ratio.fillna(d.sh_edge_ratio_screen)
d = d[d.pump_label.isin(['TM00', 'TM10']) & d.nce.notna()]
# dedupe identical (w,pump,sh,lam) across runs, prefer refined
d = d[(d.w >= WMIN) & (d.w <= WMAX)]
d['rank_run'] = d.run.map({r: i for i, r in enumerate(RUNS)})
d['is_ref'] = (d.status == 'refined').astype(int)
d = d.sort_values(['is_ref', 'rank_run'], ascending=[False, True])   # refined first, then preferred run
d['lam'] = d.lam.round(2)
d['_k'] = d.lam.round(1)
d = d.drop_duplicates(['w', 'pump_label', '_k', d.nce.map(lambda v: float('%.2g' % v)).name]) if False else d
d['_nk'] = d.nce.map(lambda v: float('%.2g' % v))
d = d.drop_duplicates(['w', 'pump_label', '_k', '_nk'])              # same crossing seen by several runs / labels
cols = ['pump_label', 'sh', 'lam', 'nce', 'peak', 'sh_loss_dBcm', 'pump_loss_dBcm', 'edge', 'status']
out = []
for w, g in d.groupby('w'):
    g = g[g.edge.isna() | (g.edge <= 0.02)]
    t0 = g[(g.pump_label == 'TM00') & (g.sh == REF_SH)].sort_values('nce', ascending=False)
    if t0.empty:
        print(f'\nw={w:.0f}: no TM00->{REF_SH} crossing'); continue
    r0 = t0.iloc[0]
    rows = [dict(role='REF TM00', **{c: r0[c] for c in cols})]
    c = g[(g.pump_label == 'TM10') & ((g.lam - r0.lam).abs() <= TOL + 1.5)].copy()
    c['dlam'] = c.lam - r0.lam
    c = c[c.nce >= MIN_REL * r0.nce]
    for _, q in c.sort_values('dlam', key=abs).iterrows():
        rows.append(dict(role='TM10 near' if abs(q.dlam) <= TOL else 'TM10 (<= %.1f nm)' % (TOL + 1.5),
                         **{k: q[k] for k in cols}))
    t = pd.DataFrame(rows)
    t['dlam_nm'] = t.lam - r0.lam
    t['nce_rel_ref'] = t.nce / r0.nce
    t['peak_rel_ref'] = t.peak / r0.peak if pd.notna(r0.peak) and r0.peak else np.nan
    t['w_nm'] = w
    out.append(t)
    print(f'\n=== h={H:.0f}  w={w:.0f} nm   (TM10 within +-{TOL} nm of TM00->{REF_SH} @ {r0.lam:.2f} nm; pump {2*r0.lam:.1f} nm) ===')
    print(t.drop(columns=['w_nm']).to_string(index=False, float_format=lambda x: f'{x:.3g}'))
res = pd.concat(out)
res.to_csv(os.path.join(HERE, 'runs', 'tm10_near_tm00.csv'), index=False)
