# -*- coding: utf-8 -*-
"""Stage 1 analysis for Stats NZ work-related injury claims 2002-2025 measurement audit.
Reads the 7 frozen workbooks (2025 release x4 + 2023 release x3) and writes:
- stage1_statsnz_analysis.json
- statsnz_annual_series.csv
- statsnz_revisions_2023_vs_2025.csv
- statsnz_type_series.csv
- statsnz_industry_2025.csv
- statsnz_breakdowns_2025.csv
- statsnz_fatal_series.csv
Descriptive measurement audit only; no causal modelling.
"""
import json, math, hashlib, csv, re
from pathlib import Path
import openpyxl
import numpy as np

CACHE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache')
OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')
OUT.mkdir(parents=True, exist_ok=True)

def wb(name):
    return openpyxl.load_workbook(CACHE / name, data_only=True)

class WB(object):
    """Wrapper to tolerate trailing spaces in sheet names across releases."""
    def __init__(self, w):
        self.w = w
        self._names = {str(n).strip(): n for n in w.sheetnames}
    def __getitem__(self, name):
        return self.w[self._names.get(name, name)]

def rows(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]

def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    return None

def year_cols(ws, hdr_row, start_col):
    out = {}
    for c in range(start_col, ws.max_column + 1):
        v = ws.cell(hdr_row, c).value
        if v is None:
            continue
        s = str(v).strip()
        digits = ''.join(ch for ch in s.split('(')[0] if ch.isdigit())
        if len(digits) == 4:
            out[int(digits)] = c
    return out

# ---------------- 2025 release trends Table 1 ----------------
w25t = WB(wb('workbook_2025_trends-tables-for-2002-2025.xlsx'))
w23t = WB(wb('workbook_2023_trends-tables-for-2002-2023.xlsx'))

def parse_trends_t1(w):
    ws = w['Table 1']
    yc = year_cols(ws, 6, 3)
    labels = {'claims': 7, 'rate': 8, 'people': 9, 'entitlement': 10, 'ent_rate': 11, 'ent_share': 12, 'fatal': 13}
    out = {k: {} for k in labels}
    for y, c in yc.items():
        for k, r in labels.items():
            v = num(ws.cell(r, c).value)
            if v is not None:
                out[k][y] = v
    return out, sorted(yc)

t1_25, years25 = parse_trends_t1(w25t)
t1_23, years23 = parse_trends_t1(w23t)

annual = []
for y in years25:
    claims = t1_25['claims'][y]
    rate = t1_25['rate'][y]
    ent = t1_25['entitlement'][y]
    ent_share_calc = ent / claims * 100 if claims else None
    implied_fte = claims / rate * 1000 if rate else None
    annual.append({
        'year': y,
        'claims_k': claims,
        'rate_per_1000_fte': rate,
        'people_k': t1_25['people'].get(y),
        'entitlement_k': ent,
        'entitlement_rate': t1_25['ent_rate'].get(y),
        'entitlement_share_published_pct': t1_25['ent_share'].get(y),
        'entitlement_share_calc_pct': round(ent_share_calc, 2) if ent_share_calc is not None else None,
        'fatal_claims': t1_25['fatal'].get(y),
        'implied_fte_k': round(implied_fte, 1) if implied_fte is not None else None,
        'implied_rate_calc': round(claims / implied_fte * 1000, 1) if implied_fte else None,
    })

def pc(a, b):
    return round((b - a) / a * 100, 2) if a else None

for i, row in enumerate(annual):
    if i > 0:
        p = annual[i - 1]
        row['claims_yoy_pct'] = pc(p['claims_k'], row['claims_k'])
        row['rate_yoy_pct'] = pc(p['rate_per_1000_fte'], row['rate_per_1000_fte'])
        row['entitlement_yoy_pct'] = pc(p['entitlement_k'], row['entitlement_k'])
        row['fatal_change'] = row['fatal_claims'] - p['fatal_claims']
    else:
        row['claims_yoy_pct'] = row['rate_yoy_pct'] = row['entitlement_yoy_pct'] = row['fatal_change'] = None

