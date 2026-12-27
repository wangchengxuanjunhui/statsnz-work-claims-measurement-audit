# Stats NZ work-related injury claims measurement audit, 2002-2025

Reproducible measurement audit of Statistics New Zealand's annual work-related injury claims statistics (2025 release, published 23 September 2026, and the archived 2023 release). The study is descriptive; it records the published statistics and metadata as published and does not correct or replace the source tables.

## Repository contents

- `data/panels/`: derived annual, revision, injury-type, industry, fatal-table-7 and reconciliation panels (CSV).
- `data/stage2/`: analysis plan, data dictionary, results JSON, independent verification JSON and number-reconciliation records.
- `data/stage1/`: stage-1 feasibility and literature-verification records, plus six summary CSVs.
- `data/official_snapshots/`: the 16 frozen official source files (workbooks, release pages, DataInfo+ snapshots, SIOI notice) with their original names.
- `figures/`: three 600-dpi manuscript figures in PNG and TIFF, source CSVs, manifest and figure verification result.
- `gates/`: number-verification result, STROBE checklist, writing-gate reports, gate C results and the quality-gate report.
- `scripts/`: extraction, panel-building, analysis, verification, figure-generation and gate scripts.

## No pre-publication copy

In accordance with the target journal's editorial policy, this repository does not contain the manuscript, abstract, cover letter or preprint. The anonymized manuscript is submitted through the journal's double-anonymized review system. After publication, the manuscript may be deposited separately in accordance with the journal's policy.

## Data sources

Stats NZ. Injury statistics - work-related claims: 2025 (published 23 September 2026). https://www.stats.govt.nz/information-releases/injury-statistics-work-related-claims-2025/
Stats NZ. Injury statistics - work-related claims: 2023 (archived release). https://www.stats.govt.nz/information-releases/injury-statistics-work-related-claims-2023/
Stats NZ DataInfo+ metadata: https://datainfoplus.stats.govt.nz/
Stats NZ. Serious injury outcome indicators: 2000-2025 (correction notice, 25 November 2026). https://www.stats.govt.nz/information-releases/serious-injury-outcome-indicators-2000-2025/

Files were frozen on 27 December 2026. Hashes are recorded in the stage-1 and stage-2 manifests and in the stage-3 cache manifest.

## Reproduce

Run the scripts in `scripts/` in order: stage-1 checks and analysis, `stage2_build_stage2_statsnz.py`, `stage2_verify_stage2_statsnz.py`, `stage2_verify_doc_numbers_statsnz_stage2.py`, `stage3_make_figures_statsnz.py`, `stage3_verify_figures_statsnz.py`, `stage3_build_appendix_statsnz.py`, `stage3_verify_numbers_statsnz.py` and `stage3_run_gate_c_statsnz.py`. Python 3 with openpyxl, numpy, matplotlib, Pillow and PyMuPDF is required. No individual-level data are included.
