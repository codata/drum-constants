---
layout: layouts/chapter.njk
part: VI
partTitle: "Part VI — Technical Architecture"
order: 10
title: "10. Curation Pipeline & Git-Native YAML Architecture"
navTitle: "10. YAML Curation Pipeline"
permalink: /chapters/06-yaml-curation-pipeline/
---

All authoritative metadata, multilingual labels, external vocabulary crosswalks, algebraic formulas, and historical NIST release values live in five deterministically sorted, Git-tracked YAML files under `data/`:

| File | Entity | Records | Role |
|---|---|---:|---|
| `data/versions.yaml` | `VersionModel` | {{ generated.stats.release_count }} | CODATA release years (`1998`–`2022`) and ISO publication dates |
| `data/units.yaml` | `UnitModel` | {{ generated.stats.total_units }} | Physical units with `si_expression`, UCUM, and BIPM SI Reference Point IDs |
| `data/concepts.yaml` | `ConceptModel` | {{ generated.stats.total_concepts }} | Experimental SKOS concept hierarchy & Wikidata links |
| `data/quantities.yaml` | `QuantityModel` | {{ generated.stats.total_quantities }} | Measurable physical properties grouping constants |
| `data/constants.yaml` | `ConstantModel` | {{ generated.stats.total_constants }} | Constants, formulas, LaTeX symbols, external IDs, and {{ generated.stats.total_values }} versioned values |

## End-to-End Build Pipeline

1. **Extraction (`nist-repackage`)**: Raw NIST ASCII tables (`nist/<year>/allascii_<year>.txt`) are parsed into normalized CSV/JSON snapshots (`nist/<year>/allascii_<year>.json`) with canonical NIST ID resolution.
2. **Modular YAML Curation**: Contributors edit `data/*.yaml` directly via Git pull requests or through the hybrid browser/FastAPI editor (`codata-editor`), which validates Pydantic models live before saving.
3. **Validation, Packaging & Publication (`codata-constants build` + `codata-book-data`)**: A single pipeline validates all 4 layers, exports legacy JSON (`utils/codata_constants.json`) and CSV snapshots (`utils/csv/*.csv`), builds high-precision RDF (`dist/rdf/*.ttl` and `.jsonld`), compiles `docs/DATASET_REPORT.md`, and generates the data bundle for this static publication.

## Lossless String-First YAML Serialization

Standard YAML parsers silently coerce unquoted numeric scalars (turning `"6.6446573450e-27"` into an IEEE 754 `float` and stripping trailing significant zeros) or treat `"2022"` as an integer. To prevent any precision loss:

- `ConstantValueModel` (`utils/models.py`) enforces that `value`, `value_nist`, `uncertainty`, and `version` are **strings** validated by `Decimal`.
- `CodataYamlDumper` (`utils/dataset.py`) automatically double-quotes numeric, ISO date, and YAML-ambiguous scalars while sorting keys and omitting empty fields—ensuring clean, deterministic `git diff` reviews.
