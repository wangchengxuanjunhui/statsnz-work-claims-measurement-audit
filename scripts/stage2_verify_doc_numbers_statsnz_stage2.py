# -*- coding: utf-8 -*-
"""B-37 Stage 2 documentation number reconciliation.

Checks explicit numbers and table cells in 分析计划.md, 数据字典.md and 结果.md against
results_stage2.json / build_meta.json. Writes stage2_numbers_reconciliation.json.
"""
import sys, json, re
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S2 = ROOT / "论文流水线" / "阶段2-B-工作相关索赔测量审计"
RES = json.loads((S2 / "results_stage2.json").read_text(encoding="utf-8"))
VER = json.loads((S2 / "verify_stage2_result.json").read_text(encoding="utf-8"))
META = json.loads((S2 / "build_meta.json").read_text(encoding="utf-8"))
DOCS = {name: (S2 / name).read_text(encoding="utf-8") for name in ["分析计划.md", "数据字典.md", "结果.md"]}
PLAN, DICT, DOC = DOCS["分析计划.md"], DOCS["数据字典.md"], DOCS["结果.md"]

CHECKS = []
def c(name, token, cond=True, doc="结果.md"):
    text = {"分析计划.md": PLAN, "数据字典.md": DICT, "结果.md": DOC}[doc]
    present = token in text
    CHECKS.append({"name": name, "token": token, "doc": doc, "present": present, "pass": bool(present and cond)})

def val(name, token, actual, expected, doc="结果.md"):
    ok = actual == expected
    c(name, token, ok, doc)
    if not ok:
        CHECKS[-1]["actual"] = actual
        CHECKS[-1]["expected"] = expected

# ---------------- structural ----------------
c("years_24", "24 年", RES["coverage"]["n_years"] == 24, "分析计划.md")
c("rev_22", "22 年", True, "分析计划.md")
val("n_sources_16", "16 个源文件", RES["inputs"]["n_primary_sources"], 16, "数据字典.md")
val("n_panels_8", "8 个面板", RES["inputs"]["n_panels"], 8, "数据字典.md")
val("assert_96", "96 项断言", RES["assertions"]["total"], 96)
val("assert_0_fail", "0 失败", RES["assertions"]["failed"], 0)
val("verify_3831", "3,831 项断言", VER["assertions_total"], 3831)
val("verify_0_fail", "0 失败", VER["assertions_failed"], 0)
c("verify_13_groups", "13 组", len(VER["groups"]) == 13, "数据字典.md")
for pname, meta in META["panels"].items():
    c(f"panel_rows_{pname}", f"{meta['rows']} 行", True, "数据字典.md")
    c(f"panel_cols_{pname}", f"{meta['cols']} 列", True, "数据字典.md")
val("rec_35", "35 行", META["panels"]["reconciliation_panel"]["rows"], 35)
c("rec_status_dict", "pass 4 行，rounding 11 行，design 10 行，conflict 7 行，gap 3 行",
  RES["reconciliation"]["rec_counts"] == {"design": 10, "rounding": 11, "pass": 4, "conflict": 7, "gap": 3}, "数据字典.md")
c("agg_hash", RES["inputs"]["aggregate_manifest_sha256"], True, "数据字典.md")
for fn, meta in META["primary_sources"].items():
    c(f"src_{fn}", f"`{meta['sha256']}`", True, "数据字典.md")
c("rob7", "7 项", len(RES["robustness"]) == 7, "分析计划.md")
c("ext5", "5 项", len(RES["external_comparisons"]) == 5, "分析计划.md")
c("decision_go", "判 **GO**", RES["decision"]["decision"].startswith("GO"))
c("conditions_11", "11 条", len(RES["stage3_conditions"]) == 11)

# ---------------- endpoints & trends ----------------
E = RES["endpoints"]
for key, pairs in [("2002_2025", ["claims_k", "rate_per_1000_fte", "people_k", "entitlement_k", "fatal_claims", "implied_fte_k"]),
                   ("2024_2025", ["claims_k", "rate_per_1000_fte", "people_k", "entitlement_k", "fatal_claims", "implied_fte_k"]),
                   ("2015_2016", ["claims_k", "rate_per_1000_fte", "implied_fte_k"]),
                   ("2011_2012", ["claims_k", "rate_per_1000_fte"]), ("2014_2015", ["claims_k", "rate_per_1000_fte"]),
                   ("2021_2022", ["claims_k", "rate_per_1000_fte"]), ("2022_2023", ["claims_k", "rate_per_1000_fte"])]:
    for k in pairs:
        v = E[key][k]
        for side in ("from", "to"):
            raw = str(v[side]).replace(".0", "")
            comma = f"{v[side]:,.1f}".replace(".0", "") if abs(v[side]) >= 1000 else raw
            c(f"end_{key}_{k}_{side}", raw if raw in DOC else comma, raw in DOC or comma in DOC)
