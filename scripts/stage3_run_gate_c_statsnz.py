# -*- coding: utf-8 -*-
"""Run gate_text.py on all final stage 3 texts for B-38 and write gate C JSON."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S3 = ROOT / "论文流水线" / "阶段3-B-工作相关索赔测量审计"
GT = r"C:\Users\ThinkBook\.dsh\skills\submission-gate\scripts\gate_text.py"
FILES = [
    "Manuscript_en_v2_SHAW.md", "Appendix_en_v2_SHAW.md", "STROBE_checklist_en_v2.md",
    "Title_Page_SHAW.md", "Cover_Letter_SHAW.md", "目标刊推荐.md", "本刊自引检索与核验_SHAW.md",
    "Numbers_traceability.md", "创新性评估.md", "门A_逐页目检记录_en_v2.md",
    "对抗自审_en_v1_SHAW.md", "对抗自审_en_v2_SHAW.md", "投稿前检查记录_SHAW.md",
    "移交A车道投稿清单.md", "writing_gate_记录_en_v2.md",
]
results = []
for fn in FILES:
    p = S3 / fn
    if not p.exists():
        results.append({"file": fn, "exit": None, "missing": True})
        print("MISSING", fn)
        continue
    cp = subprocess.run([sys.executable, GT, str(p)], capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    out = cp.stdout.strip()
    j = None
    start = out.find("{")
    if start >= 0:
        try:
            j = json.loads(out[start:])
        except Exception:
            j = None
    if j is None:
        m = re.search(r"FAIL\s+(\d+)\s*/\s*WARN\s+(\d+)", out)
        j = {"raw_summary": m.group(0) if m else out[-400:], "stdout": out[-2000:]}
    results.append({"file": fn, "exit": cp.returncode, "summary": j})
    print(fn, "exit", cp.returncode, json.dumps(j, ensure_ascii=False)[:200])
out = {"task": "B-38", "stage": 3, "files": len(results), "results": results}
(S3 / "_cache" / "gate_c_results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("saved", len(results))