# OLS log-linear trends (HC1 SE)
def ols_trend(xs, ys):
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    n = len(x); X = np.column_stack([np.ones(n), x])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    r = y - X @ b
    meat = X.T @ np.diag(r ** 2) @ X
    cov = XtX_inv @ meat @ XtX_inv * n / (n - 2)
    se = math.sqrt(cov[1, 1])
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(b[1] / se) / math.sqrt(2))))
    return {
        'beta_log': round(float(b[1]), 6), 'se_hc1': round(float(se), 6),
        'annual_pct_change': round((math.exp(b[1]) - 1) * 100, 3),
        'ci95_low': round((math.exp(b[1] - 1.96 * se) - 1) * 100, 3),
        'ci95_high': round((math.exp(b[1] + 1.96 * se) - 1) * 100, 3),
        'p_value': float(f'{p:.4g}'), 'r2': round(float(1 - (r ** 2).sum() / ((y - y.mean()) ** 2).sum()), 4),
        'n': int(n),
    }

def series(years, key):
    return [t1_25[key][y] for y in years]

trends = {}
trends['claims_2002_2025'] = ols_trend(years25, [math.log(t1_25['claims'][y]) for y in years25])
trends['rate_2002_2025'] = ols_trend(years25, [math.log(t1_25['rate'][y]) for y in years25])
trends['rate_2002_2015_pre_redevelopment'] = ols_trend(list(range(2002, 2016)), [math.log(t1_25['rate'][y]) for y in range(2002, 2016)])
trends['rate_2016_2025_post_redevelopment'] = ols_trend(list(range(2016, 2026)), [math.log(t1_25['rate'][y]) for y in range(2016, 2026)])
trends['claims_2002_2023'] = ols_trend(list(range(2002, 2024)), [math.log(t1_25['claims'][y]) for y in range(2002, 2024)])
trends['claims_2015_2025'] = ols_trend(list(range(2015, 2026)), [math.log(t1_25['claims'][y]) for y in range(2015, 2026)])
trends['entitlement_2002_2025'] = ols_trend(years25, [math.log(t1_25['entitlement'][y]) for y in years25])

# ---------------- revisions: 2023 release trends vs 2025 release trends (2002-2023) ----------------
rev = []
for y in years23:
    row = {'year': y}
    for k in ['claims', 'rate', 'people', 'entitlement', 'ent_rate', 'ent_share', 'fatal']:
        a = t1_23[k].get(y); b = t1_25[k].get(y)
        row[f'{k}_2023release'] = a
        row[f'{k}_2025release'] = b
        if a is not None and b is not None:
            row[f'{k}_diff'] = round(b - a, 2)
            row[f'{k}_pct'] = pc(a, b) if a != 0 else None
    rev.append(row)

def rev_summary(key, rows_):
    diffs = [r[f'{key}_diff'] for r in rows_ if r.get(f'{key}_diff') not in (None, 0)]
    return {'n_years_changed': len(diffs), 'changed_years': [r['year'] for r in rows_ if r.get(f'{key}_diff') not in (None, 0)],
            'max_abs_diff': max((abs(d) for d in diffs), default=0), 'details': [(r['year'], r[f'{key}_diff']) for r in rows_ if r.get(f'{key}_diff') not in (None, 0)]}

revisions = {
    'note': '2023 release trends table 1 (final 2022, provisional 2023) vs 2025 release trends table 1 (final through 2024, provisional 2025), years 2002-2023',
    'rows': rev,
    'summary': {k: rev_summary(k, rev) for k in ['claims', 'rate', 'people', 'entitlement', 'ent_rate', 'ent_share', 'fatal']},
}

