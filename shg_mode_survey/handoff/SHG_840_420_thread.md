# Seed prompt: SHG 840 nm -> 420 nm geometry search (fresh chat, cwd = shg_mode_survey)

Goal: approximate AlN ridge geometry phase-matching 840 nm pump -> 420 nm SH. First pass: TM00 pump only, up to 50 SH modes,
h = 350 nm only, w = 250-1000 nm. If nothing promising: relax h, then TM10 pump.

Dispersion: survey default AlN eq (literature, tuned 215-470 nm) is WRONG at 840 nm (its n_e rises beyond ~600 nm; 2.206 vs measured 2.106).
New extended-range fit (300-1700 nm, AM171 = GL04 wafer, 9 positions averaged, rms 0.0005 o / 0.0007 e) stored in
ellipsometry_data/catalog/fits_extended_range.json (script scripts/fit_extended_range.py) and copied to materials/aln_fits_extended_range.json.
Equation strings must avoid scientific notation (EMode: 'disallowed character') -- the script now expands them.

Config: survey_config_840_420.py (run name ridge_840_420, output runs/ridge_840_420/crossings.csv). Smoke test (w=500, window 410-430): 370 s/geometry;
TM-like SH mode #3 crosses the TM00 pump n_eff just BELOW 410 nm (dn -0.004 at 410 nm) -> window widened to 400-440 nm. Loss terms are not meaningful here (tuned for 450/225 nm):
read phase-matching wavelength vs width and NCE only. Goal readout: lambda_SH(w) for each crossing, interpolate to 420 nm, give widths.
Nothing from this thread is committed (both repos).

## RESULT (2026-11-19) -- first pass + fine scan complete
- ridge_840_420 (w 250-1000 step 50, window 400-440 nm SH, TM00 pump, 50 SH modes, h=350): w=250/300 pump unguided; 350-450 nothing valid; only TM-like
  crossing is TM00->TM20 at w=500 (406.96 nm, NCE 31.0). 600-900: no TM-like crossing. 950/1000: weak TE30/TE40 (NCE 0.07-1.1).
- ridge_840_420_fine (w 510-540 step 10): TM00->TM20 lambda_SH = 413.58/420.30/427.03/433.83 nm; NCE 28.7/26.1/24.1/21.9 %/W/cm2; pump n_eff 1.839/1.835/1.831/1.828.
  420.00 nm at w = 519.6 nm (round 520). d(lambda_SH)/dw = 0.675 nm/nm (pump 1.35 nm/nm). A_eff pump 0.286 / SH 0.139 um2 at w=520.
- Key physics: sapphire (n~1.79 @420, 1.76 @840) sets guidance: pump n_eff must exceed ~1.79 at the PM point.
- Helper: dn_trace_report.py <run> (closest approach/zero crossing of every SH track vs pump n_eff, from traces/*.npz).
- Sensitivity study + charts: see runs/ridge_840_420_sens and runs/840_420_charts/ (script make_840_420_charts.py) -- added after this note.
- Caveats: dispersion = AM171 fit (position sd n_e ~0.004); 5 deg sidewall, 800 nm top clad, sapphire substrate defaults; loss model invalid at these wavelengths (NCE only).

## SENSITIVITY (2026-11-19; runs ridge_840_420_sens, ridge_840_420_sens2; configs survey_config_840_420_sens*.py; charts: make_840_420_charts.py -> runs/840_420_charts/a..f, sensitivity_table.csv)
Baseline w=520 h=350 sw5: TM00->TM20 at 420.30 nm, NCE 26.1. Shifts of the crossing (nm SH) / NCE change:
  h 340/360: +2.6/-2.7 nm (+/-4 nm of width equivalent), NCE -9%/+9%.   Sidewall 0/2.5/7.5/10 deg: +20.0/+10.1/-10.0/-19.7 nm (~4 nm SH per deg; ~6 nm width per deg), NCE -27/-14/+17/+34%.
  n_e +/-0.004 (AM171 position scatter): +/-1.0 nm (~1.5 nm width).   n_o +/-0.001: 0.
=> sidewall angle is the dominant uncertainty (the 5 deg standard is a default, measure the real etch angle); height second; dispersion scatter minor.
Not done: width/height 2-D map, TM10 pump, loss assessment, other substrates. Nothing committed in either repo.
