---
layout: layouts/chapter.njk
part: VI
partTitle: "Part VI — Technical Architecture"
order: 11
title: "11. Computable Constants, Determination Roles & Algebraic DAG"
navTitle: "11. Roles & Formula DAG"
permalink: /chapters/07-roles-and-formula-dag/
---

## Per-Release Determination Taxonomy (`adjustment_role`)

Determination roles are scoped per release on `ConstantValueModel` (`codata:adjustmentRole` in RDF) rather than statically on `ConstantModel`. This preserves historical fidelity across the 2019 SI redefinition without anachronism:

- Constants $h, e, k, N_{\text{A}}$ are `adjusted` ($u_r > 0$) in `1998`–`2014` and transition to `defining` ($u_r = 0$) in `2018`–`2022`.
- Quantities derived from them ($F, R, \hbar, K_{\text{J}}, R_{\text{K}}$) are `computed_derived` in `1998`–`2014` and transition to `computed_exact` in `2018`–`2022`.
- Former defining standards ($\mu_0, M(^{12}\text{C})$) are `defining` in `1998`–`2014` and transition to `computed_derived` in `2018`–`2022`.

| Role (`adjustment_role`) | Active (`2022`) | Exact? | Has Formula? | Meaning |
|---|---:|:---:|:---:|---|
| `defining` | 12 | Yes | No | Independent exact SI defining constants (7), CIPM 1990 baselines ($K_{\text{J-90}}, R_{\text{K-90}}$), and reference standards ($g_n$, atm, 100 kPa). |
| `computed_exact` | 69 | Yes | Yes | Exact algebraic functions of `defining` constants (plus $\pi$ or Wien roots). |
| `adjusted` | 32 | No | No | Independent CODATA least-squares adjustment (LSA) & theoretical inputs. |
| `computed_derived` | 242 | No | Yes | Algebraically derived from `defining` + `adjusted` constants with propagated uncertainty. |

## Safe AST Formula Grammar & Topological Evaluation

Every computable constant stores a Python/SymPy-compatible `formula` referencing canonical `Constant.id` names and a display `formula_tex`. Expressions are parsed via `ast.parse(..., mode="eval")` in `utils/formulas.py` (never `eval()`), permitting only `+`, `-`, `*`, `/`, `**`, `sqrt()`, `ln()`, `abs()`, `pi`, `wien_x_wavelength`, and `wien_x_frequency`.

### Exact Rational Cancellation (`fractions.Fraction`)

`evaluate_exact_dag` propagates exact `fractions.Fraction` objects along pure-rational paths and 80-digit `Decimal` values along irrational paths:

- If a pure-rational expression's reduced denominator has only prime factors of $2$ and $5$ ($2^a \cdot 5^b$), its **complete terminating decimal** is recovered (`is_truncated: false`).
- Remarkably, $K_{\text{J}} = 2e/h$ and $R_{\text{K}} = h/e^2$ individually have infinite repeating decimals, yet in `ConventionalValueOfAmpere90` and `ConventionalValueOfCoulomb90` the product $K_{\text{J}} R_{\text{K}} = 2/e$ cancels $h$ cleanly, recovering the exact 24-digit decimal `1.00000008887143810491801`.
- In total, **10 constants per release (`2018` and `2022`)** recover complete terminating decimals; the remaining **52** upgraded constants are truncated (`ROUND_DOWN`) to **34 significant digits** (IEEE 754 `decimal128`).
- Irrational constants ($\pi$ via Machin's formula; Wien roots $x_5, x_3$ via Newton–Raphson to step tolerance `< 1e-85`) are evaluated internally at 80–90 digits before final 34-digit truncation.
