# -*- coding: utf-8 -*-
"""Dump a sheet as rows for structural inspection."""
import sys
sys.stdout.reconfigure(encoding="utf-8")
import openpyxl
from pathlib import Path

C = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache")
name = sys.argv[1]
sheet = sys.argv[2]
maxr = int(sys.argv[3]) if len(sys.argv) > 3 else 60
maxc = int(sys.argv[4]) if len(sys.argv) > 4 else 20
w = openpyxl.load_workbook(C / name, data_only=True)
sn = {str(s).strip(): s for s in w.sheetnames}
ws = w[sn.get(sheet.strip(), sheet)]
for i, row in enumerate(ws.iter_rows(values_only=True), 1):
    if i > maxr:
        break
    vals = ["" if v is None else str(v).replace("\n", "\\n") for v in row[:maxc]]
    if any(x.strip() for x in vals):
        print(f"{i:>3}| " + " | ".join(vals))
