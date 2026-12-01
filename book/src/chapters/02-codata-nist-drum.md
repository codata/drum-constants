---
layout: layouts/chapter.njk
part: I
partTitle: "Part I — Foundations"
order: 2
title: "2. CODATA, TGFC, NIST, and the DRUM Initiative"
navTitle: "2. CODATA, NIST & DRUM"
permalink: /chapters/02-codata-nist-drum/
---

## The CODATA Task Group on Fundamental Constants (TGFC)

Since 1969, the [CODATA Task Group on Fundamental Physical Constants (TGFC)](https://codata.org/initiatives/data-science-and-stewardship/fundamental-physical-constants/) has published internationally recommended values of the basic constants and conversion factors of physics and chemistry. Since 1998, TGFC has performed a comprehensive **least-squares adjustment (LSA)** every four years (`1998`, `2002`, `2006`, `2010`, `2014`, `2018`, `2022`), combining all relevant experimental and theoretical data worldwide into a single self-consistent set.

## NIST as Canonical Publisher

The U.S. National Institute of Standards and Technology (NIST) hosts the Fundamental Constants Data Center and publishes each CODATA adjustment through **Standard Reference Database 121 (SRD 121)**, NIST Special Publications 959 and 961, and the [NIST Constants, Units, and Uncertainty (CUU)](https://physics.nist.gov/cuu/Constants/) website.

While NIST is the authoritative source of truth for the recommended values, its downloadable ASCII tables were historically designed for human reading rather than automated software, knowledge graphs, or AI agents.

## Why CODATA DRUM Digitized Fundamental Constants

The [CODATA Digital Representation of Units of Measurement (DRUM)](https://drum.codata.org/) Task Group works to make units of measurement and metrological reference data **FAIR** (Findable, Accessible, Interoperable, and Reusable) and machine-actionable.

The `drum-constants` project transforms the seven CODATA releases (1998–2022) into:

- **Deterministic, version-controlled YAML** (`data/*.yaml`) with strict string-first precision.
- **High-precision RDF/Turtle and JSON-LD** (`codata_constants.ttl`, `codata_constants.jsonld`) backed by a formal OWL/RDFS ontology (`codata.ttl`).
- **REST & SPARQL APIs** via the companion [DRUM Constants API](https://api.codata.org/drum/constants).
- **Cross-vocabulary harmonization** linking NIST identifiers to QUDT, UCUM, the BIPM SI Reference Point, and Wikidata.
