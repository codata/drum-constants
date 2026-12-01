---
layout: layouts/chapter.njk
part: VI
partTitle: "Part VI — Technical Architecture"
order: 12
title: "12. Two-Source Precision Model & IEEE 754 Guardrails"
navTitle: "12. Precision & IEEE 754"
permalink: /chapters/08-precision-and-ieee754/
---

![CODATA DRUM Constants: NIST Tables to YAML to RDF](/assets/images/constant_values_model.jpg)

## Two-Source Precision Model (`value` vs. `value_nist`)

NIST ASCII tables print exact computable constants (`computed_exact`) to ~10–12 digits followed by `...` (`ROUND_DOWN`). To preserve **100% NIST traceability** while giving consumers the **highest mathematically valid precision**, `ConstantValueModel` separates provenance from primary value:

| Field | RDF Property | Purpose |
|---|---|---|
| `value` | `codata:value`, `codata:valueDecimal`, `codata:valueFloat` | Highest mathematically valid canonical string (complete terminating rational or 34-digit IEEE 754 `decimal128`; verbatim NIST otherwise). |
| `value_nist` | `codata:nistValue` | Verbatim original NIST ASCII string whenever `value_source == "computed"`. |
| `value_source` | `codata:valueSource` | `"computed"` (`124` entries across `2018` + `2022`) or `"nist"`. |
| `is_truncated` | `codata:isTruncated` | `false` once a terminating rational is recovered in full; `true` only if `value` itself remains truncated. |
| `is_nist_truncated` | `codata:isNistTruncated` | Faithfully records whether the original NIST line ended in `...`. |

## Escaping Python's 28-Digit `Decimal` Trap

Python's default `decimal` context precision is **28 significant digits**, which silently truncates 34-digit (`decimal128`) constants during arithmetic, `.normalize()`, or `.scaleb()`. Every calculation in `utils/formulas.py`, `utils/package.py`, `utils/validate.py`, and `utils/book_data.py` executes inside `decimal.localcontext()` with `prec >= 80–120`.

## IEEE 754 Storage Sufficiency

![CODATA DRUM Precision & IEEE 754 Storage Guardrails](/assets/images/precision_and_storage_guardrails.jpg)

Every `ConstantValueModel` computes `significant_digits`, `fits_float32`, `fits_float64`, and `recommended_numeric_type` (`"float32"`, `"float64"`, or `"decimal"`):

- In CODATA `2022` (`355` active values), **{{ generated.stats.storage_2022.float32 }}** fit in `float32`, **{{ generated.stats.storage_2022.float64 }}** fit in `float64`, and **{{ generated.stats.storage_2022.decimal }}** require arbitrary-precision `decimal`.
- Converting any of those **{{ generated.stats.storage_2022.decimal }}** constants through a standard IEEE 754 `double` silently introduces binary rounding error.
