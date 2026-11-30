---
layout: layouts/chapter.njk
part: VI
partTitle: "Part VI — Semantic Web & APIs"
order: 12
title: "12. Interoperability: BIPM SI Reference Point, QUDT, UCUM & Wikidata"
navTitle: "12. SI Reference Point & QUDT"
permalink: /chapters/12-si-reference-point-and-qudt/
---

A core mission of CODATA DRUM is **semantic interoperability**: ensuring that a constant or unit in `drum-constants` resolves cleanly across international metrological authorities and widely adopted ontologies.

## BIPM SI Digital Framework & SI Reference Point

The **Bureau International des Poids et Mesures (BIPM)** maintains the [SI Digital Framework](https://si-digital-framework.org/) and the **SI Reference Point** as the authoritative, machine-readable digital anchor for the International System of Units (SI).

### How DRUM Connects to the SI Reference Point

- **Defining Constants (`7 / 7`)**: All seven SI defining constants ($\Delta\nu_{\text{Cs}}, c, h, e, k, N_{\text{A}}, K_{\text{cd}}$) carry `ids.SI` mappings resolving to `https://si-digital-framework.org/constants/<si_id>` (`si-constant:` prefix in RDF).
- **Units of Measurement (`75 / 84`)**: Physical units in `data/units.yaml` carry `ids.SI` mappings resolving to `https://si-digital-framework.org/SI/units/<si_id>` (`si-unit:` prefix in RDF), linking CODATA constants directly to BIPM's canonical unit definitions.
- **Complementary Scope**: While the SI Reference Point focuses on the core SI defining constants and units, `drum-constants` bridges that authoritative anchor outward to the full 360-constant CODATA corpus (particle masses, QED ratios, X-ray standards, and atomic units).

## QUDT (Quantities, Units, Dimensions and Types)

[QUDT](https://qudt.org/) is one of the most widely deployed ontologies for quantities, units, and physical constants across engineering, linked data, and industrial knowledge graphs (`http://qudt.org/vocab/constant/`).

### Crosswalks & Entity Matching

- **Coverage**: `325` of `360` constants carry `ids.QUDT` mappings (`qudt:` prefix in RDF). The remaining unmapped entries (listed on the [Quality Dashboard](/quality/)) are primarily specialized nuclear/particle mass differences, 1990 conventional electrical unit ratios, and newer additions like $\Delta\nu_{\text{Cs}}$.
- **Alias & Shared-Node Handling**: In QUDT's Turtle vocabulary, multiple subject URIs occasionally share a single `qudt:quantityValue` node (for example, `ReducedPlanckConstant` and `PlanckConstantOver2Pi`). The DRUM `codata-compare-qudt` utility resolves both subject IDs and value-node IDs dynamically.

### Auditing & Updating QUDT Release Drift (`codata-compare-qudt`)

Because QUDT vocabularies are updated on an independent release cadence, many QUDT constant values historically remained pinned to earlier CODATA editions (such as `2006` or `2018`). `utils/compare_qudt.py` (`uv run codata-compare-qudt`) automates synchronization:

1. Compares QUDT's Turtle vocabulary (`https://qudt.org/3.5.0/vocab/constant`) against `codata_constants.json`.
2. Searches all historical CODATA releases (`1998`–`2022`) to identify which edition each outdated QUDT value matches.
3. Exports an updated QUDT Turtle file (`qudt_constants_constant.2022.ttl`) and companion Markdown changelog annotated with `skos:changeNote` and `dcterms:modified`.

## UCUM & Wikidata

- **UCUM (`75 / 84` units)**: Units in `data/units.yaml` map to [UCUM](https://ucum.org/) codes (`https://w3id.org/uom/<ucum_id>`). The 9 unmapped units are the specialized 1990 conventional electrical units (`VXC`, `ohmXC`, `AXC`, `CXC`, `FXC`, `HXC`, `WXC`, `CXC_mol-1`, `Hz_VXC-1`), which fall outside standard UCUM syntax.
- **Wikidata**: Selected concepts and units carry `WIKIDATA` entity links (`https://www.wikidata.org/wiki/Q...`), providing a bridge to open encyclopedic knowledge graphs.
