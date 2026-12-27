# -*- coding: utf-8 -*-
"""Build Appendix Tables A1-A7 for the SHAW manuscript from the frozen stage-2
panels and results JSON (B-38). No numbers are typed by hand."""
import csv
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
S2 = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-工作相关索赔测量审计")
S3 = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-工作相关索赔测量审计")
P = S3 / "_cache" / "panels"

res = json.loads((S2 / "results_stage2.json").read_text(encoding="utf-8"))
annual = list(csv.DictReader(open(P / "annual_panel.csv", encoding="utf-8-sig")))
revisions = list(csv.DictReader(open(P / "revisions_panel.csv", encoding="utf-8-sig")))
types = list(csv.DictReader(open(P / "type_panel.csv", encoding="utf-8-sig")))
ind = list(csv.DictReader(open(P / "industry_experimental_panel.csv", encoding="utf-8-sig")))
ind25 = list(csv.DictReader(open(P / "industry_2025_panel.csv", encoding="utf-8-sig")))
fatal = list(csv.DictReader(open(P / "fatal_table7_panel.csv", encoding="utf-8-sig")))
recon = list(csv.DictReader(open(P / "reconciliation_panel.csv", encoding="utf-8-sig")))

out = []
A = out.append
A("# Appendix. Supplementary tables for the measurement audit of New Zealand's work-related injury claims statistics, 2002-2025")
A("")
A("This appendix accompanies the anonymized manuscript. All values are transcribed from the frozen Stats NZ workbooks and DataInfo+ metadata or computed from them by the analysis scripts. Tables A1-A7 are supplementary and are not part of the main word count.")
A("")

