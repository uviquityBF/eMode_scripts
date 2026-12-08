from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
OUT = r'c:/Users/brent/Documents/Github Repositories/eMode_scripts/shg_mode_survey/slides/loss_model_input_decisions.pptx'
NAVY, GREY, ACC = RGBColor(0x1F, 0x2A, 0x44), RGBColor(0x55, 0x55, 0x55), RGBColor(0xC0, 0x50, 0x20)
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]


def tb(sl, x, y, w, h, paras, size=16, color=None, bold=False):
    box = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = box.text_frame; tf.word_wrap = True
    for i, p in enumerate(paras):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        t, kw = (p, {}) if isinstance(p, str) else p
        r = par.add_run(); r.text = t; r.font.size = Pt(kw.get('size', size)); r.font.bold = kw.get('bold', bold)
        r.font.color.rgb = kw.get('color', color or RGBColor(0x20, 0x20, 0x20)); r.font.name = 'Calibri'
        par.space_after = Pt(kw.get('after', 6))
    return box


def slide(title, sub=None, num=None):
    sl = prs.slides.add_slide(blank)
    tb(sl, 0.6, 0.35, 12.1, 0.8, [title], size=30, color=NAVY, bold=True)
    if sub:
        tb(sl, 0.6, 1.1, 12.1, 0.5, [sub], size=16, color=ACC)
    tb(sl, 0.6, 7.0, 9, 0.3, ['© 2026 Uviquity | Proprietary & Confidential'], size=10, color=GREY)
    return sl


def table(sl, x, y, w, rows, colw, size=13, rowh=0.38):
    t = sl.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(rowh * len(rows))).table
    for j, cw in enumerate(colw):
        t.columns[j].width = Inches(cw)
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            c = t.cell(i, j); c.text = str(v)
            for p in c.text_frame.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(size); run.font.name = 'Calibri'; run.font.bold = (i == 0)
                    if i == 0:
                        run.font.color.rgb = RGBColor(255, 255, 255)
            c.margin_top = c.margin_bottom = Inches(0.03)
            if i == 0:
                c.fill.solid(); c.fill.fore_color.rgb = NAVY
    return t


def notes(sl, text):
    sl.notes_slide.notes_text_frame.text = text


# 1 ---------------------------------------------------------------- baseline
s = slide('Loss model: canonical inputs', 'The model as matched to GL03 post-anneal; one baseline shared by the loss study and the SHG survey')
table(s, 0.6, 1.75, 7.2, [
    ['Mechanism', 'Where', 'α₀ [dB/m]', 'L [nm]'],
    ['Dislocations', 'growth interface, exp', '2,000', '40'],
    ['C impurities', 'growth interface, step', '3,500', '50'],
    ['Si impurities', 'growth interface, step', '3,500', '50'],
    ['O impurities', 'growth interface, step', '5,000', '50'],
    ['Oxidation ingress', 'sidewall, exp', '2,000', '40'],
    ['Sidewall contamination (Si)', 'sidewall, step', '2,000', '40'],
    ['Sidewall damage', 'sidewall, exp', '0', '50'],
], [2.7, 1.9, 1.5, 1.1], size=13)
tb(s, 8.2, 1.7, 4.6, 5, [
    ('Scattering', {'bold': True, 'color': NAVY}),
    'Sidewall σ = 1.0 nm, Lc = 50 nm (survey runs to date: 2.5 nm). Top/bottom σ = 0.3 nm, Lc = 10 nm.',
    'EMode volume-current scattering; Payne-Lacey-adapted model calibrated to it (×0.859 sidewall, ×1.309 top/bottom), fit only on h ≤ 400, w ≤ 800 nm.',
    ('Absorption', {'bold': True, 'color': NAVY}),
    'Tuned to GL03 post-anneal straight-guide loss vs width: model 27.1 / 19.0 / 12.6 vs measured 27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm.',
    ('Literature support', {'bold': True, 'color': NAVY}),
    'Only C and O terms are anchored. Si, oxidation, sidewall contamination and sidewall damage are placeholders.',
], size=14)
tb(s, 0.6, 5.2, 7.2, 1.6, [
    'A tuned fit to one lot. Predicts far less than GL04 as-grown for wide guides (11.5 vs 25.4 dB/cm at 1200 nm); no single parameter set reproduces both lots, so each reference case is anchored to its own data (next slide).',
], size=14, color=GREY)
notes(s, 'Source: emode_common/baseline.py (single definition), recovered from the code that produced the Charts sheet. NOT the deck table values (sigma 2.0, X/4). Validation 2026-12-08, shg_mode_survey/MANUAL.md section 9.')