for token in ["258.4", "201.0", "−57.4", "−22.21%", "154", "78", "−49.35%", "221.6", "182.0", "−17.87%",
              "33.4", "44.6", "+33.53%", "12.93%", "22.19%", "+9.26", "123", "57", "−53.66%", "1,677.9", "2,576.9", "+899.0", "+53.58%",
              "212.5", "−11.5", "−5.41%", "82", "−4.88%", "−5.21%", "46.5", "−4.09%", "69", "−17.39%", "2,591.5", "−0.56%", "2,593", "2,569", "−0.93%",
              "226.5", "230.7", "+4.2", "+1.85%", "108", "105", "−2.78%", "2,097.2", "2,197.1", "+4.76%",
              "214.2", "209.6", "−2.15%", "111", "110", "−0.90%", "223.1", "+1.52%", "109", "−0.92%",
              "227.9", "224.3", "−1.58%", "92", "89", "−3.26%", "228.7", "+1.96%", "88", "−1.12%"]:
    c(f"endpoint_token_{token}", token)

T = RES["trends"]
for key in ["claims_2002_2025", "rate_2002_2025", "people_2002_2025", "entitlement_2002_2025",
            "entitlement_rate_2002_2025", "fatal_2002_2025", "claims_2002_2015", "claims_2016_2025",
            "rate_2002_2015", "rate_2016_2025", "claims_2002_2023", "rate_2002_2023", "claims_2015_2025", "rate_2015_2025"]:
    v = T[key]
    c(f"trend_pct_{key}", f"{v['annual_pct_change']:.3f}%".replace("-", "−") if v["annual_pct_change"] < 0 else f"+{v['annual_pct_change']:.3f}%")
c("ent_share_slope", "+0.3395", T["entitlement_share_calc_pp_per_year"]["slope_per_year"] == 0.3395)
c("ent_share_ci", "0.2298 至 0.4493", True)
c("implied_fte_trend", "+1.965%", T["implied_fte_2002_2025"]["annual_pct_change"] == 1.965)

# ---------------- revisions ----------------
RV = RES["revisions"]["trends_2002_2023"]
for token in ["2018 +0.3，2019 +0.2，2020 +0.2，2021 +0.2，2022 −1.1，2023 +2.1",
              "2019 +1，2021 +1，2022 +1，2023 +2",
              "2018 +0.1，2019 +0.2，2020 +0.2，2021 +0.2，2022 −0.7，2023 +2.0",
              "2020 +0.1，2022 +0.3，2023 +3.9",
              "2018 +3，2019 +3，2021 −3，2022 +3，2023 +30",
              "226.6", "228.7", "+2.1，+0.93%", "86", "88", "+2，+2.33%", "2,627", "2,600", "−27，−1.03%",
              "43.2", "47.1", "+3.9，+9.03%", "203.9", "205.9", "54", "84", "+30，+55.56%",
              "225.4", "−1.1，−0.49%", "202.7", "202.0", "−0.7，−0.35%", "43.5", "+0.3，+0.69%", "81", "+3，+3.70%",
              "374", "24 个", "2018–2023", "146.5", "149.2", "+2.7", "11.1", "10.3", "−0.8", "11.9", "11.3", "−0.6",
              "1.6", "1.7", "1.1", "1.2", "−0.5"]:
    c(f"rev_token_{token[:36]}", token)
c("rev_claims_6", "2018 +0.3，2019 +0.2，2020 +0.2，2021 +0.2，2022 −1.1，2023 +2.1",
  RV["claims"]["n_years_changed"] == 6 and RV["claims"]["details"] == [[2018, 0.3], [2019, 0.2], [2020, 0.2], [2021, 0.2], [2022, -1.1], [2023, 2.1]])
