"""For each geometry trace in a run: closest approach of any SH mode's n_eff to the pump n_eff (TM00 pump), per mode, EMode-free.
Reports dn = n_sh - n_pump at the window ends and linear-extrapolated zero-crossing wavelength for modes that approach within 0.03.
Usage: python dn_trace_report.py <run_name>"""
import glob, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
run = sys.argv[1]
g = pd.read_csv(os.path.join(HERE, 'runs', run, 'geometries.csv'))
for _, r in g.iterrows():
    p = os.path.join(HERE, 'runs', run, 'traces', r.fingerprint + '.npz')
    if not os.path.exists(p): continue
    w = json.loads(r.params)['w_core']
    z = np.load(p); l = z['lambda_sh']
    if z['sh_n'].shape[0] == 0 or z['pump_n'].size == 0: print(f'w={w:.0f}: no guided pump/SH tracks (pump n_guided cutoff?)'); continue
    d = z['sh_n'] - z['pump_n'][0][None, :]; te = z['sh_te']
    print(f'w={w:.0f}: pump n {z["pump_n"][0][0]:.3f}->{z["pump_n"][0][-1]:.3f}')
    for i in np.argsort(np.nanmin(np.where(np.isnan(d), 9, np.abs(d)), 1))[:3]:
        ok = ~np.isnan(d[i])
        if ok.sum() < 3: continue
        k = np.nanargmin(abs(d[i])); sl = np.polyfit(l[ok], d[i][ok], 1)
        print(f'   mode#{i} TEfrac {te[i].mean():.2f}: min|dn| {abs(d[i][k]):.4f} at {l[k]:.0f} nm, dn({l[ok][0]:.0f})={d[i][ok][0]:+.4f} dn({l[ok][-1]:.0f})={d[i][ok][-1]:+.4f}, zero-crossing (linear) {-sl[1]/sl[0]:.1f} nm')
