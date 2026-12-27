# -*- coding: utf-8 -*-
"""Print compact summary of results_stage2.json for doc drafting."""
import sys, json
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
S2 = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-工作相关索赔测量审计")
R = json.loads((S2 / "results_stage2.json").read_text(encoding="utf-8"))
print("== endpoints ==")
for k, v in R["endpoints"].items():
    print(k, {kk: (vv["from"], vv["to"], vv["diff"], vv["pct"]) for kk, vv in v.items() if kk in ("claims_k", "rate_per_1000_fte", "entitlement_k", "fatal_claims", "implied_fte_k", "people_k")})
print("\n== trends ==")
for k, v in R["trends"].items():
    if "annual_pct_change" in v:
        print(k, v["annual_pct_change"], [v["ci95_low"], v["ci95_high"]], "p", v["p_value"], "r2", v["r2"])
    else:
        print(k, v)
print("\n== revisions ==")
for k, v in R["revisions"]["trends_2002_2023"].items():
    print(k, v["n_years_changed"], v["details"])
print("2023 prov->final", R["revisions"]["year_table_revisions"]["2023_provisional_to_final"])
print("2022", R["revisions"]["year_table_revisions"]["2022_final_re_revision"])
print("type rev cells:", len(R["revisions"]["year_table_revisions"]["type_revisions"]["cells"]))
for x in R["revisions"]["year_table_revisions"]["type_revisions"]["cells"]:
    print("  ", x)
print("\n== type anomaly ==")
for k, v in R["type_anomaly"].items():
    if k not in ("series", "top5_2025"):
        print(k, v)
print("top5", R["type_anomaly"]["top5_2025"])
print("\n== denominator ==")
print(json.dumps(R["denominator_break"], ensure_ascii=False, indent=1)[:2500])
print("\n== industry ==")
print("key years", R["industry"]["key_years_share_pct"])
print("admin", R["industry"]["admin_support"])
print("sum_minus", R["industry"]["sum_minus_total_k"])
print("T2 2025:", {k: v for k, v in R["industry"]["industry_2025_table2"].items() if k != "top5_by_total"})
print("top5 total", R["industry"]["industry_2025_table2"]["top5_by_total"])
print("top5 rate", R["industry"]["industry_2025_table2"]["top5_by_rate"])
print("lowest3", R["industry"]["industry_2025_table2"]["lowest3_by_rate"])
print("\n== reconciliation ==")
print("T7 2025", R["reconciliation"]["table7"]["2025_provisional_2025"])
print("T7 2024", {k: v for k, v in R["reconciliation"]["table7"]["2025_final_2024"].items() if k in ("total", "blocks", "male", "female", "industry_not_specified", "occupation_not_specified")})
print("T7 2023 final", R["reconciliation"]["table7"]["2025_final_2023"])
print("T7 2023 prov", R["reconciliation"]["table7"]["2023_provisional_2023"])
print("T7 2022", R["reconciliation"]["table7"]["2023_final_2022"])
print("t2", R["reconciliation"]["table2_2025"])
print("t3", R["reconciliation"]["table3_2025"])
print("\n== robustness ==")
for k, v in R["robustness"].items():
    print(k, json.dumps(v, ensure_ascii=False)[:700])
print("\n== E ==")
for k, v in R["external_comparisons"].items():
    print(k, {kk: vv for kk, vv in v.items() if kk not in ("items", "rows", "tokens_found", "scoop_tokens_found")})
print("\n== source hashes ==")
for k, v in R["inputs"]["primary_sources"].items():
    print(k, v["bytes"], v["sha256"][:16])
