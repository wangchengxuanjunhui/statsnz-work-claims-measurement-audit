# -*- coding: utf-8 -*-
"""Inspect the 7 frozen workbooks (sheet names, dimensions, header rows, key blocks)."""
import sys
sys.stdout.reconfigure(encoding="utf-8")
import openpyxl
from pathlib import Path

C = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache")
for f in sorted(C.glob("*.xlsx")):
    w = openpyxl.load_workbook(f, data_only=True)
    print("==", f.name, "sheets:", [s.strip() for s in w.sheetnames])
    for s in w.sheetnames:
        ws = w[s]
        print("   ", repr(s), ws.max_row, "x", ws.max_column)
