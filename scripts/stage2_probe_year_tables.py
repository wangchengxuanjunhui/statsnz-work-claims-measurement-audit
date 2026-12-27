# -*- coding: utf-8 -*-
"""Probe year-table totals across the 5 year workbooks."""
import sys, json
sys.stdout.reconfigure(encoding="utf-8")
import openpyxl
from pathlib import Path

C = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache")

def wb(name):
    w = openpyxl.load_workbook(C / name, data_only=True)
    return {str(n).strip(): w[n] for n in w.sheetnames}

def rows(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]

files = ["workbook_2025_final-tables-for-2023.xlsx", "workbook_2025_final-tables-for-2024.xlsx",
         "workbook_2025_provisional-tables-for-2025.xlsx", "workbook_2023_final-tables-for-2022.xlsx",
         "workbook_2023_provisional-tables-for-2023.xlsx"]
for f in files:
    w = wb(f)
    t1 = rows(w["Table 1"])
    t2 = rows(w["Table 2"])
    t3 = rows(w["Table 3"])
    t7 = rows(w["Table 7"])
    print("==", f)
    for r in t1[:14]:
        if r and r[0] and str(r[0]).strip() == "Total":
            print("  T1 total:", r[:8])
    for r in t2[:14]:
        if r and r[0] and str(r[0]).strip() == "Total":
            print("  T2 total:", r[:9])
    for r in t3[:14]:
        if r and r[0] and str(r[0]).strip() == "Total":
            print("  T3 total:", r[:14])
    for r in t7[:14]:
        if r and r[0] and str(r[0]).strip().startswith("Total"):
            print("  T7 total:", r[:6])