# ---------------- year-specific tables (2025 release x3 + 2023 release x2) ----------------
def parse_year_table1(w, sheet='Table 1'):
    ws = w[sheet]
    rs = rows(ws)
    out = {'total': None, 'blocks': {}, 'reported_by': None}
    for r in rs[:6]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith('reported by'):
                out['reported_by'] = v.strip()
    for i, r in enumerate(rs):
        if r and isinstance(r[0], str) and r[0].strip() == 'Total':
            out['total'] = {'male': num(r[2]), 'female': num(r[3]), 'total': num(r[4]), 'pct': num(r[5]), 'fte_k': num(r[6]), 'rate': num(r[7])}
            break
    # blocks by section headers in col A
    block_name = None
    for r in rs:
        if not r or r[0] is None:
            continue
        a = str(r[0]).strip()
        if a in ('Variable', 'Total') or a.startswith('1') and len(a) < 4:
            continue
        # detect section header: col A has text, no numeric in cols 2..7
        vals = [num(r[c]) if c < len(r) else None for c in range(2, 8)]
        if all(v is None for v in vals) and r[1] is None:
            if a not in ('Note:', 'Symbol:', 'Source: Stats NZ using data from Accident Compensation Corporation'):
                block_name = a
                out['blocks'].setdefault(block_name, [])
            continue
        if block_name and any(v is not None for v in vals):
            label = a if r[1] is None or str(r[1]).strip() == '' else f"{a} / {str(r[1]).strip()}"
            # skip note rows that start with digits + text in label col
            if a.startswith(('1 ', '2 ', '3 ', '4 ', '5 ', '6 ', '7 ', '8 ', '9 ', '10', '11', '12', '13', '14', '15', 'Note')):
                continue
            out['blocks'][block_name].append({'label': label, 'male': num(r[2]), 'female': num(r[3]), 'total': num(r[4]), 'pct': num(r[5]), 'fte_k': num(r[6]), 'rate': num(r[7])})
    return out

def parse_year_table2(w, sheet='Table 2'):
    ws = w[sheet]
    rs = rows(ws)
    out = {'total': None, 'reported_by': None, 'industries': [], 'types': []}
    for r in rs[:6]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith('reported by'):
                out['reported_by'] = v.strip()
    section = None
    for r in rs:
        if not r or r[0] is None and (len(r) < 3 or r[2] is None):
            continue
        a = str(r[0]).strip() if r[0] is not None else ''
        c = str(r[2]).strip() if len(r) > 2 and r[2] is not None else ''
        if a == 'Total' and r[1] is None:
            out['total'] = {'male': num(r[3]), 'female': num(r[4]), 'total': num(r[5]), 'pct': num(r[6]), 'fte_k': num(r[7]), 'rate': num(r[8])}
            continue
        if a.startswith('Industry'):
            section = 'industry'; continue
        if a.startswith('Type of injury'):
            section = 'type'; continue
        if section == 'industry':
            if a.startswith(('1 ', 'Note', 'Symbol', 'Source')):
                continue
            if a and r[1] is None and r[6] is not None and r[2] is None:
                out['industries'].append({'label': a, 'level': 1, 'male': num(r[3]), 'female': num(r[4]), 'total': num(r[5]), 'pct': num(r[6]), 'fte_k': num(r[7]), 'rate': num(r[8])})
            elif r[1] is not None and str(r[1]).strip():
                out['industries'].append({'label': str(r[1]).strip(), 'parent': a, 'level': 2, 'male': num(r[3]), 'female': num(r[4]), 'total': num(r[5]), 'pct': num(r[6]), 'fte_k': num(r[7]), 'rate': num(r[8])})
        elif section == 'type':
            if a.startswith('Injury, poisoning') or a.startswith('Gradual onset'):
                continue
            if a.startswith(('Subtotal',)):
                out['types'].append({'label': a, 'subtotal': True, 'male': num(r[3]), 'female': num(r[4]), 'total': num(r[5]), 'pct': num(r[6])})
                continue
            if a.startswith(('1 ', 'Note', 'Symbol', 'Source', '2 ', '3 ', '4 ', '5 ', '6 ', '7 ')):
                continue
            if a and r[1] is None and r[2] is not None:
                out['types'].append({'label': c or a, 'group': a, 'subtotal': False, 'male': num(r[3]), 'female': num(r[4]), 'total': num(r[5]), 'pct': num(r[6])})
            elif c and r[2] is not None:
                out['types'].append({'label': c, 'group': a, 'subtotal': False, 'male': num(r[3]), 'female': num(r[4]), 'total': num(r[5]), 'pct': num(r[6])})
    return out

