---
layout: layouts/chapter.njk
part: V
partTitle: "Part V — NIST Source Files"
order: 9
title: "9. Catalog of NIST Parsing & Semantic Challenges"
navTitle: "9. NIST Parsing Challenges"
permalink: /chapters/05-nist-challenges/
---

Digitizing seven consecutive CODATA releases (`1998`–`2022`) uncovered six recurring classes of parsing and semantic challenges in the raw NIST files. Every example below is extracted directly from the archived `nist/` files in this repository.

## 1. Formatting & The 2010 Schema Break

Prior to **2010**, NIST embedded the standard uncertainty in parentheses at the end of the mantissa (`1.000 014 98(90) e-10`), whereas **2010 onward** moved uncertainty into a separate fixed-width column:

**Verbatim excerpt from `nist/1998/allascii_1998.txt` (blended parenthetical uncertainty + 3-digit grouping spaces):**

```text
{% for line in generated.nist_samples.nist_1998.lines %}{{ line }}
{% endfor %}
```

**Verbatim excerpt from `nist/2022/allascii_2022.txt` (separate uncertainty column + `(exact)` + `...` truncation):**

```text
{% for line in generated.nist_samples.nist_2022.lines %}{{ line }}
{% endfor %}
```

Notice the two subtle traps:
- **Digit-grouping spaces** inside mantissas (`6.626 070 15 e-34`) prevent direct `float()` or `Decimal()` parsing without normalization.
- **Parenthetical uncertainty alignment**: In `1998`–`2006`, `(16)` applies to the last two digits of the mantissa, requiring decimal-place counting to reconstruct `0.000 000 16` before stripping `(16)`.

## 2. Missing & Case-Sensitive NIST Identifiers

NIST assigns short alphanumeric identifiers (e.g., `h` for Planck constant, `mal` for alpha particle mass, `nucs` for Cs-133 hyperfine frequency) used in CUU URLs, **but omits them from `allascii_<year>.txt`**.

To recover them, `nist/repackage.py` mines `corrcoef<year>.txt` headers, which pair IDs with names using `---`:

```text
{% for line in generated.nist_samples.corrcoef_2018_ids %}{{ line }}
{% endfor %}
```

Three complications arise here:
1. **Case-sensitive collisions**: `Ae` and `ae` are distinct NIST identifiers! Any case-insensitive lookup (or spreadsheet `COUNTIF`) silently corrupts them.
2. **Missing latest `corrcoef`**: Archived `corrcoef` files are not always published simultaneously with the newest `allascii` release, requiring fallback name matching against `nist/nist_ids.json`.
3. **Abbreviation drift**: Names in `corrcoef` sometimes differ slightly from `allascii` (or change between releases).

## 3. Naming Drift & Constant Lifecycle

Across 1998–2022, constants have been renamed, added, and retired (for example, `FaradayConstantConventionalElectricCurrent` was retired after 2014, and two triton magnetic moment ratios appeared only in 2006). Tracking continuity across releases requires mapping every historical name variant to a stable canonical `Constant.id`.

## 4. Truncation of Exact Constants (`...`)

When NIST tabulates post-2019 `computed_exact` constants such as `ReducedPlanckConstant` ($\hbar = h/(2\pi)$) or `FaradayConstant` ($F = N_{\text{A}} e$), it prints ~10–12 digits followed by `...` using `ROUND_DOWN` truncation—even when the true rational value is a short terminating decimal like `96485.3321233100184`. Chapter 8 details how DRUM's two-source precision model preserves NIST traceability while recovering full exactness.

## 5. Unit String Ambiguity

NIST ASCII tables write units as space-separated tokens with caret exponents (`J Hz^-1`, `m^3 kg^-1 s^-2`). Converting these reliably into **UCUM** codes and **BIPM SI Digital Framework** URIs requires an explicit curated mapping table (`data/units.yaml`), covered in Chapter 12.

## 6. Upstream NIST ASCII Errata & Omissions

Because archived `nist/<year>/allascii_<year>.txt` files are kept verbatim for provenance, Layer 3's `EXCESSIVE_VALUE_CHANGE` QA check (Chapter 13) surfaced a $10^{12}$ jump in `ElectromagneticPermeabilityOfVacuum` ($\mu_0$, `magnetic constant`) between `1998` and `2002`:

- **`nist/1998/allascii_1998.txt` (line 181)** prints `1 256 637.061 435 917...` (`N A^{-2}`), omitting the exponent.
- **Authoritative 1998 sources** — both `nist/1998/all_1998.pdf` and Mohr & Taylor (2000), *Rev. Mod. Phys.* **72**, Table XXIV, p. 448 — confirm the exact value $\mu_0 = 4\pi \times 10^{-7} = 12.566\,370\,614\dots \times 10^{-7}\text{ N A}^{-2}$.

Rather than editing the archived ASCII source file, `nist/repackage.py` maintains an explicit `NIST_ASCII_ERRATA` registry that matches the exact raw string and substitutes `12.566 370 614... e-7` (`12.566370614e-7`, `nist_exponent: -7`, matching `nist/1998/all_1998.pdf`, Mohr & Taylor 2000, and 2002–2014) during repackaging (documented in [Issue #23](https://github.com/codata/drum-constants/issues/23)).

Similarly, NIST's pre-2010 `allascii_<year>.txt` exports (`1998`, `2002`, and `2006`) omitted both `ElementaryCharge` ($e$) and `AtomicUnitOfCharge` ($A_{\text{e}}$), even though both values were published in `nist/<year>/all_<year>.pdf` (p. 1) and `nist/<year>/nonsi_<year>.pdf` (p. 1). `NIST_ASCII_OMISSIONS` in `nist/repackage.py` supplements those six entries deterministically during repackaging so the full 1998–2022 time series and formula dependencies remain intact ([Issue #24](https://github.com/codata/drum-constants/issues/24)).
