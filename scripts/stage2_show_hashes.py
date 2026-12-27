import json
from pathlib import Path
S2=Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-工作相关索赔测量审计")
m=json.loads((S2/"build_meta.json").read_text(encoding="utf-8"))
for k,v in sorted(m["primary_sources"].items()): print(f"| `{k}` | {v['bytes']} | `{v['sha256']}` | {v['kind']} |")