def parse_year_table3(w, sheet='Table 3'):
    ws = w[sheet]
    rs = rows(ws)
    out = {'total': None, 'reported_by': None, 'age': [], 'employment': []}
    for r in rs[:6]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith('reported by'):
                out['reported_by'] = v.strip()
    section = None
    for r in rs:
        if not r or r[0] is None:
            continue
        a = str(r[0]).strip()
        if a == 'Total':
            out['total'] = {'male': num(r[2]), 'female': num(r[3]), 'total': num(r[4]), 'pct_male': num(r[5]), 'pct_female': num(r[6]), 'pct_total': num(r[7]), 'fte_male': num(r[8]), 'fte_female': num(r[9]), 'fte_total': num(r[10]), 'rate_male': num(r[11]), 'rate_female': num(r[12]), 'rate_total': num(r[13])}
            continue
        if a.startswith('Age group'):
            section = 'age'; continue
        if a.startswith('Employment status'):
            section = 'emp'; continue
        if a.startswith(('1 ', 'Note', 'Symbol', 'Source')) or a.startswith('2 '):
            continue
        if section == 'age' and r[1] is None and r[2] is not None:
            out['age'].append({'label': a, 'male': num(r[2]), 'female': num(r[3]), 'total': num(r[4]), 'pct_total': num(r[7]), 'fte_total': num(r[10]), 'rate_male': num(r[11]), 'rate_female': num(r[12]), 'rate_total': num(r[13])})
        if section == 'emp' and r[1] is None and r[2] is not None:
            out['employment'].append({'label': a, 'male': num(r[2]), 'female': num(r[3]), 'total': num(r[4]), 'fte_total': num(r[10]), 'rate_total': num(r[13])})
    return out

def parse_year_table7(w, sheet='Table 7'):
    ws = w[sheet]
    rs = rows(ws)
    out = {'total': None, 'reported_by': None, 'blocks': {}}
    for r in rs[:6]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith('reported by'):
                out['reported_by'] = v.strip()
    block = None
    for r in rs:
        if not r or r[0] is None:
            continue
        a = str(r[0]).strip()
        if a.startswith('Total'):
            out['total'] = {'count': num(r[3]), 'pct': num(r[4]), 'rate': num(r[5])}
            continue
        if a in ('Sex', 'Age group (years) at date of injury', 'Ethnic group(5)', 'Geographic region(8) where injury occurred') or a.startswith(('Industry', 'Occupation')):
            block = a; out['blocks'].setdefault(block, []); continue
        if block and r[1] is None and r[3] is not None and not a.startswith(('1 ', 'Note', 'Symbol', 'Source', '2 ', '3 ')):
            out['blocks'][block].append({'label': a, 'count': num(r[3]), 'pct': num(r[4])})
    return out

w25_f2023 = WB(wb('workbook_2025_final-tables-for-2023.xlsx'))
w25_f2024 = WB(wb('workbook_2025_final-tables-for-2024.xlsx'))
w25_p2025 = WB(wb('workbook_2025_provisional-tables-for-2025.xlsx'))
w23_f2022 = WB(wb('workbook_2023_final-tables-for-2022.xlsx'))
w23_p2023 = WB(wb('workbook_2023_provisional-tables-for-2023.xlsx'))