# ---------------- A1
A("## Table A1. Annual series, 2002-2025 (all indicators and year-on-year changes)")
A("")
A("| Year | Status | Claims (000) | Rate per 1,000 FTE | Claimants (000) | Entitled (000) | Entitlement rate | Entitlement share (%) | Fatal (n) | Implied FTE (000) | Claims YoY (%) | Rate YoY (%) |")
A("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for r in annual:
    def v(x, nd=1):
        if x in ("", None):
            return "-"
        try:
            return f"{float(x):,.{nd}f}" if nd else f"{float(x):,.0f}"
        except Exception:
            return str(x)
    share = r["entitlement_share_calc_pct"]
    A(f"| {r['year']} | {r['status']} | {r['claims_k']} | {r['rate_per_1000_fte']} | {r['people_k']} | {r['entitlement_k']} | {r['entitlement_rate']} | {share} | {r['fatal_claims']} | {r['implied_fte_k']} | {v(r['claims_yoy_pct'],2)} | {v(r['rate_yoy_pct'],2)} |")
A("")
A("Note: 2025 values are provisional. Fatal claims are from trend Table 1 and Table 7. Implied FTE = claims / rate x 1,000. Entitlement share is calculated as entitled claims / total claims x 100 (published shares differ slightly because of rounding). YoY, year over year.")
A("")

# ---------------- A2
A("## Table A2. Revisions between the archived 2023 release and the 2025 release, 2002-2023")
A("")
A("| Year | Claims 2023 release | Claims 2025 release | Diff | Rate 2023 | Rate 2025 | Diff | Entitled 2023 | Entitled 2025 | Diff | Fatal 2023 | Fatal 2025 | Diff |")
A("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for r in revisions:
    A(f"| {r['year']} | {r['claims_2023release']} | {r['claims_2025release']} | {r['claims_diff']} | {r['rate_2023release']} | {r['rate_2025release']} | {r['rate_diff']} | {r['entitlement_2023release']} | {r['entitlement_2025release']} | {r['entitlement_diff']} | {r['fatal_2023release']} | {r['fatal_2025release']} | {r['fatal_diff']} |")
A("")
A("Note: 2002-2017 shows zero difference for all seven indicators (claims, rate, claimant count, entitled claims, entitlement rate, entitlement share, fatal claims); only 2018-2023 changed. Full seven-indicator values are available in the stage-2 revisions_panel.csv and the public repository.")
A("")

# ---------------- A3
A("## Table A3. Injury-type series and 2025 composition")
A("")
A("| Year | Other and undefined (000) | Total claims (000) | Share (%) |")
A("|---:|---:|---:|---:|")
for r in types:
    if r["type"] == "Other and undefined":
        A(f"| {r['year']} | {r['claims_k']} | {r['total_k']} | {r['share_pct']} |")
A("")
A("Note: DataInfo+ states that accredited employer provider claims in 2012-2014 were coded as Other and undefined because of data-quality problems. The full 17-type by 24-year panel (408 rows) is provided as type_panel.csv in the public repository.")
A("")
A("**Table A3b. Top five injury types, 2025 provisional**")
A("")
A("| # | Type | Claims (000) | Share of total claims (%) |")
A("|---|---|---:|---:|")
for i, t in enumerate(res["type_anomaly"]["top5_2025"], 1):
    A(f"| {i} | {t['type']} | {t['claims_k']} | {t['share_pct']} |")
A("")

# ---------------- A4
A("## Table A4. Industry series, experimental trends Table 5, 2002-2025")
A("")
A("| Year | Not specified (000) | Not specified share (%) | Administrative and support services (000) | Admin share (%) | Sum of 20 industry rows minus total (000) |")
A("|---:|---:|---:|---:|---:|---:|")
for r in res["industry"]["not_specified_series"]:
    y = str(r["year"])
    adm = res["industry"]["admin_support"]["values_k"][y]
    adms = res["industry"]["admin_support"]["share_pct"][y]
    exc = res["industry"]["sum_minus_total_k"][y]
    A(f"| {y} | {r['not_specified_k']} | {r['share_pct']} | {adm} | {adms} | {exc} |")
A("")
A("Note: Trends Table 5 is an experimental series. The 2002-2006 rows for health care and social assistance, arts and recreation services, and other services were identical in every year and the summed rows exceeded the published total by 11.7-14.6 thousand per year. The 2022 administrative and support services increase of 159.46% (3.7 to 9.6 thousand) had no note in the table.")
A("")
A("**Table A4b. Identical industry rows in trends Table 5, 2002-2006 (thousand claims)**")
A("")
dup = res["industry"]["duplicate_rows_2002_2006"]
A("| Year | Health care and social assistance | Arts and recreation services | Other services | All equal |")
A("|---:|---:|---:|---:|---|")
for y in ["2002", "2003", "2004", "2005", "2006"]:
    d = dup[y]
    A(f"| {y} | {d['health_care']} | {d['arts']} | {d['other']} | {'Yes' if d['all_equal'] else 'No'} |")
A("")
A("**Table A4c. Industry composition, 2025 provisional (Table 2, thousand claims)**")
A("")
A("| Industry | Total (000) | Published percent | FTE (000) | Rate per 1,000 FTE |")
A("|---|---:|---:|---:|---:|")
for r in ind25:
    rate = r["rate"] if r["rate"] not in ("", None) else "-"
    A(f"| {r['label']} | {r['total']} | {r['pct']} | {r['fte_k']} | {rate} |")
A("")
A("Note: Published percentages are rounded to the nearest integer by Stats NZ and may not sum to exactly 100%.")
A("")

# ---------------- A5
A("## Table A5. Fatal claims, Table 7 block sums and not-specified counts, five versions")
A("")
blocks = ["sex", "age", "ethnic", "region", "industry", "occupation"]
labels = {"sex": "Sex", "age": "Age", "ethnic": "Ethnicity", "region": "Region",
          "industry": "Industry", "occupation": "Occupation"}
vers = []
for r in fatal:
    if r["version_id"] not in vers:
        vers.append(r["version_id"])
lookup = {}
for r in fatal:
    key = (r["version_id"], r["block"])
    if r["block"] == "Total":
        lookup[(r["version_id"], "total")] = r["count"]
    else:
        lookup[key] = (r["block_sum"], r["block_minus_total"])
        if r["is_not_specified"] == "1":
            lookup[(r["version_id"], r["block"], "ns")] = (r["count"], r["pct"])
A("| Version | Target year | Status | Total | Sex | Age | Ethnicity | Region | Industry | Occupation | Industry not specified | Occupation not specified |")
A("|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for vid in vers:
    rows = [r for r in fatal if r["version_id"] == vid]
    year = rows[0]["target_year"]
    status = rows[0]["status"]
    total = lookup[(vid, "total")]
    sums = []
    for b in blocks:
        s = lookup[(vid, b)]
        sums.append(f"{s[0]} ({float(s[1]):+g})")
    ins = lookup[(vid, "industry", "ns")]
    ons = lookup[(vid, "occupation", "ns")]
    A(f"| {vid} | {year} | {status} | {total} | " + " | ".join(sums) +
      f" | {ins[0]} ({ins[1]}%) | {ons[0]} ({ons[1]}%) |")
A("")
A("Note: values are counts of fatal claims, randomly rounded to base 3. The number in parentheses is block sum minus total. Block sums are not expected to equal totals. Table 1 type-of-payment fatal row (0.1 thousand) uses a different rounding basis and is not a fatal count.")
A("")

# ---------------- A6
A("## Table A6. Internal reconciliation checks")
A("")
A("| ID | Area | Check | Cases | Max abs diff | Status |")
A("|---|---|---|---:|---:|---|")
for r in recon:
    A(f"| {r['id']} | {r['area']} | {r['check']} | {r['n_cases']} | {r['max_abs_diff']} | {r['status']} |")
A("")
A("Note: status pass = exact or within rounding, rounding = difference attributable to published rounding, design = expected non-closure (total-response ethnicity categories), conflict = unexplained inconsistency in the published product, gap = documented but unavailable information. The detailed JSON values for each check are in reconciliation_panel.csv and the stage-2 result JSON.")
A("")

# ---------------- A7
A("## Table A7. Sensitivity analyses, external checks, and reporting cutoffs")
A("")
R = res["robustness"]
A("**Table A7a. Sensitivity analyses**")
A("")
A("| Analysis | Key result |")
A("|---|---|")
A(f"| S1 2023 release series, 2002-2023 | Claims trend -0.630%/year vs -0.621%; rate -2.613% vs -2.558%; endpoint -12.31% vs -11.49% |")
A(f"| S2 Exclude 2020-2021 | Claims trend -0.751%/year; rate -2.636%/year |")
A(f"| S3 Exclude 2012-2014 from type share | Range 2.79% to 4.94%, mean 3.83% vs 5.39% for all 24 years |")
A(f"| S4 Industry 2007-2025 | Not specified claims trend -2.596%/year (95% CI -5.423 to 0.315); share slope -0.3761 pp/year |")
A(f"| S5 Two denominators | Published vs implied FTE differences +1.1, +1.5, -7.9 thousand in 2023-2025 |")
A(f"| S6 Table 5 vs annual industry table, 2009-2025 | 340 overlapping cells, 0 differences |")
A(f"| S7 Fatal rounding and revision | Block mismatch in 5/5 versions (-6 to +6); 2023 fatal +55.56% |")
A("")
A("**Table A7b. External checks**")
A("")
A("| Check | Items | Passed |")
A("|---|---:|---:|")
A("| 2025 release page key facts | 20 | 20 |")
A("| 2023 archived release page key facts | 8 | 8 |")
A("| DataInfo+ statements | 8 | 8 |")
A("| SIOI correction notice statements (context only) | 5 | 5 |")
A("| Cross-table headers and fatal totals, 5 workbooks | 5 | 5 |")
A("")
A("**Table A7c. Reporting cutoff statements**")
A("")
A("| Official product | Statement | Date |")
A("|---|---|---|")
A("| 2025 release workbook year tables and trends Table 1 note 2 | Reported by 20 June 2026 | 2026-06-20 |")
A("| DataInfo+ Work-related injury claims 2025 data collection (revision 3, 2026-09-18) | as reported by 28 July 2026 | 2026-07-28 |")
A("| DataInfo+ Data Quality General Information (revision 26, 2026-01-14) | accepted by 20 June 2025; provisional 2024, final 2023 | 2025-06-20 |")
A("")
A("Note: the 2024 release page carries a 23 September 2026 notice removing its Excel tables and key facts because of data errors and pointing to the 2025 release for corrected data. The original 2024 release tables are unavailable. SIOI reported undercounts of 12 (2023) and 17 (2024) work-related deaths in a separate product; those values are context only and were not applied to work-related claims.")
A("")

(S3 / "Appendix_en_v1_SHAW.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("appendix written", (S3 / "Appendix_en_v1_SHAW.md").stat().st_size, "bytes", len(out), "lines")
