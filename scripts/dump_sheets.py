# -*- coding: utf-8 -*-
import openpyxl, sys
base = r'C:/Users/ThinkBook/Desktop/MyAIWork/论文流水线/阶段1-B-工作相关索赔测量审计/_cache/'
files = ['workbook_2025_final-tables-for-2023.xlsx', 'workbook_2025_final-tables-for-2024.xlsx',
         'workbook_2025_provisional-tables-for-2025.xlsx', 'workbook_2025_trends-tables-for-2002-2025.xlsx',
         'workbook_2023_final-tables-for-2022.xlsx', 'workbook_2023_provisional-tables-for-2023.xlsx',
         'workbook_2023_trends-tables-for-2002-2023.xlsx']
which = sys.argv[1] if len(sys.argv) > 1 else 'workbook_2025_provisional-tables-for-2025.xlsx'
wb = openpyxl.load_workbook(base + which, data_only=True)
sheets = sys.argv[2:] if len(sys.argv) > 2 else wb.sheetnames
for sn in sheets:
    ws = wb[sn]
    print('=' * 30, which, '|', sn, ws.max_row, 'x', ws.max_column)
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        vals = ['' if v is None else str(v) for v in row]
        # trim trailing empties
        while vals and vals[-1] == '':
            vals.pop()
        if vals:
            print(i, '|', ' | '.join(v[:45] for v in vals))