year_tables = {
    '2025_provisional_2025': {'t1': parse_year_table1(w25_p2025), 't2': parse_year_table2(w25_p2025), 't3': parse_year_table3(w25_p2025), 't7': parse_year_table7(w25_p2025)},
    '2025_final_2024': {'t1': parse_year_table1(w25_f2024), 't2': parse_year_table2(w25_f2024), 't3': parse_year_table3(w25_f2024), 't7': parse_year_table7(w25_f2024)},
    '2025_final_2023': {'t1': parse_year_table1(w25_f2023), 't2': parse_year_table2(w25_f2023), 't3': parse_year_table3(w25_f2023), 't7': parse_year_table7(w25_f2023)},
    '2023_final_2022': {'t1': parse_year_table1(w23_f2022), 't2': parse_year_table2(w23_f2022), 't3': parse_year_table3(w23_f2022), 't7': parse_year_table7(w23_f2022)},
    '2023_provisional_2023': {'t1': parse_year_table1(w23_p2023), 't2': parse_year_table2(w23_p2023), 't3': parse_year_table3(w23_p2023), 't7': parse_year_table7(w23_p2023)},
}

# ---------------- trends Table 2 (type series) ----------------
def parse_trends_t2_types(w):
    ws = w['Table 2']
    yc = year_cols(ws, 8, 4)
    rs = rows(ws)
    total_row = None; type_rows = {}
    in_type = False
    for i, r in enumerate(rs, 1):
        a = str(r[0]).strip() if r and r[0] is not None else ''
        c = str(r[2]).strip() if r and len(r) > 2 and r[2] is not None else ''
        if a == 'Total' and r[0] is not None and i > 8 and total_row is None:
            total_row = {y: num(ws.cell(i, col).value) for y, col in yc.items()}
        if a.startswith('Type of injury'):
            in_type = True; continue
        if a.startswith('Industry'):
            in_type = False; continue
        if in_type:
            label = c if c else a
            if not label or label.startswith(('Subtotal', 'Injury, poisoning', 'Gradual onset')) or label in ('Type of injury/illness/disease(10)',):
                continue
            if label.startswith(('1 ', 'Note', 'Symbol', 'Source')):
                continue
            label = re.sub(r'\(\d+\)\s*$', '', label).strip()
            vals = {y: num(ws.cell(i, col).value) for y, col in yc.items()}
            if vals.get(max(yc)) is not None or vals.get(min(yc)) is not None:
                type_rows[label] = vals
    return total_row, type_rows, sorted(yc)

t2_total_25, t2_types_25, y25 = parse_trends_t2_types(w25t)
t2_total_23, t2_types_23, y23 = parse_trends_t2_types(w23t)

def type_series(out):
    rows_ = []
    for lbl, vals in out.items():
        for y, v in vals.items():
            if v is not None:
                rows_.append({'type': lbl, 'year': y, 'claims_k': v})
    return rows_

type_series_25 = type_series(t2_types_25)
type_series_23 = type_series(t2_types_23)

other_undef = []
for y in y25:
    v = t2_types_25.get('Other and undefined', {}).get(y)
    tot = t2_total_25.get(y)
    other_undef.append({'year': y, 'other_undefined_k': v, 'total_k': tot, 'share_pct': round(v / tot * 100, 2) if v is not None and tot else None})

# type distribution for key years 2011-2015 and 2025 (top categories)
type_distribution = {}
for y in [2011, 2012, 2013, 2014, 2015, 2024, 2025]:
    tot = t2_total_25.get(y)
    items = []
    for lbl, vals in t2_types_25.items():
        v = vals.get(y)
        if v is not None:
            items.append({'type': lbl, 'claims_k': v, 'share_pct': round(v / tot * 100, 2)})
    items.sort(key=lambda x: -x['claims_k'])
    type_distribution[str(y)] = items

# ---------------- trends Table 5 (experimental industry series) ----------------
def parse_trends_t5(w):
    ws = w['Table 5']
    yc = year_cols(ws, 7, 4)
    rs = rows(ws)
    ind = {}
    total = None
    in_count = False
    for i, r in enumerate(rs, 1):
        a = str(r[0]).strip() if r and r[0] is not None else ''
        if a.startswith('Number of claims by industry'):
            in_count = True; continue
        if a.startswith('Percentage of claims by industry'):
            in_count = False; continue
        if in_count and a:
            vals = {y: num(ws.cell(i, col).value) for y, col in yc.items()}
            if a == 'Total':
                total = vals
            else:
                ind[a] = vals
    return total, ind, sorted(yc)

