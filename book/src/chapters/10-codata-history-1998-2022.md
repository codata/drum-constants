---
layout: layouts/chapter.njk
part: IV
partTitle: "Part IV — Evolution (1998–2022)"
order: 10
title: "10. A Quarter-Century of CODATA Adjustments"
navTitle: "10. CODATA 1998–2022"
permalink: /chapters/10-codata-history-1998-2022/
---

Across seven quadrennial releases spanning 25 years (`1998` to `2022`), the CODATA dataset grew from 303 to 355 active constants while measurement uncertainties shrank by orders of magnitude—culminating in the 2019 SI redefinition.

## Release Coverage Matrix

| Release | Published | Constants | Exact | Measured | DRUM Upgrades | Added | Retired |
|---|---|---:|---:|---:|---:|---:|---:|
{% for r in generated.releases %}| [{{ r.id }}](/history/{{ r.id }}/) | {{ r.published }} | {{ r.total_count }} | {{ r.exact_count }} | {{ r.measured_count }} | {{ r.computed_upgrades }} | {{ r.added.length }} | {{ r.retired.length }} |
{% endfor %}

## Landmark Shifts Across Editions

- **1998 &rarr; 2014 (Pre-2019 Precision Era)**: Steady experimental refinements in $\alpha$, $R_\infty$, and particle mass ratios, while electrical metrology relied on conventional 1990 baselines ($K_{\text{J-90}}, R_{\text{K-90}}$) and only 16–17 constants were exact.
- **2014 &rarr; 2018 (The 2019 SI Redefinition & Proton Radius Resolution)**:
  - **81 exact constants** entered CODATA 2018 as $h, e, k, N_{\text{A}}$ became defining constants.
  - The long-standing **proton radius puzzle** resolved: `ProtonRmsChargeRadius` ($r_{\text{p}}$) shifted from `0.8751(61)e-15` m in 2014 to `0.8414(19)e-15` m in 2018 (a >5$\sigma$ shift and 3.2× tighter uncertainty).
- **2018 &rarr; 2022 (Refining Quantum Electrodynamics & Mass Ratios)**: Published May 2024 (Mohr et al., *Rev. Mod. Phys.* 97, 025002), CODATA 2022 refined electron/proton/deuteron mass ratios, muon $g-2$, and $\alpha$ while keeping the 81 exact constants invariant.

## Deprecated & Historical Constants

Five constants in `data/constants.yaml` are absent from CODATA 2022 and tagged `owl:deprecated true` in RDF:
- [Faraday Constant For Conventional Electric Current](/constants/FaradayConstantConventionalElectricCurrent/) (`f90`, 1998–2014)
- [Molar Planck Constant Times c](/constants/MolarPlanckConstantTimesC/) (`nahc`, 1998–2014)
- [Elementary Charge Over h](/constants/ElementaryChargeOverH/) (`eoh`, retired from later tables)
- [Triton - Electron Magnetic Moment Ratio](/constants/TritonElectronMagneticMomentRatio/) (`mutsmuem`, 2006 only)
- [Triton - Neutron Magnetic Moment Ratio](/constants/TritonNeutronMagneticMomentRatio/) (`mutsmunn`, 2006 only)

Browse all [Deprecated & Historical Constants](/groups/deprecated/) or inspect individual edition pages starting at [CODATA 2022](/history/2022/).