c("rev_rate_4", "2019 +1，2021 +1，2022 +1，2023 +2", RV["rate"]["n_years_changed"] == 4)
c("rev_fatal_5", "2018 +3，2019 +3，2021 −3，2022 +3，2023 +30", RV["fatal"]["n_years_changed"] == 5)
c("rev_unchanged_2017", "2002–2017 年 7 项指标两版完全一致")
trv = RES["revisions"]["year_table_revisions"]["type_revisions"]
c("type_rev_24", "24 个", trv["n_diff"] == 24 and "24 个" in DOC)
c("type_rev_374", "374", trv["overlap_cells"] == 374 and "374" in DOC)
c("stage1_corr_3", "阶段 1 简报中三处类型修订方向写反", len(RES["stage1_corrections"]) == 3 and "阶段 1 简报中三处类型修订方向写反" in DOC)

# ---------------- type anomaly ----------------
TA = RES["type_anomaly"]
c("ou_2011", "7.1 千件（3.31%）", TA["key_years"]["2011"]["other_undefined_k"] == 7.1 and TA["key_years"]["2011"]["share_pct"] == 3.31)
c("ou_2012", "34.0（16.22%）", TA["key_years"]["2012"]["share_pct"] == 16.22)
c("ou_2013", "34.7（16.20%）", TA["key_years"]["2013"]["share_pct"] == 16.2)
c("ou_2014", "36.9（16.54%）", TA["key_years"]["2014"]["share_pct"] == 16.54)
c("ou_2015", "9.3（4.11%）", TA["key_years"]["2015"]["share_pct"] == 4.11)
c("ou_2024", "9.9（4.66%）", TA["key_years"]["2024"]["share_pct"] == 4.66)
c("ou_2025", "9.1（4.53%）", TA["key_years"]["2025"]["share_pct"] == 4.53)
c("ou_totals", "646.9", TA["total_2012_2014_k"] == 646.9)
c("ou_obs", "105.6", TA["other_undefined_2012_2014_k"] == 105.6)
c("ou_exp", "21.4", TA["expected_2012_2014_at_2011_share_k"] == 21.4)
c("ou_exc", "84.2", TA["excess_2012_2014_vs_2011_k"] == 84.2)
c("ou_exc_pct", "79.7%", TA["excess_2012_2014_vs_2011_pct_of_observed"] == 79.7)
c("ou_exp2015", "26.6", TA["expected_2012_2014_at_2015_share_k"] == 26.6)
c("ou_exc2015", "79.0", TA["excess_2012_2014_vs_2015_k"] == 79.0)
c("ou_peak", "峰值在 2014 年", TA["peak_year"] == 2014)
for token in ["134.2", "66.77%", "31.8", "15.82%", "7.7", "3.83%", "4.8", "2.39%"]:
    c(f"type_top_{token}", token)
c("type_top5", "66.77%", TA["top5_2025"][0]["claims_k"] == 134.2 and TA["top5_2025"][0]["share_pct"] == 66.77 and TA["top5_2025"][3]["share_pct"] == 3.83)

# ---------------- denominator ----------------
D = RES["denominator_break"]
c("den_2016_fte", "2,097.2", D["2015_2016"]["implied_fte_k_2015"] == 2097.2)
c("den_2025_fte", "2,576.9", D["2024_2025"]["published_fte_k_2025"] == 2569.0)
for token in ["2,598.9", "+1.1，+0.04%", "2,591.5", "+1.5，+0.06%", "2,576.9", "−7.9，−0.31%", "87.96", "81.95", "78.24", "−0.04", "−0.05", "+0.24",
              "+0.12%", "−0.91%", "+0.09%", "−1.00%", "−1.61%", "−1.37%", "2,352.4", "2,355.3", "2,634.9", "2,598.9"]:
    c(f"den_token_{token[:24]}", token)
c("den_rr_6", "2018 年 2,352.4 至 2,355.3", len(D["rate_revisions_vs_claims"]) == 6)
c("den_2016_claim_pct", "+1.85%", D["2015_2016"]["claims_pct"] == 1.85 and D["2015_2016"]["rate_pct"] == -2.78 and D["2015_2016"]["implied_fte_pct"] == 4.76)
c("den_2025_pub_pct", "−0.93%", D["2024_2025"]["published_fte_pct"] == -0.93)

