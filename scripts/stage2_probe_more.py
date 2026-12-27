import json
from pathlib import Path
S2=Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-工作相关索赔测量审计")
R=json.loads((S2/"results_stage2.json").read_text(encoding="utf-8"))
for x in R["denominator_break"]["rate_revisions_vs_claims"]:
    print(x)
print("S1 full:", {k:R["robustness"]["S1_2023_release_series_2002_2023"][k] for k in R["robustness"]["S1_2023_release_series_2002_2023"] if k!="purpose"})