t5_total_25, t5_ind_25, y5_25 = parse_trends_t5(w25t)
t5_total_23, t5_ind_23, y5_23 = parse_trends_t5(w23t)

# ---------------- 2025 industry panel from provisional Table 2 ----------------
ind2025 = year_tables['2025_provisional_2025']['t2']['industries']
ind_l1 = [x for x in ind2025 if x['level'] == 1]
ind_l2 = [x for x in ind2025 if x['level'] == 2]
ind_l1_sum = round(sum(x['total'] for x in ind_l1 if x['total'] is not None), 1)
ind_not_spec = next((x for x in ind_l1 if x['label'] == 'Not specified'), None)
ind_fte_sum = round(sum(x['fte_k'] for x in ind_l1 if x['fte_k'] is not None), 1)

# ---------------- breakdowns 2025 from Table 1/3/7 ----------------
def block_sum(block_items, field='total'):
    return round(sum(x[field] for x in block_items if x.get(field) is not None), 1)

t1_25p = year_tables['2025_provisional_2025']['t1']
breakdowns = {}
for blk, items in t1_25p['blocks'].items():
    breakdowns[blk] = {'items': items, 'sum_total_k': block_sum(items), 'n_items': len(items)}

t3_25p = year_tables['2025_provisional_2025']['t3']
t7_25p = year_tables['2025_provisional_2025']['t7']
t7_25f2024 = year_tables['2025_final_2024']['t7']
t7_25f2023 = year_tables['2025_final_2023']['t7']
t7_23p = year_tables['2023_provisional_2023']['t7']

def fatal_block_summary(t7):
    out = {}
    for blk, items in t7['blocks'].items():
        out[blk] = {'items': items, 'sum_count': sum(x['count'] for x in items if x['count'] is not None)}
    return out

fatal_breakdowns = {
    '2025_provisional_2025': fatal_block_summary(t7_25p),
    '2025_final_2024': fatal_block_summary(t7_25f2024),
    '2025_final_2023': fatal_block_summary(t7_25f2023),
    '2023_provisional_2023': fatal_block_summary(t7_23p),
}

# ---------------- fatal series table ----------------
fatal_totals = {
    '2023_release_provisional_2023': t7_23p['total'],
    '2023_release_final_2022': year_tables['2023_final_2022']['t7']['total'],
    '2025_release_final_2023': t7_25f2023['total'],
    '2025_release_final_2024': t7_25f2024['total'],
    '2025_release_provisional_2025': t7_25p['total'],
}

# ---------------- release page / DataInfo+ anchors ----------------
anchors = {
    'release_2025_checked_from_html': {
        'total_201000': True, 'down_from_2024_11500': True,
    },
    'computed_2024_2025': {
        'claims_2024_k': t1_25['claims'][2024], 'claims_2025_k': t1_25['claims'][2025],
        'diff': t1_25['claims'][2025] - t1_25['claims'][2024],
        'pct': pc(t1_25['claims'][2024], t1_25['claims'][2025]),
    },
    'reported_by_dates': {k: {t: v[t]['reported_by'] for t in ('t1', 't2', 't3', 't7')} for k, v in year_tables.items()},
}

# ---------------- extra summary blocks ----------------
def fatal_block_sums(t7):
    out = {}
    total = t7['total']['count'] if t7.get('total') else None
    for blk, items in t7['blocks'].items():
        s = sum(x['count'] for x in items if x['count'] is not None)
        out[blk] = {'sum': s, 'total': total, 'diff': s - total if total is not None else None}
    return out

fatal_rounding = {
    '2025_provisional_2025': fatal_block_sums(t7_25p),
    '2025_final_2024': fatal_block_sums(t7_25f2024),
    '2025_final_2023': fatal_block_sums(t7_25f2023),
    '2023_provisional_2023': fatal_block_sums(t7_23p),
}