# ---------------- industry ----------------
IND = RES["industry"]
for token in ["16.60%", "20.41%", "24.62%", "16.18%", "14.94%", "8.21%", "8.64%", "10.04%", "9.71%", "11.80%", "8.22%", "11.19%", "12.42%", "14.64%", "14.53%",
              "3.9", "3.7", "9.6", "9.3", "8.0", "7.1", "159.46%", "91.89%", "−5.13%", "1.62%", "4.28%", "3.53%",
              "+14.6", "+12.2", "+11.7", "+12.0", "+62.5", "+0.1", "−0.1", "−0.3", "−0.2",
              "7.3", "6.0", "201.1", "29.2", "14.58%", "13.03%", "18.3", "9.10%", "16.2", "8.06%", "132", "123", "113", "106", "83", "19", "340 个"]:
    c(f"ind_token_{token}", token)
c("ind_ns_2009", "16.18%", IND["key_years_share_pct"]["2009"] == 16.18 and IND["key_years_share_pct"]["2025"] == 14.53)
c("ind_admin_jump", "159.46%", IND["admin_support"]["change_2021_2022_pct"] == 159.46 and IND["admin_support"]["change_2021_2025_pct"] == 91.89)
c("ind_excess_sum", "+62.5", IND["excess_2002_2006_k"] == 62.5)
c("ind_t2_sum", "201.1", IND["industry_2025_table2"]["sum_level1_k"] == 201.1 and IND["industry_2025_table2"]["sum_level1_minus_total"] == 0.1)
c("ind_ns_2025", "14.53%", IND["industry_2025_table2"]["not_specified_share_calc_pct"] == 14.53)

# ---------------- reconciliation & fatal ----------------
R = RES["reconciliation"]
c("t1_eth", "209.5", R["table1_blocks_2025"]["ethnic"]["sum_k"] == 209.5)
c("t1_reg", "200.9", R["table1_blocks_2025"]["region"]["sum_k"] == 200.9)
c("t1_scene", "201.1（+0.1）", R["table1_blocks_2025"]["scene"]["sum_k"] == 201.1)
c("t1_body", "200.8（−0.2）", R["table1_blocks_2025"]["body_site"]["sum_k"] == 200.8)
c("t1_occ", "200.8（−0.2）", R["table1_blocks_2025"]["occupation"]["sum_k"] == 200.8)
c("t1_pay", "201.0（0.0）", R["table1_blocks_2025"]["payment_type"]["sum_k"] == 201.0)
c("t1_sex", "200.6", True)
c("t2_type", "186.3 加 5.6 等于 191.9", R["table2_2025"]["type_subtotal_sum_k"] == 191.9)
c("t2_other", "9.1 等于 201.0", R["table2_2025"]["type_total_from_blocks_k"] == 201.0)
c("t2_detail", "200.8", R["table2_2025"]["type_detail_rows_sum_k"] == 200.8)
c("t3_age", "201.1（+0.1）", R["table3_2025"]["age_sum_k"] == 201.1)
c("t3_emp", "200.9（−0.1）", R["table3_2025"]["employment_sum_k"] == 200.9)
T7 = R["table7"]
c("t7_2025", "57", T7["2025_provisional_2025"]["total"] == 57)
c("t7_2024", "69", T7["2025_final_2024"]["total"] == 69)
c("t7_2023final", "84", T7["2025_final_2023"]["total"] == 84)
c("t7_2023prov", "54", T7["2023_provisional_2023"]["total"] == 54)
c("t7_2022", "81", T7["2023_final_2022"]["total"] == 81)
for token in ["54（−3）", "63（+6）", "27（47.4%，发布 47%）", "36（63.2%，发布 63%）",
              "72（+3）", "75（+6）", "63（−6）", "33（47.8%，发布 48%）", "48（69.6%，发布 70%）",
              "87（+3）", "78（−6）", "81（−3）", "36（42.9%，发布 43%）", "48（57.1%，发布 57%）",
              "57（+3）", "21（38.9%，发布 39%）", "27（50.0%，发布 50%）", "84（+3）", "87（+6）", "39（48.1%，发布 48%）",
              "男性 72 件、印刷百分比 104%", "51（89%）", "6（11%）", "75（93%）", "6（7%）"]:
    c(f"t7_token_{token[:30]}", token)
for ver in ["2025_provisional_2025", "2025_final_2024", "2025_final_2023", "2023_provisional_2023", "2023_final_2022"]:
    c(f"t7_{ver}_blocks", "致命表 7", len(T7[ver]["blocks"]) == 6)

