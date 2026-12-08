"""Regenerate runs/RUNS_INDEX.md: one table of every run folder on THIS machine.

    python make_runs_index.py

Reads only small files (geometries.csv, crossings.csv, progress.log) -- no EMode, safe to repeat.
Purposes are curated in PURPOSE below; add a line when you create a new study (unlisted runs still
appear, flagged 'no description').  Run outputs are gitignored in part (exports/, traces/), so the
table is per machine; RUNS_INDEX.md itself is tracked, so the workstation sees the laptop's list too
(its 'on this machine' column is what changes when you regenerate there).
"""
import csv, os, glob, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, 'runs')
BASELINE_DATE = '2026-12-08'   # runs finished before this used the old loss baseline (sigma 2.5 nm, old absorption set)

# run folder -> (study / PLAN row, what it is)
PURPOSE = {
    'row1_ridge': ('Row 1', 'AlN ridge benchmark, h 300/350/400 x w 300-800 nm (current)'),
    'row1_ridge_v1': ('Row 1', 'earlier ridge benchmark (superseded by row1_ridge)'),
    'row1_ridge_v1_wide_window': ('Row 1', 'ridge v1 re-solved with a wider window (window-mode check)'),
    'row1_2_rib_unloaded': ('Row 1.2', 'bare AlN rib, no strip'),
    'row3_loaded_tio2': ('Row 3', 'TiO2 strip on AlN'),
    'row4_loaded_sin': ('Row 4', 'SiN strip on AlN'),
    'row5_loaded_scaln_low': ('Row 5.1', 'ScAlN strip, 9 % Sc'),
    'row5_3_loaded_scaln_mid': ('Row 5.3', 'ScAlN strip, 23 % Sc'),
    'row5_loaded_scaln_high': ('Row 5.2', 'ScAlN strip, 41 % Sc'),
    'row6_hybrid_lateral': ('Row 6a', 'AlN core embedded in SiN shell, lateral sweep'),
    'row6_hybrid_vertical': ('Row 6b', 'AlN core embedded in SiN shell, vertical sweep'),
    'cerenkov_hw': ('Row 8', 'ScAlN ridge on thick AlN, Cerenkov: height x width grid (main)'),
    'cerenkov_fixwin': ('Row 8', 'Cerenkov, fixed-window rerun'),
    'cerenkov_bw_215': ('Row 8', 'Cerenkov width sweep, SH 215 nm'),
    'cerenkov_bw_220': ('Row 8', 'Cerenkov width sweep, SH 220 nm'),
    'cerenkov_bw_225': ('Row 8', 'Cerenkov width sweep, SH 225 nm'),
    'cerenkov_bw_230': ('Row 8', 'Cerenkov width sweep, SH 230 nm'),
    'cerenkov_bw_235': ('Row 8', 'Cerenkov width sweep, SH 235 nm'),
    'cerenkov_scaln_angle_phase1': ('Row 8', 'Cerenkov ScAlN, sidewall-angle phase 1'),
    'cerenkov_scaln_phase2': ('Row 8', 'Cerenkov ScAlN, phase 2'),
    'ridge_840_420': ('840->420', 'AlN ridge, pump 840 nm -> SH 420 nm study'),
    'ridge_840_420_fine': ('840->420', 'finer width grid of the 840->420 study'),
    'ridge_840_420_sens': ('840->420', 'sensitivity run (loss / geometry), 840->420'),
    'ridge_840_420_sens2': ('840->420', 'second sensitivity run, 840->420'),
    'ridge_840_420_smoke': ('840->420', 'one-geometry smoke test'),
    '840_420_charts': ('840->420', 'charts / tables built from the 840->420 runs (not a solve)'),
    'ridge_sweep_smoke': ('test', 'one-geometry smoke test of the ridge sweep'),
    'geometry_check': ('test', 'geometry-builder visual checks'),
    'pedestal1': ('archival', 'first (mislabelled) "hybrid" = AlN on SiN pedestal. Do not re-run'),
    'pedestal_sweep1': ('archival', 'pedestal sweep. Do not re-run'),
    'pedestal_vertical1': ('archival', 'pedestal vertical sweep. Do not re-run'),
    'trial3': ('early dev', 'first trial run, 2026-10-03; no geometries.csv'),
    'trial_grid': ('early dev', 'first grid trial, 2026-10-03; later runs superseded it'),
    'trial_grid_pumps': ('early dev', 'pump-only trial grid, 2026-10-03'),
    'wide_window': ('early dev', 'window-size trial, 2026-10-03'),
}


