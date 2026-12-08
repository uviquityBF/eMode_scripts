"""Extra baseline-model solves so the loss-vs-width and loss-vs-wavelength plots can be smooth curves.

Same geometry and model as validate_survey_loss_vs_gl04.py (h = 350 nm ridge, TM00, current survey baseline, sigma 2.0 nm);
only more widths (at 450 nm) and more wavelengths (at w = 350 nm). Writes runs/gl04_validation_dense.csv (resumable);
plot_loss_cases_vs_data.py merges it with gl04_validation.csv.   Needs EMode (single-seat licence).
    python validate_dense_loss_curves.py
"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate_survey_loss_vs_gl04 as v
import survey_config

OUT = os.path.join(HERE, 'runs', 'gl04_validation_dense.csv')
CASES = {f'w{int(w)}_450': dict(lam=450.0, w=float(w)) for w in (200, 300, 400, 500, 600, 850, 1000, 1100)}
CASES.update({f'w350_{int(l)}': dict(lam=float(l), w=350.0) for l in (490, 580)})

if __name__ == '__main__':
    done = {r['case'] for r in csv.DictReader(open(OUT, newline=''))} if os.path.exists(OUT) else set()
    rows = list(csv.DictReader(open(OUT, newline=''))) if os.path.exists(OUT) else []
    for name, c in CASES.items():
        if name in done:
            continue
        print('===', name, flush=True)
        try:
            row = v.run_case(name, c, survey_config.SETTINGS)
        except Exception as e:  # noqa: BLE001
            print('  FAILED:', repr(e), flush=True)
            continue
        rows.append({k: row.get(k, '') for k in v.FIELDS})
        with open(OUT, 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=v.FIELDS); w.writeheader(); w.writerows(rows)
    print('wrote', OUT)