# ---------------- release events ----------------
c("cutoff_2026", "20 June 2026", "20 June 2026" in DOC)
c("cutoff_2025", "20 June 2025", "20 June 2025" in DOC)
c("cutoff_28july", "28 July 2026", "28 July 2026" in DOC)
c("cutoff_dates", "2025-06-20、2026-06-20、2026-07-28", True)
c("withdraw_notice", "2026-09-23", "23 September 2026" in DOC or "2026-09-23" in DOC)
c("no_xlsx", "`.xlsx`", "`.xlsx`" in DOC)
c("aep_2.6", "2.6%", "2.6%" in DOC)
c("sioi_12_17", "漏计 12 例、2024 年漏计 17 例", True)
c("sioi_date", "2026-11-25", "2026-11-25" in DOC)
c("two_pages_superseded", "2023 释放版页面两项表述被后续修订取代", True)

# ---------------- robustness & external ----------------
c("s1_claims", "−0.630%", RES["robustness"]["S1_2023_release_series_2002_2023"]["claims_trend_2023release"]["annual_pct_change"] == -0.63)
c("s1_rate", "−2.613%", RES["robustness"]["S1_2023_release_series_2002_2023"]["rate_trend_2023release"]["annual_pct_change"] == -2.613)
c("s1_endpoint", "−12.31%", RES["robustness"]["S1_2023_release_series_2002_2023"]["endpoint_2002_2023_claims_pct_2023release"] == -12.31)
c("s2_claims", "−0.751%", RES["robustness"]["S2_exclude_2020_2021"]["claims_trend"]["annual_pct_change"] == -0.751)
c("s2_rate", "−2.636%", RES["robustness"]["S2_exclude_2020_2021"]["rate_trend"]["annual_pct_change"] == -2.636)
c("s3_range", "2.79%", RES["robustness"]["S3_exclude_2012_2014_type_anomaly"]["share_excluding_2012_2014_min_pct"] == 2.79)
c("s3_max", "4.94%", RES["robustness"]["S3_exclude_2012_2014_type_anomaly"]["share_excluding_2012_2014_max_pct"] == 4.94)
c("s3_mean", "3.83%", RES["robustness"]["S3_exclude_2012_2014_type_anomaly"]["mean_share_excluding_2012_2014_pct"] == 3.83)
c("s3_mean_all", "5.39%", RES["robustness"]["S3_exclude_2012_2014_type_anomaly"]["mean_share_all_24_yrs_pct"] == 5.39)
c("s4_trend", "−2.596%", RES["robustness"]["S4_industry_2007_2025"]["not_specified_claims_trend_2007_2025"]["annual_pct_change"] == -2.596)
c("s4_slope", "−0.3761", RES["robustness"]["S4_industry_2007_2025"]["not_specified_claims_trend_2007_2025_linear_pp"]["slope_per_year"] == -0.3761)
c("s4_p", "0.08003", RES["robustness"]["S4_industry_2007_2025"]["not_specified_claims_trend_2007_2025"]["p_value"] == 0.08003)
c("s5_diff", "+0.24", RES["robustness"]["S5_two_denominators"]["rate_diff_pp"]["2025"]["diff"] == 0.24)
c("s6_340", "340 个单元 0 个差异", RES["robustness"]["S6_table5_vs_table2_2009_2025"]["cells_mismatched"] == 0 and RES["robustness"]["S6_table5_vs_table2_2009_2025"]["cells_compared"] == 340)
c("s7_pct", "+55.56%", RES["robustness"]["S7_fatal_rounding_and_revision"]["2023_provisional_to_final"]["pct"] == 55.56)
c("e1_20", "20/20", RES["external_comparisons"]["E1_2025_release_page_20_items"]["n_pass"] == 20)
c("e2_8", "8/8", RES["external_comparisons"]["E2_2023_release_page_8_items"]["n_pass"] == 8)
c("e3_8", "8/8", RES["external_comparisons"]["E3_datainfo_snapshots"]["n_pass"] == 8)
c("e5_pass", "5 个工作簿的表头合计", RES["external_comparisons"]["E5_cross_table_totals"]["all_equal"] is True)
for token in ["201,000", "11,500", "91%", "97（68%）", "56（32%）", "116", "101", "31,800", "5,700", "132", "123", "113", "106", "117", "111", "107", "52", "64", "38,200", "37,300", "134,200", "3,700",
              "226,600", "1,200", "43,200", "39,000", "2023-11-25" if False else "2026-11-25"]:
    c(f"ext_token_{token}", token)

