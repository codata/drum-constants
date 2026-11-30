---
layout: layouts/chapter.njk
part: VI
partTitle: "Part VI — Semantic Web & APIs"
order: 11
title: "11. The CODATA Semantic Model & OWL Ontology"
navTitle: "11. Semantic Model & Ontology"
permalink: /chapters/11-semantic-model-ontology/
---

The formal OWL/RDFS ontology (`docs/codata.ttl` / `dist/rdf/codata.ttl`) models CODATA fundamental constants as a Linked Data knowledge graph under the persistent `https://w3id.org/codata/` namespace.

## Core Ontology Classes

1. **`codata:Constant`** (`https://w3id.org/codata/constants/<id>`): A physical constant with multilingual `skos:prefLabel` (`@en`/`@fr`), `codata:hasSymbol` (LaTeX), `codata:formula`, `codata:formulaLatex`, `codata:derivedFrom`, `schema:identifier` cross-references, and `owl:deprecated true` when retired.
2. **`codata:ConstantValue`** (`https://w3id.org/codata/constants/<id>/<version>`): A release-specific value node linked via `dcterms:isVersionOf` and `codata:version`, carrying `codata:adjustmentRole`, `codata:isComputed`, `codata:valueSource`, `codata:nistValue`, and IEEE 754 storage metadata (`codata:significantDigits`, `codata:fitsFloat32`, `codata:fitsFloat64`, `codata:recommendedNumericType`).
3. **`codata:Version`** (`https://w3id.org/codata/constants/versions/<year>`): Release metadata (`1998`–`2022`) with `dcterms:issued`.
4. **`codata:Unit`** (`https://w3id.org/codata/units/<id>`): Measurement unit with `ucum:ucum`, `ucum:si_expression`, and BIPM SI Digital Framework links.
5. **`codata:Quantity`** (`https://w3id.org/codata/quantities/<id>`): Physical measurable property grouping one or more constants.
6. **`codata:Concept`** (`https://w3id.org/codata/concepts/<id>`): Taxonomic node in the SKOS concept hierarchy.

## Triple-Representation Numeric Serialization

To support both exact decimal consumers and standard SPARQL `xsd:double` arithmetic without loss, every `codata:ConstantValue` emits three synchronized literals:
- `codata:value` (`xsd:string`): Master canonical decimal string.
- `codata:valueDecimal` (`xsd:decimal`): Fixed-point base-10 literal (since W3C `xsd:decimal` and Turtle prohibit `e-34` exponent syntax).
- `codata:valueFloat` (`xsd:double`): Scientific notation for SPARQL numeric comparison.

## Experimental Concept Layer (Research in Progress)

> **Experimental Notice**: The **`codata:Concept`** and SKOS taxonomic hierarchy (`data/concepts.yaml`, browsable in the [Experimental Concept Taxonomy](/taxonomy/)) is **highly experimental and research in progress**. Its class boundaries, `skos:broader` / `dcterms:hasPart` decomposition rules, and definitions are under active investigation by the DRUM Working Group and should not yet be treated as a frozen normative taxonomy.
