---
layout: layouts/chapter.njk
part: IV
partTitle: "Part IV — Semantic Web & APIs"
order: 7
title: "7. Using the Data: Downloads, REST API, SPARQL & AI Agents"
navTitle: "7. Downloads, API & SPARQL"
permalink: /chapters/13-using-the-data/
---

## Bulk Data Downloads

All generated artifacts are published directly in the [codata/drum-constants](https://github.com/codata/drum-constants) repository under **CC BY 4.0**:

- **RDF Turtle**: `dist/rdf/codata_constants.ttl`
- **OWL/RDFS Ontology**: `dist/rdf/codata.ttl`
- **JSON-LD**: `dist/rdf/codata_constants.jsonld`
- **Master JSON**: `utils/codata_constants.json`
- **CSV Snapshots**: `utils/csv/*.csv`

## Companion DRUM Constants API

The experimental [DRUM Constants API](https://api.codata.org/drum/constants) (`drum-api`) serves the RDF knowledge graph over FastAPI with full HTTP content negotiation (`Accept` header or `?format=json|jsonld|turtle|rdfxml|ntriples|html`):

- `GET /constants` — Filter by `?q=`, `?version=`, `?role=`, `?is_exact=`, `?recommended_numeric_type=`, `?unit=`.
- `GET /constants/{id}` — Retrieve full constant metadata, formula DAG links, and historical values (also supports symbol aliases such as `h`, `c`, `hbar`).
- `GET /explorer` — Interactive read-only viewer for scientists.
- `GET /sparql` & `POST /sparql` — W3C SPARQL 1.1 query endpoint and web console.

## SPARQL Cookbook

Query all 2022 exact defining constants and their values directly in the [DRUM SPARQL Console](https://api.codata.org/drum/constants/sparql):

```sparql
PREFIX codata: <https://w3id.org/codata/model/>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX dcterms: <http://purl.org/dc/terms/>

SELECT ?constant ?label ?value WHERE {
    ?cv dcterms:isVersionOf ?constant ;
        codata:version "2022" ;
        codata:adjustmentRole "defining" ;
        codata:value ?value .
    ?constant skos:prefLabel ?label .
    FILTER(lang(?label) = "en")
}
ORDER BY ?label
```

## Precision-Safe Coding & AI/LLM Grounding

- **Use `Decimal` for high-precision constants**: Standard IEEE 754 `float64` loses precision on **{{ generated.stats.storage_2022.decimal }}** active CODATA 2022 constants. Always parse `codata:value` as `Decimal` (Python) or `BigDecimal` (Java/Rust) when exactness matters.
- **Grounding AI Agents**: Rather than relying on an LLM's parametric memory (which frequently confuses 2014 vs. 2022 values or truncates digits), ground scientific agents via `GET /constants/{id}` JSON-LD or the canonical `data/constants.yaml` dataset.