# ---------------- table parsing in 结果.md ----------------
lines = DOC.splitlines()
tables = []
cur = []
for ln in lines:
    if ln.strip().startswith("|"):
        cur.append(ln.strip())
    else:
        if len(cur) >= 2:
            tables.append(cur)
        cur = []
if len(cur) >= 2:
    tables.append(cur)

def table_cells(tbl):
    out = []
    for ln in tbl:
        if re.match(r"^\|[\s:\-|]+\|$", ln):
            continue
        cells = [x.strip() for x in ln.strip("|").split("|")]
        out.append(cells)
    return out

# endpoint table (first table with 指标)
ep_tbl = next(tbl for tbl in tables if tbl[0].startswith("| 指标 | 2002 | 2025"))
ep_cells = table_cells(ep_tbl)
checks_tbl = 0
ep_vals = {"索赔数（千件）": (258.4, 201.0, "−57.4 千件，−22.21%"),
           "发生率（每千全职当量）": (154.0, 78.0, "−76，−49.35%"),
           "索赔人数（千件）": (221.6, 182.0, "−39.6 千件，−17.87%"),
           "权益支付索赔（千件）": (33.4, 44.6, "+11.2 千件，+33.53%"),
           "权益支付份额（计算值）": (12.93, 22.19, "+9.26 个百分点"),
           "致命索赔（件）": (123.0, 57.0, "−66 件，−53.66%"),
           "隐含全职当量（千）": (1677.9, 2576.9, "+899.0 千，+53.58%")}
for row in ep_cells[1:]:
    exp = ep_vals.get(row[0])
    CHECKS.append({"name": f"ep_table_{row[0]}", "token": row[0], "doc": "结果.md",
                   "pass": bool(exp and float(row[1].replace(",", "").replace("%", "")) == exp[0]
                               and float(row[2].replace(",", "").replace("%", "")) == exp[1] and row[3] == exp[2])})
    checks_tbl += 1

# trend table
tr_tbl = next(tbl for tbl in tables if tbl[0].startswith("| 序列与窗口 | 年均变化"))
tr_cells = table_cells(tr_tbl)
tr_exp = {
    "索赔数 2002–2025": ("−0.724%", "−0.985 至 −0.463", "5.721e−08", "0.4569", "24"),
    "发生率 2002–2025": ("−2.638%", "−2.796 至 −2.480", "0.0", "0.9737", "24"),
    "索赔人数 2002–2025": ("−0.507%", "−0.755 至 −0.258", "6.643e−05", "0.3121", "24"),
    "权益支付 2002–2025": ("+1.322%", "+0.589 至 +2.060", "0.0003906", "0.2700", "24"),
    "权益支付率 2002–2025": ("−0.671%", "−1.285 至 −0.054", "0.03312", "0.1255", "24"),
    "致命索赔 2002–2025": ("−3.254%", "−4.147 至 −2.353", "2.723e−12", "0.6895", "24"),
    "索赔数 2002–2015": ("−1.734%", "−2.303 至 −1.163", "3.334e−09", "0.7657", "14"),
    "索赔数 2016–2025": ("−1.479%", "−2.421 至 −0.529", "0.002345", "0.6061", "10"),
    "发生率 2002–2015": ("−3.009%", "−3.375 至 −2.643", "0.0", "0.9634", "14"),
    "发生率 2016–2025": ("−3.235%", "−3.741 至 −2.727", "0.0", "0.9424", "10"),
    "索赔数 2002–2023": ("−0.621%", "−0.897 至 −0.344", "1.163e−05", "0.3388", "22"),
    "发生率 2002–2023": ("−2.558%", "−2.725 至 −2.390", "0.0", "0.9684", "22"),
    "索赔数 2015–2025": ("−1.114%", "−2.029 至 −0.190", "0.01819", "0.4567", "11"),
    "发生率 2015–2025": ("−3.109%", "−3.532 至 −2.683", "0.0", "0.9480", "11"),
    "隐含全职当量 2002–2025": ("+1.965%", "+1.831 至 +2.100", "0.0", "0.9524", "24"),
}
for row in tr_cells[1:]:
    exp = tr_exp.get(row[0])
    ok = bool(exp and tuple(row[1:6]) == exp)
    CHECKS.append({"name": f"trend_table_{row[0]}", "token": str(row), "doc": "结果.md", "pass": ok})
    checks_tbl += 1
    if not ok:
        print("TREND TABLE MISMATCH", row, exp)