# 2 ---------------------------------------------------------------- three cases
s = slide('Three reference pump-loss cases', 'Report results under all three; none is "the" answer')
table(s, 0.6, 1.8, 12.1, [
    ['Case', 'Role', 'Anchor data', 'Settings relative to baseline'],
    ['asgrown_gl04', 'pessimistic', 'GL04 as-grown: ~25 dB/cm at 450 nm, nearly independent of width (7 points, χ² = 0.42)',
     'scattering ×1 (chosen); absorption ×0.15; plus bulk film loss C = 24.5 dB/cm·Γ_core; shared wavelength exponent p = 3.31'],
    ['gl03_best_inhouse', 'central', 'GL03 post-anneal straight guides: 27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm (cutback slope 20.0 ± 6.4 at 350 nm). Best material made in-house',
     'baseline unchanged (27.1 / 19.0 / 12.6 dB/cm there)'],
    ['best_published_liu', 'optimistic', 'Liu 2018 single-crystal MOCVD AlN, TE points',
     'scattering ×0.47 and absorption ×0.47 (model/measured 0.65 / 1.56 / 0.98; TM point still under-predicted, 0.35)'],
], [2.4, 1.4, 4.3, 4.0], size=13, rowh=0.9)
tb(s, 0.6, 5.5, 12.1, 1.4, [
    'Name choice: gl03_best_inhouse describes the material, not a cause. It does not claim the anneal produced the improvement.',
    'asgrown_gl04 depends on the assumed 14.5 ± 1 dB fibre-chip coupling loss subtracted from straight-guide totals, and cannot measure sidewall roughness: the scattering scale (×1 here) is a modelling choice, not a fit; ×0 to ×1.5 fit equally well. Much of this case is guesswork.',
], size=14, color=GREY)
notes(s, 'Defined in emode_common/loss_model.py CASES. The old gl04_* presets are in STALE_CASES.')

# 3 ---------------------------------------------------------------- vs data
s = slide('How each case compares with GL04 measurements', 'Predicted total pump loss [dB/cm] (TM00, h = 350 nm, no refit of geometry)')
table(s, 0.6, 1.8, 12.1, [
    ['GL04 as-grown', 'measured', 'asgrown_gl04', 'gl03_best_inhouse', 'best_published_liu'],
    ['450 nm, w = 250 nm', '29.5', '29.8', '27.1', '12.7'],
    ['450 nm, w = 350 nm', '27.9', '27.5', '19.0', '8.9'],
    ['450 nm, w = 700 nm', '25.7', '25.8', '12.6', '5.9'],
    ['450 nm, w = 1200 nm', '25.4', '25.6', '11.5', '5.4'],
    ['w = 350 nm, 450 nm (cutback slope)', '26.0 ± 4.2', '27.5', '19.0', '8.9'],
    ['w = 350 nm, 532 nm (cutback slope)', '17.3 ± 4.6', '15.9', '20.1', '9.5'],
    ['w = 350 nm, 635 nm (cutback slope)', '7.8 ± 3.7', '8.7', '20.7', '9.7'],
], [4.1, 1.8, 2.0, 2.2, 2.0], size=14, rowh=0.46)
tb(s, 0.6, 5.6, 12.1, 1.3, [
    'The central (GL03) case under-predicts GL04 by up to 2× for wide guides and has no wavelength decrease (19.0 → 20.7 dB/cm, 450 → 635 nm; GL04 falls 26 → 7.8). GL04 is a different, unannealed lot, so this is a statement about material quality, not a model failure. Against GL03 itself the central case gives 27.1 / 19.0 / 12.6 vs measured 27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm.',
    'Widths 250-1200 nm use measured totals minus an assumed 14.5 dB coupling over 0.3 cm.',
], size=14, color=GREY)
notes(s, 'Computed with loss_model.rescale_baseline_totals on runs/gl04_validation.csv (corrected baseline, sigma 1.0). The Runner notebook section F reproduces this table.')

