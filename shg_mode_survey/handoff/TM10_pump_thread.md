# Seed prompt: TM10-as-pump thread (paste into a fresh chat, cwd = shg_mode_survey)

Context: SHG survey (pump ~450 nm, SH 215-235 nm) on the standard AlN ridge (h=350 nm, 5 deg sidewall, sapphire/SiO2).
Lab hypothesis: our waveguides can partly excite TM10 depending on input alignment. Earlier we saw (a) SHG bandwidths
wider than 1-2 nm and (b) SHG that ROSE as alignment moved left/right (climbing TM10 coupling). Looking for TM10->SH-mode
phase matching within ~1.5 nm (SH) of the TM00->TM04 peak.

Done (EMode-free, from stored runs row1_ridge_v1, row1_ridge_v1_wide_window, trial_grid, wide_window):
- tm10_near_tm00.py [tol_nm] [h] -> runs/tm10_near_tm00.csv. Row 1 per width = TM00->TM04; then TM10->X rows within tol.
- Result (h=350): w=400 no TM10 channel within 3 nm. w=500 TM10->TM24 +0.96 nm (NCE 0.43x, loss-limited 0.026x).
  w=600 TM10->TM80 +0.07 nm (NCE 0.79x, loss-limited 0.01x), TM24 +1.34 nm (0.51x, 0.125x). w=700 TM24 +1.21 nm (0.32x, 0.054x).
  TM00->TM04 lambda_SH: 228.82/227.86/227.23/226.89 nm at w=400/500/600/700.
- Earlier: TM10 tracks ~+4..+12 nm SH (+8..24 nm pump) longer than TM00 for the same SH mode; TM10->TM04 only competitive at w=700
  (SH 232.6 nm, ~0.5-0.9x TM00 loss-limited). TM10 phase matching ~8x more width-sensitive than TM00->TM04.
- tm10_vs_tm00_loss_cases.py -> runs/tm10_vs_tm00_loss_cases.csv: same comparison under loss_model.CASES (current, gl04_asgrown,
  target_anneal_*), SH abs 43/100/300 dB/cm; only crossings with local exports (140 of 280).

Caveats: no w=350 in the data (widths 400-700 step 100); SH loss 100 dB/cm is an assumption; high-order SH labels (TM60/TM80/TE72)
uncertain; screened rows have screen-estimate NCE and no loss-limited peak; TM10 excitation efficiency not modeled.

Candidate next steps: (1) finer width scan 400-700 @ 25 nm via survey.py to see how TM24/TM80 offsets move with width;
(2) rerun the near-coincidence table under gl04_asgrown / target_anneal loss cases; (3) sum TM00+TM10 spectra with a TM10 fraction
to see whether a coincident pair reproduces >2 nm bandwidth; (4) extend w=500 window to 240 nm to include TM10->TM04.
Housekeeping: nothing from this thread is committed (tm10_near_tm00.py, this file).