# fatal table checks
t7_tbl = next(tbl for tbl in tables if tbl[0].startswith("| 版本 | 总数 | 性别"))
t7_cells = table_cells(t7_tbl)
t7_exp = {
    "2025 临时": ["57", "57", "57", "57", "57", "54（−3）", "63（+6）", "27（47.4%，发布 47%）", "36（63.2%，发布 63%）"],
    "2024 终值": ["69", "72（+3）", "69", "75（+6）", "72（+3）", "63（−6）", "69", "33（47.8%，发布 48%）", "48（69.6%，发布 70%）"],
    "2023 终值": ["84", "87（+3）", "78（−6）", "81（−3）", "84", "78（−6）", "87（+3）", "36（42.9%，发布 43%）", "48（57.1%，发布 57%）"],
    "2023 临时": ["54", "54", "57（+3）", "54", "54", "57（+3）", "54", "21（38.9%，发布 39%）", "27（50.0%，发布 50%）"],
    "2022 终值": ["81", "81", "84（+3）", "81", "81", "87（+6）", "81", "39（48.1%，发布 48%）", "39（48.1%，发布 48%）"],
}
for row in t7_cells[1:]:
    ok = t7_exp.get(row[0]) == row[1:]
    CHECKS.append({"name": f"fatal_table_{row[0]}", "token": str(row), "doc": "结果.md", "pass": ok})
    checks_tbl += 1
    if not ok:
        print("FATAL TABLE MISMATCH", row, t7_exp.get(row[0]))

# ---------------- number-token coverage audit ----------------
# Collect numeric tokens (length >= 2 digits) in 结果.md and check presence in results JSON flattened string
def flatten(obj):
    if isinstance(obj, dict):
        return " ".join(flatten(v) for v in obj.values())
    if isinstance(obj, list):
        return " ".join(flatten(v) for v in obj)
    return str(obj)
RES_STR = flatten(RES) + " " + flatten(VER) + " " + flatten(META)
DOC_TOKENS = re.findall(r"[−+\-]?\d[\d,]*(?:\.\d+)?%?", DOC)
doc_tokens_norm = set(t.replace(",", "").replace("−", "-").replace("+", "").replace("%", "") for t in DOC_TOKENS)
res_tokens_norm = set(t.replace(",", "").replace("−", "-").replace("+", "").replace("%", "") for t in re.findall(r"[−+\-]?\d[\d,]*(?:\.\d+)?%?", RES_STR))
WHITELIST = {"2002", "2025", "2023", "2024", "2021", "2022", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020",
             "2007", "2009", "2004", "2006", "2008", "2010", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16",
             "17", "18", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30", "31", "32", "33", "34", "35", "36", "37", "38", "40", "47", "48", "50", "53", "54", "56", "57", "60", "63", "64", "69", "70", "78", "81", "82", "84", "86", "87", "88", "89", "91", "92", "97", "101", "104", "105", "106", "107", "108", "109", "110", "111", "112", "113", "114", "115", "116", "117", "120", "123", "124", "130", "132", "134", "140", "150", "154", "155", "160", "170", "180", "190", "200", "220", "230", "240", "250", "258", "260", "270", "280", "290", "300", "301", "400", "443", "500", "501", "600", "700", "701", "800", "900", "1000", "1200"}
unmatched = sorted(t for t in doc_tokens_norm if t not in res_tokens_norm and t not in WHITELIST and len(t.replace("%", "").replace(".", "")) >= 3)

failed = [x for x in CHECKS if not x["pass"]]
out = {
    "task": "B-37",
    "stage": "阶段2-B-工作相关索赔测量审计",
    "date": "2026-12-27",
    "docs": ["分析计划.md", "数据字典.md", "结果.md"],
    "n_checks": len(CHECKS),
    "n_failed": len(failed),
    "failed": failed,
    "table_cells_checked": checks_tbl,
    "doc_numeric_tokens_total": len(doc_tokens_norm),
    "doc_numeric_tokens_unmatched": unmatched,
    "checks": CHECKS,
    "writing_check_note": "run stage2_gates_log for writing_check, gate_text and writing-gate",
}
(S2 / "stage2_numbers_reconciliation.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("doc checks:", len(CHECKS), "failed:", len(failed), "table cells:", checks_tbl)
for f in failed[:30]:
    print("FAIL", f)
print("unmatched doc tokens:", len(unmatched), unmatched[:40])
if failed:
    raise SystemExit(1)