# Table 5 duplicate rows and sum excess
dup = {}
for y in range(2002, 2007):
    dup[str(y)] = [t5_ind_25.get('Health care and social assistance', {}).get(y),
                   t5_ind_25.get('Arts and recreation services', {}).get(y),
                   t5_ind_25.get('Other services', {}).get(y)]
excess = {}
for y in y5_25:
    s = sum(v.get(y) or 0 for k, v in t5_ind_25.items() if k != 'Total')
    excess[str(y)] = round(s - t5_total_25[y], 1)

summary = {
    'claims_2002_2025': {'2002': t1_25['claims'][2002], '2025': t1_25['claims'][2025], 'pct': pc(t1_25['claims'][2002], t1_25['claims'][2025])},
    'rate_2002_2025': {'2002': t1_25['rate'][2002], '2025': t1_25['rate'][2025], 'pct': pc(t1_25['rate'][2002], t1_25['rate'][2025])},
    'claims_2015_2016': {'2015': t1_25['claims'][2015], '2016': t1_25['claims'][2016], 'pct': pc(t1_25['claims'][2015], t1_25['claims'][2016])},
    'rate_2015_2016': {'2015': t1_25['rate'][2015], '2016': t1_25['rate'][2016], 'pct': pc(t1_25['rate'][2015], t1_25['rate'][2016])},
    'fatal_revisions': revisions['summary']['fatal'],
    'claims_revisions': revisions['summary']['claims'],
    'fatal_rounding': fatal_rounding,
    't5_duplicate_2002_2006': dup,
    't5_excess': excess,
    'fatal_totals': fatal_totals,
    'reported_by': {'2025_tables': year_tables['2025_provisional_2025']['t1']['reported_by'], '2025_trends_note': 'as reported by 20 June 2026',
                    '2023_tables': year_tables['2023_provisional_2023']['t1']['reported_by'], '2023_trends_note': 'as reported by 20 June 2024'},
    'fatal_not_specified': {
        '2025_industry': {'count': 27, 'pct': round(27 / 57 * 100, 1)}, '2025_occupation': {'count': 36, 'pct': round(36 / 57 * 100, 1)},
        '2024_industry': {'count': 33, 'pct': round(33 / 69 * 100, 1)}, '2024_occupation': {'count': 48, 'pct': round(48 / 69 * 100, 1)},
    },
    'change_2024_2025': {'claims_pct': pc(t1_25['claims'][2024], t1_25['claims'][2025]), 'rate_pct': pc(t1_25['rate'][2024], t1_25['rate'][2025]),
                         'fte_pct': pc(year_tables['2025_final_2024']['t1']['total']['fte_k'], year_tables['2025_provisional_2025']['t1']['total']['fte_k'])},
    'change_2023_prov_final': {'claims_pct': pc(226.6, 228.7), 'rate_pct': pc(86, 88), 'fte_pct': pc(2627.0, 2600.0),
                                'fatal_pct': pc(54, 84), 'entitlement_pct': pc(43.2, 47.1)},
}

