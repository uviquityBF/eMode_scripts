# Seed prompt: literature intrinsic-loss study (paste into a fresh chat, cwd = shg_mode_survey)

Read first: memory index (loaded automatically), runs/Literature_Loss_Report.docx (18 pp), runs/loss_overview_literature.xlsx
(one row per chart legend entry, with provenance), loss_model.py, plot_loss_literature.py, build_loss_chart_table.py,
build_literature_report.py, materials/literature_loss_points.csv (72 rows). Latest commit c3be279 (pushed).
Shared-drive PDFs: ...\Literature_Material_Loss\{AlN,SiN,...}; GL03/GL04 cutback xlsx under G:\Shared drives\Corp Main\Engineering\LAB Studies\on Samples\GaugeLots\.

State:
- Metric: loss/Gamma upper bound on core absorption; dB/cm = 4.3429*alpha; k = alpha*lambda/4pi.
- GL04 (as-grown, 350 nm wide TM): 26.0+-4.2 / 17.3+-4.6 / 7.8+-3.7 dB/cm at 450/532/635 nm; exponent p 3.6+-1.3.
  GL03 is the only annealed lot (group 5, 3 usable pts over 0.2 cm; pre 32.3, post 20.0/19.8 dB/cm); anneal effect on propagation NOT demonstrated.
  Target process = GL04 + anneal: unmeasured.
- Refit of survey loss terms to GL04 (coupling 14.5+-1 dB): scattering scale 0.1 (0-0.18), absorption scale 2.3 (2.1-2.4), p 3.75 (3-5).
  Presets in loss_model.CASES: current, gl04_asgrown, gl04_asgrown_scat_hi, target_anneal_weak (a x0.8), target_anneal_central (a x0.5).
- SiN: Loft Opt. Lett. 51(8) 2332 (2026) slab 3.3/1.0/0.4 dB/cm at 447/519/636 un-annealed; anneal >900C adds ~11 dB/cm at 447.
  UVMedico PW2026 slide: vendor films 4.5-19.5 dB/cm at 447. Planning values at 450 nm: low 0.7-2.7, central ~4, high ~15.
- ScAlN: Nanxi Li k(225 nm)=0.084/0.154/0.222/0.721 (0/10/20/30% Sc); Baumler edges 206/218/252/265/275 nm. Pump-band values are brackets only.
- TiO2 bracket ~1-140 dB/cm at 450 nm. TFLN out of scope.

Open: SH-band (215-235 nm) loss unmeasured (100 dB/cm calibrated assumption, band 43-870); EMode vs Payne-Lacey scaling disagreement;
anneal propagation effect; Loft DOI and PDF-derived DOIs unverified; UVMedico slide photo not yet saved to SiN folder;
group-5 lengths vs GDS (id5.0 ~4 dB above id5.5, id5.8 ~5 dB above id5.3); 140/280 crossings lack local exports.
Planned: loss-only study over existing geometries at 450/225 nm (low/central/high); loss-vs-wavelength tool (need user's wavelength list,
TE yes/no); survey restart only after the loss-case decision; survey.py loss_model wiring not yet run with EMode.
Housekeeping candidates: .gitignore literature/*.pdf; update CLAUDE.md; update memory project_literature_loss_study.md with GL04/GL03/
Loft/Nanxi/refit findings; slim big crossings.csv; sort the ~92 scripts.
