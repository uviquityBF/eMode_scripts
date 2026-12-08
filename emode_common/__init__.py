"""emode_common -- code shared by phase_matching_pipeline, loss_studies and shg_mode_survey.

Install once per machine/venv (from the repo root):   pip install -e .
After that, any script or notebook anywhere can do   from emode_common import geometry as geo   etc.

  emode_helpers    EMode connection/solve helpers (setup_waveguide, mode tracking, ...)   [needs EMode.exe at run time]
  emode_export     field-data extraction + core-mask geometry from exported EMode results
  absorption_model non-uniform (sidewall/interface-localized) material-absorption profiles   [pure numpy]
  scattering_model Payne-Lacey-adapted sidewall scattering from an exported mode profile    [pure numpy]
  loss_model       the survey's post-processed loss terms + the three reference loss cases  [pure numpy]
  geometry         waveguide families (ridge, rib, loaded, ...), materials, core masks
  shg_physics      full-tensor SHG overlap, effective areas, NCE, loss-limited efficiency
  baseline         the ONE canonical loss baseline (GL03-matched absorption set, roughness)
  plotting         shared plotting helpers (colours, axes styling, dispersion data)
"""