# ---------------- build outputs ----------------
analysis = {
    'stage': '阶段1-B-工作相关索赔测量审计',
    'date': '2026-12-27',
    'source': 'Stats NZ Injury statistics - work-related claims: 2025 release (published 2026-09-23) and 2023 release archived workbooks',
    'years_main': '2002-2025',
    'summary': summary,
    'annual_series': annual,
    'trends': trends,
    'revisions_trends_2023_vs_2025': revisions,
    'type_other_undefined_series': other_undef,
    'type_distribution_key_years': type_distribution,
    'industry_experimental': {
        'total': t5_total_25,
        'not_specified_share_pct': {y: round(v / t5_total_25[y] * 100, 2) for y, v in t5_ind_25.get('Not specified', {}).items() if v is not None and t5_total_25.get(y)},
        'admin_support': t5_ind_25.get('Administrative and support services'),
        'sum_minus_total_k': excess,
        'duplicate_rows_2002_2006': dup,
    },
    'industry_2025_table2': {
        'total': year_tables['2025_provisional_2025']['t2']['total'],
        'level1': ind_l1,
        'level2': ind_l2,
        'sum_level1_total_k': ind_l1_sum,
        'not_specified': ind_not_spec,
        'not_specified_share_pct': round(ind_not_spec['total'] / 201.0 * 100, 2) if ind_not_spec else None,
        'sum_level1_fte_k': ind_fte_sum,
    },
    'breakdowns_2025_table1': breakdowns,
    'breakdowns_2025_table3': {'age': t3_25p['age'], 'employment': t3_25p['employment'], 'sum_age_k': round(sum(x['total'] for x in t3_25p['age'] if x['total'] is not None), 1), 'sum_emp_k': round(sum(x['total'] for x in t3_25p['employment'] if x['total'] is not None), 1)},
    'fatal_breakdowns': fatal_breakdowns,
    'fatal_totals': fatal_totals,
    'year_table_totals': {k: {'t1_total': v['t1']['total'], 't2_total': v['t2']['total'], 't3_total': v['t3']['total'], 't7_total': v['t7']['total'], 'reported_by_t1': v['t1']['reported_by']} for k, v in year_tables.items()},
    'type_series_counts_2025release': type_series_25,
    'type_series_counts_2023release': type_series_23,
    'anchors': anchors,
}

(OUT / 'stage1_statsnz_analysis.json').write_text(json.dumps(analysis, ensure_ascii=False, indent=1, default=str), encoding='utf-8')

# CSVs
with open(OUT / 'statsnz_annual_series.csv', 'w', newline='', encoding='utf-8') as f:
    cols = list(annual[0].keys())
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(annual)

with open(OUT / 'statsnz_revisions_2023_vs_2025.csv', 'w', newline='', encoding='utf-8') as f:
    cols = list(rev[0].keys())
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rev)

with open(OUT / 'statsnz_type_series.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['type', 'year', 'claims_k']); w.writeheader(); w.writerows(type_series_25)

with open(OUT / 'statsnz_industry_2025.csv', 'w', newline='', encoding='utf-8') as f:
    cols = ['label', 'level', 'parent', 'male', 'female', 'total', 'pct', 'fte_k', 'rate']
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
    for x in ind2025:
        w.writerow(x)

bd_rows = []
for blk, items in t1_25p['blocks'].items():
    for x in items:
        bd_rows.append({'block': blk, **x})
with open(OUT / 'statsnz_breakdowns_2025.csv', 'w', newline='', encoding='utf-8') as f:
    cols = ['block', 'label', 'male', 'female', 'total', 'pct', 'fte_k', 'rate']
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(bd_rows)

with open(OUT / 'statsnz_fatal_series.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['year', 'fatal_claims', 'fatal_change']); w.writeheader()
    for a in annual:
        w.writerow({'year': a['year'], 'fatal_claims': a['fatal_claims'], 'fatal_change': a['fatal_change']})

print('analysis written')
print('years', years25[0], years25[-1], len(annual))
print('claims 2002->2025', t1_25['claims'][2002], '->', t1_25['claims'][2025], pc(t1_25['claims'][2002], t1_25['claims'][2025]))
print('rate 2002->2025', t1_25['rate'][2002], '->', t1_25['rate'][2025], pc(t1_25['rate'][2002], t1_25['rate'][2025]))
print('2024->2025 claims', pc(t1_25['claims'][2024], t1_25['claims'][2025]), 'rate', pc(t1_25['rate'][2024], t1_25['rate'][2025]))
print('fatal revisions', revisions['summary']['fatal'])
print('claims revisions', revisions['summary']['claims'])
print('type other undefined', [x for x in other_undef if x['year'] in (2011, 2012, 2013, 2014, 2015, 2025)])
print('industry L1 sum', ind_l1_sum, 'notspec share', analysis['industry_2025_table2']['not_specified_share_pct'])
print('admin jump', t5_ind_25['Administrative and support services'].get(2021), t5_ind_25['Administrative and support services'].get(2022))
print('fatal totals', json.dumps(fatal_totals, ensure_ascii=False))
print('trends', json.dumps(trends, ensure_ascii=False)[:400])
