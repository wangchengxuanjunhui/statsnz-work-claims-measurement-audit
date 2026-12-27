import sys
sys.stdout.reconfigure(encoding="utf-8")
import openpyxl
from pathlib import Path
C = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-工作相关索赔测量审计\_cache")
w = openpyxl.load_workbook(C / "workbook_2025_provisional-tables-for-2025.xlsx", data_only=True)
ws = w["Table 2"]
for i in (48,55,56):
    print(i, [ws.cell(i,c).value for c in range(1,11)])
