---
layout: layouts/chapter.njk
part: II
partTitle: "Part II — NIST Source Files"
order: 4
title: "4. Anatomy of NIST's Published Files (1998–2022)"
navTitle: "4. NIST Published Files"
permalink: /chapters/04-nist-files-anatomy/
---

For each CODATA adjustment (`1998`, `2002`, `2006`, `2010`, `2014`, `2018`, `2022`), NIST distributes several complementary artifacts under `nist/<year>/`:

- **`allascii_<year>.txt`**: Fixed-width ASCII master table listing quantity name, numerical value, uncertainty (from 2010 onward), and unit.
- **`corrcoef<year>.txt`**: Pairwise correlation coefficient matrix for jointly adjusted constants, which also happens to list NIST's internal short identifiers alongside constant names.
- **PDF publications**: `all_<year>.pdf`, `adopted_<year>.pdf`, `factors_<year>.pdf`, `nonsi_<year>.pdf`, `xray_<year>.pdf`, and the archival *Reviews of Modern Physics* / *JPCRD* papers. (For earlier 1969, 1973, and 1986 releases, only PDFs exist.)
- **NIST CUU Web Pages**: Individual constant pages (`https://pml.nist.gov/cgi-bin/cuu/Value?<nist_id>`) keyed by NIST's internal short identifier.

## Why Human-Readable ASCII Tables Break Machines

Although `allascii.txt` is plain text, it is formatted for visual inspection rather than automated ingestion:

1. Multi-line prose headers precede the tabular rows, with varying line counts across editions.
2. Numbers contain spaces every three digits for visual grouping.
3. Exact constants use sentinel text `(exact)` rather than `0`, and truncated exact constants end with `...`.
4. No canonical machine identifier column is present in `allascii.txt`—only a human-readable English name that occasionally changes spelling or abbreviation between editions.

The `nist/repackage.py` utility (`nist-repackage`) normalizes these raw files into clean CSV and JSON snapshots (`nist/<year>/allascii_<year>.json`), which Layer 4 validation cross-checks 1:1 against `data/constants.yaml`.
