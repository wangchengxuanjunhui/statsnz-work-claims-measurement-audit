# -*- coding: utf-8 -*-
"""Launch Gate B v2 re-review: DeepSeek, Zhipu, ByteDance Seed (new vendor)."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE3 = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-工作相关索赔测量审计")
RUN = HERE / "run_gateB_vendor_statsnz.py"
SPECS = [
    ("deepseek", "deepseek", "deepseek-v4-pro", "gateB_en_v2_prompt_deepseek.txt", "gateB_en_v2_deepseek_raw.json", 32000, 1500),
    ("zhipu", "zhipu", "glm-4-flash", "gateB_en_v2_prompt_zhipu.txt", "gateB_en_v2_zhipu_raw.json", 8000, 600),
    ("seed", "siliconflow", "ByteDance-Seed/Seed-OSS-36B-Instruct", "gateB_en_v2_prompt_seed.txt", "gateB_en_v2_seed_raw.json", 10000, 1200),
]
procs = []
for key, prov, model, pf, out, mt, to in SPECS:
    log = open(STAGE3 / f"gateB_en_v2_{key}_run.log", "w", encoding="utf-8")
    err = open(STAGE3 / f"gateB_en_v2_{key}_run.log.err", "w", encoding="utf-8")
    p = subprocess.Popen([sys.executable, str(RUN), prov, model, str(HERE / pf), str(STAGE3 / out), str(mt), str(to), "0.2"],
                         stdout=log, stderr=err, cwd=str(STAGE3))
    procs.append((key, p, log, err))
    print("started", key, prov, model, flush=True)
for key, p, log, err in procs:
    rc = p.wait()
    log.close()
    err.close()
    print("done", key, "rc", rc, flush=True)