# 4 ---------------------------------------------------------------- GL03
s = slide('GL03 post-anneal: why it is the central case', 'Our best in-house material; what the pre/post comparison does and does not establish')
tb(s, 0.6, 1.8, 6.0, 5, [
    ('Measured (cutback, 450 nm)', {'bold': True, 'color': NAVY}),
    'Slope 32.3 ± 7.2 dB/cm before, 20.0 ± 6.4 dB/cm after anneal.',
    'Device id5.2 is known to be defective and is always excluded.',
    ('Used as', {'bold': True, 'color': NAVY}),
    'Straight-guide loss vs width (27.0 / 20.1 / 13.4 dB/cm at 250 / 350 / 700 nm, assuming 13 dB coupling) is what the absorption set was tuned to; it is the central reference case.',
], size=16)
tb(s, 6.9, 1.8, 5.9, 5, [
    ('What the data say, factually', {'bold': True, 'color': NAVY}),
    'Per-device drops do not grow with length.',
    'The re-polish was done in the same step as the anneal, so the drop cannot be attributed to the anneal alone.',
    'Only post-anneal data exist at other wavelengths: no before/after wavelength comparison is possible.',
    ('Consequence for the model', {'bold': True, 'color': NAVY}),
    'The central case is "best material we have made", not "annealed material". Its flat wavelength trend (19.0 → 20.7 dB/cm, 450 → 635 nm) is a model result, not measured data.',
], size=16)
notes(s, 'Wording agreed with Brent 2026-12-08: not described as weak or unproven; stated as these three facts.')

# 5 ---------------------------------------------------------------- bulk film loss
s = slide('Bulk film loss: a separate, logged term', 'Needed for as-grown GL04; zero in the central and optimistic cases')
tb(s, 0.6, 1.8, 6.0, 5, [
    ('What it is', {'bold': True, 'color': NAVY}),
    'Loss proportional to the fraction of power in the core: C · Γ_core · (450/λ)^p. Nearly independent of waveguide width, which is the GL04 signature.',
    'Physically either film scattering (grain boundaries, point defects) or uniform defect absorption; the data cannot separate them.',
    ('Why separate from the absorption model', {'bold': True, 'color': NAVY}),
    'The localized absorption model places loss at interfaces and sidewalls. A uniform in-volume term is a different physical hypothesis and is reported on its own.',
], size=15)
tb(s, 6.9, 1.8, 5.9, 5, [
    ('Logged in its own columns', {'bold': True, 'color': NAVY}),
    'pump_scattering_dB_per_m (sidewall only), pump_absorption_dB_per_m (localized absorption plus bulk material terms), pump_bulk_film_loss_dB_per_m, and the same for the SH band.',
    ('Wavelength exponents are degenerate', {'bold': True, 'color': NAVY}),
    'The 450/532/635 nm slopes fix only the combined trend. p for absorption from 0 to 6 with p for the film term from 5.4 to 2.6 all fit (χ² 0.36-0.84). The shared p = 3.24 is one point on that line.',
    'No independent absorption-vs-wavelength data exist yet.',
], size=15)
notes(s, 'Renamed from volume_scattering 2026-12-08; config key bulk_film_loss (old key still accepted).')

# 6 ---------------------------------------------------------------- SH + vintage
s = slide('SH-band loss and the status of existing results', 'The SH loss is an assumption; existing survey numbers predate the new baseline')
tb(s, 0.6, 1.8, 6.0, 5, [
    ('SH loss', {'bold': True, 'color': NAVY}),
    'Not measured. Working rule: SH loss = 5-10 × pump loss (scattering rises ~1/λ² to 1/λ³ toward the UV). The flat 100 dB/cm term was an empirical calibration and is now reported as a sensitivity.',
    'The 100 dB/cm calibration was inverted under the earlier pump loss (≈ 15.8 dB/cm for the ridge device h 350, w 500). The corrected baseline gives 14.5 dB/cm there, so the drift is small; the inversion is to be redone.',
    'AlN\'s own ellipsometry k was rejected (implies ~10⁵ dB/cm).',
], size=15)
tb(s, 6.9, 1.8, 5.9, 5, [
    ('Vintage of results', {'bold': True, 'color': NAVY}),
    'All survey runs to date were solved at σ = 2.5 nm with the older absorption set. Their peak-efficiency numbers, the 19.6 dB/cm ridge pump loss, the 5.4× ratio and the 1.6× / 10.8× SH-loss penalties are old-baseline values and need recomputing.',
    'Fields, indices and lossless NCE are unaffected. Absorption can be refreshed from stored fields; scattering needs a re-solve at σ = 1.0 nm.',
    ('Next', {'bold': True, 'color': NAVY}),
    'Ridge benchmark under the three cases with SH loss at 5× and 10× pump; then re-solve the campaign at σ = 1.0 nm.',
], size=15)
notes(s, 'Run index with vintage per run: shg_mode_survey/runs/RUNS_INDEX.md.')

prs.save(OUT); print('saved', OUT)
