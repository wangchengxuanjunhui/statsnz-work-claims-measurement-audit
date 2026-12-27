import json
from pathlib import Path
S2=Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-工作相关索赔测量审计")
m=json.loads((S2/"build_meta.json").read_text(encoding="utf-8"))
for k,v in m["panels"].items(): print(k, v["rows"], v["cols"], v["bytes"])
print("panel_rows", m["panel_rows"])
print("agg", m["aggregate_manifest_sha256"])
print("stage1man", m["stage1_cache_manifest_sha256"])
print("dinman", m["datainfo_manifest_sha256"])
print("sioiman", m["sioi_manifest_sha256"])