def du(path):
    n = tot = 0
    for r, _, fs in os.walk(path):
        for f in fs:
            n += 1
            try:
                tot += os.path.getsize(os.path.join(r, f))
            except OSError:
                pass
    return n, tot


def rows(path):
    try:
        with open(path, newline='', encoding='utf8') as f:
            return list(csv.DictReader(f))
    except OSError:
        return None


def main():
    out = []
    for d in sorted(os.listdir(RUNS)):
        p = os.path.join(RUNS, d)
        if not os.path.isdir(p):
            continue
        g = rows(os.path.join(p, 'geometries.csv'))
        c = rows(os.path.join(p, 'crossings.csv'))
        n, size = du(p)
        fam = ngeo = nok = '-'
        last = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d')
        if g:
            fam = ','.join(sorted({r['family'] for r in g}))
            ngeo = len(g)
            nok = sum(1 for r in g if r['status'] == 'ok')
            ts = [r['timestamp'][:10] for r in g if r.get('timestamp')]
            if ts:
                last = max(ts)
        vint = 'new baseline' if last >= BASELINE_DATE else 'old (sigma 2.5)'
        if not g:
            vint = 'old, unindexed'
        study, what = PURPOSE.get(d, ('?', 'no description -- add one to PURPOSE in make_runs_index.py'))
        out.append((study, d, what, fam, f'{nok}/{ngeo}' if g else '-', len(c) if c is not None else '-',
                    f'{size / 1e6:.0f} MB', last, vint))
    order = {k: i for i, k in enumerate(['Row 1', 'Row 1.2', 'Row 3', 'Row 4', 'Row 5.1', 'Row 5.3', 'Row 5.2', 'Row 6a', 'Row 6b', 'Row 8',
                                         '840->420', 'test', 'archival', 'early dev', '?'])}
    out.sort(key=lambda r: (order.get(r[0], 99), r[1]))
    L = ['# Run index', '',
         f'Generated {datetime.date.today()} by `make_runs_index.py` from the run folders present on the machine that ran it.',
         'Regenerate with `python make_runs_index.py` (no EMode needed). Study rows are explained in `MANUAL.md` section 5.', '',
         '**Read this first**', '',
         '- `crossings.csv` is the main result table of a run; `summary/summary.md` (if present) ranks its best crossings; '
         '`python summarize_run.py <run>` rebuilds it.',
         '- **Vintage.** Runs finished before 2026-12-08 were solved with the old loss baseline (sidewall sigma 2.5 nm, old absorption set). '
         'Their guided-mode losses are not comparable with new runs; fields, indices and NCE are unaffected. '
         '`python reprocess_run.py <run>` recomputes losses from stored fields (see `MANUAL.md` section 9).',
         '- `exports/` and `traces/` are **not synced by git**: a fresh clone/pull has the tables (`*.csv`, `progress.log`) but not the field data, '
         'so field plots, Cerenkov re-solves and `reprocess_run.py` only work on the machine that ran the solve.',
         '- Loose reports in `runs/` (`*.pdf`, loss-case CSVs, `gl04_/liu_validation*`) are products of the post-processing scripts; see `MANUAL.md` section 3.',
         '', '| Study | Run folder | What it is | Family | Geometries ok | Crossings | Size here | Last solved | Loss vintage |',
         '|---|---|---|---|---|---|---|---|---|']
    for r in out:
        L.append(f'| {r[0]} | `{r[1]}` | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | {r[7]} | {r[8]} |')
    open(os.path.join(RUNS, 'RUNS_INDEX.md'), 'w', encoding='utf8', newline='\n').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
