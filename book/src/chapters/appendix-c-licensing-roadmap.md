---
layout: layouts/chapter.njk
part: Appendix
partTitle: "Appendices"
order: 16
title: "Appendix C: Licensing, Review Process & Roadmap"
navTitle: "C. Licensing & Roadmap"
permalink: /chapters/appendix-c-licensing-roadmap/
---

## Acknowledgments

This publication is prepared and stewarded by the **[CODATA DRUM Working Group](https://drum.codata.org/)** (Digital Representation of Units of Measurement), with thanks to its members and contributors for their guidance, metrological review, and ongoing feedback.

## Licensing

Consistent with [`LICENSING.md`](https://github.com/codata/drum-constants/blob/main/LICENSING.md) in the `drum-constants` repository:

- **Publication Prose, Knowledge Graph, Ontology & Data Assets — CC BY 4.0**: All chapters, reference pages, ontology definitions (`codata.ttl`), RDF graphs, JSON/CSV datasets, and documentation are licensed under the **[Creative Commons Attribution 4.0 International License (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)**.
- **Software & Build Scripts — Apache License 2.0**: All Python processing, validation, and static site build scripts are licensed under the **[Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0)**.

## Draft Review & Feedback

This publication is currently an **Initial Draft for Review and Comments** by the CODATA DRUM Working Group and the broader metrology and data science communities.

To suggest corrections, propose new sections, or report data discrepancies:
- Open an issue at [github.com/codata/drum-constants/issues](https://github.com/codata/drum-constants/issues)
- Email the DRUM Task Group at [drum@codata.org](mailto:drum@codata.org)

## Future Roadmap

- **CODATA Covariance & Correlation Matrix (`codata:Correlation`)**: Expose pairwise correlation coefficients from NIST `corrcoef` files so downstream consumers can propagate uncertainties across derived quantities with full covariance.
- **Concept Layer Stabilization**: Mature the experimental `codata:Concept` SKOS taxonomy in collaboration with DRUM Working Group domain experts.
- **CODATA 2026 Readiness**: Automated ingestion and diffing when the next quadrennial CODATA adjustment is published.
