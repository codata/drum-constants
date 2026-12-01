---
layout: layouts/chapter.njk
part: VI
partTitle: "Part VI — Technical Architecture"
order: 13
title: "13. Four-Layer Validation & Quality Assurance"
navTitle: "13. Validation & QA"
permalink: /chapters/09-validation-and-qa/
---

> View live metrics from this build on the [Dataset Quality & QUDT Audit Dashboard](/quality/).

Running `codata-validate` (and automatically gating `codata-constants build` and this book's CI pipeline) executes four independent verification layers in `utils/validate.py`:

1. **Layer 1 — Schema & Precision**: Validates all Pydantic v2 models, ensures `value` and `uncertainty` are finite normalized decimal strings without spaces or ellipses, enforces exactness invariants (`is_exact` $\iff$ `uncertainty is None`), and checks AST formula syntax.
2. **Layer 2 — Referential Integrity & Topology**: Verifies every `unit_id`, `quantity_id`, `version`, and `derived_from` target exists, and runs DFS cycle detection across both the formula dependency graph and the concept hierarchy.
3. **Layer 3 — Domain, Labels & SI Hygiene**: Audits English/French label completeness (`name`, `name_fr`), SI unit symbol casing (`eV`, `MeV`, `kPa`, `Hz`), and unit expression consistency.
4. **Layer 4 — NIST Cross-Check, Formula DAG & Metrological Identities**:
   - Cross-checks all **{{ generated.stats.nist_checked_values }}** versioned constant values 1:1 against `nist/<year>/allascii_<year>.json` (including `is_nist_truncated` parity).
   - Re-evaluates all **{{ generated.stats.formulas_checked }}** formula DAG expressions across `computed_exact` and `computed_derived` constants.
   - Verifies 9 canonical metrological identities (e.g., $R = k N_{\text{A}}$, $F = N_{\text{A}} e$, $E_{\text{h}} = 2 R_\infty h c = \alpha^2 m_{\text{e}} c^2$).

Additionally, `utils/package.py` (`validate_graph_precision`) re-parses every `codata:valueDecimal` and `codata:uncertaintyDecimal` literal in the serialized RDF graph at `prec = 100`, failing the build if a single digit differs from the master `xsd:string`.
