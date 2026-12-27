# -*- coding: utf-8 -*-
"""Stage 1 data check for Stats NZ work-related injury claims 2002-2025 measurement audit.
Reads frozen workbooks/pages/snapshots under 阶段1-B-工作相关索赔测量审计/_cache and writes
stage1_statsnz_check.json with named assertions.
"""
import json, hashlib, re, html
from pathlib import Path
import openpyxl

OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')
CACHE = OUT / '_cache'
SRC = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz')
R24 = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_radar\_cache_r24\statsnz')

checks = []
def chk(name, cond, detail=''):
    ok = bool(cond)
    checks.append({'name': name, 'ok': ok, 'detail': str(detail)[:400] if detail is not None else ''})
    if not ok:
        print('FAIL', name, detail)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

# 1) cache manifest & files
man = json.loads((SRC / 'stage1_statsnz_cache_manifest.json').read_text(encoding='utf-8'))
chk('manifest_items_n', len(man['items']) == 10, len(man['items']))
for it in man['items']:
    p = CACHE / it['file']
    chk(f"cache_exists_{it['file']}", p.exists(), it['file'])
    if p.exists():
        chk(f"cache_sha_{it['file']}", sha(p) == it['sha256'], sha(p)[:16])
        chk(f"cache_bytes_{it['file']}", p.stat().st_size == it['bytes'], p.stat().st_size)

wbs = man['workbooks']
chk('workbooks_n', len(wbs) == 7, len(wbs))
chk('workbooks_all_match_radar_cache', all(w['matches_radar_cache'] is True for w in wbs), [w['matches_radar_cache'] for w in wbs])
chk('workbooks_2025_release_n', sum(1 for w in wbs if w['release'] == '2025') == 4)
chk('workbooks_2023_release_n', sum(1 for w in wbs if w['release'] == '2023') == 3)

dm = json.loads((CACHE / 'datainfo_snapshots_manifest.json').read_text(encoding='utf-8'))
chk('datainfo_snapshots_n', len(dm['items']) == 4, len(dm['items']))
for it in dm['items']:
    p = CACHE / it['file']
    chk(f"datainfo_sha_{it['file']}", p.exists() and sha(p) == it['sha256'], it['file'])

# 2) workbook loading
def wb(name):
    return openpyxl.load_workbook(CACHE / name, data_only=True)

class WB:
    def __init__(self, w):
        self.w = w
        self.names = {str(n).strip(): n for n in w.sheetnames}
    def __getitem__(self, name):
        return self.w[self.names.get(name, name)]

W25T = WB(wb('workbook_2025_trends-tables-for-2002-2025.xlsx'))
W23T = WB(wb('workbook_2023_trends-tables-for-2002-2023.xlsx'))
W25F23 = WB(wb('workbook_2025_final-tables-for-2023.xlsx'))
W25F24 = WB(wb('workbook_2025_final-tables-for-2024.xlsx'))
W25P25 = WB(wb('workbook_2025_provisional-tables-for-2025.xlsx'))
W23F22 = WB(wb('workbook_2023_final-tables-for-2022.xlsx'))
W23P23 = WB(wb('workbook_2023_provisional-tables-for-2023.xlsx'))

chk('sheets_2025T', [n for n in W25T.w.sheetnames] == ['Contents', 'Table 1', 'Table 2', 'Table 3', 'Table 4', 'Table 5'], W25T.w.sheetnames)
chk('sheets_2023T', [n.strip() for n in W23T.w.sheetnames] == ['Contents', 'Table 1', 'Table 2', 'Table 3', 'Table 4', 'Table 5'], W23T.w.sheetnames)
for nm, w in [('2025p25', W25P25), ('2025f24', W25F24), ('2025f23', W25F23), ('2023p23', W23P23), ('2023f22', W23F22)]:
    chk(f'sheets_{nm}_9tables', len(w.w.sheetnames) == 10 and w.w.sheetnames[0] == 'Contents', w.w.sheetnames)

def rval(ws, r, c):
    return ws.cell(r, c).value

def years_header(ws, row, start):
    out = {}
    for c in range(start, ws.max_column + 1):
        v = ws.cell(row, c).value
        if v is None:
            continue
        s = str(v)
        dg = ''.join(ch for ch in s.split('(')[0] if ch.isdigit())
        if len(dg) == 4:
            out[int(dg)] = (c, s)
    return out

def t1_series(w):
    ws = w['Table 1']
    yc = years_header(ws, 6, 3)
    keys = {'claims': 7, 'rate': 8, 'people': 9, 'entitlement': 10, 'ent_rate': 11, 'ent_share': 12, 'fatal': 13}
    return {k: {y: rval(ws, r, c) for y, (c, s) in yc.items()} for k, r in keys.items()}, yc

t25, yc25 = t1_series(W25T)
t23, yc23 = t1_series(W23T)
chk('t1_2025_years', sorted(yc25) == list(range(2002, 2026)), len(yc25))
chk('t1_2023_years', sorted(yc23) == list(range(2002, 2024)), len(yc23))
chk('t1_2025_header_provisional', yc25[2025][1].strip() == '2025 (P)', yc25[2025][1])
chk('t1_2023_header_provisional', yc23[2023][1].strip() == '2023 (P)', yc23[2023][1])

# 3) annual key values
kv = {
    ('claims', 2002): 258.4, ('claims', 2011): 214.2, ('claims', 2012): 209.6, ('claims', 2015): 226.5, ('claims', 2016): 230.7,
    ('claims', 2022): 224.3, ('claims', 2023): 228.7, ('claims', 2024): 212.5, ('claims', 2025): 201.0,
    ('rate', 2002): 154, ('rate', 2011): 111, ('rate', 2012): 110, ('rate', 2015): 108, ('rate', 2016): 105,
    ('rate', 2022): 89, ('rate', 2023): 88, ('rate', 2024): 82, ('rate', 2025): 78,
    ('entitlement', 2002): 33.4, ('entitlement', 2011): 25.2, ('entitlement', 2023): 47.1, ('entitlement', 2025): 44.6,
    ('fatal', 2002): 123, ('fatal', 2011): 171, ('fatal', 2021): 69, ('fatal', 2022): 84, ('fatal', 2023): 84, ('fatal', 2024): 69, ('fatal', 2025): 57,
}
for (k, y), val in kv.items():
    chk(f't1_2025_{k}_{y}', t25[k][y] == val, t25[k][y])

# 2023 release fits
chk('t1_2023_claims_2023', t23['claims'][2023] == 226.6, t23['claims'][2023])
chk('t1_2023_rate_2023', t23['rate'][2023] == 86, t23['rate'][2023])
chk('t1_2023_fatal_2023', t23['fatal'][2023] == 54, t23['fatal'][2023])
chk('t1_2023_fatal_2022', t23['fatal'][2022] == 81, t23['fatal'][2022])
chk('t1_2023_entitlement_2023', t23['entitlement'][2023] == 43.2, t23['entitlement'][2023])
chk('t1_2023_claims_2022', t23['claims'][2022] == 225.4, t23['claims'][2022])

def pc(a, b):
    return round((b - a) / a * 100, 2)

chk('change_claims_2002_2025', pc(t25['claims'][2002], t25['claims'][2025]) == -22.21)
chk('change_rate_2002_2025', pc(t25['rate'][2002], t25['rate'][2025]) == -49.35)
chk('change_claims_2024_2025', pc(t25['claims'][2024], t25['claims'][2025]) == -5.41)
chk('change_rate_2024_2025', pc(t25['rate'][2024], t25['rate'][2025]) == -4.88)
chk('change_claims_2015_2016', pc(t25['claims'][2015], t25['claims'][2016]) == 1.85, pc(t25['claims'][2015], t25['claims'][2016]))
chk('change_rate_2015_2016', pc(t25['rate'][2015], t25['rate'][2016]) == -2.78, pc(t25['rate'][2015], t25['rate'][2016]))
chk('claims_2024_minus_2025_10k', round(t25['claims'][2024] - t25['claims'][2025], 1) == 11.5)

# implied FTE 2015/2016/2002/2025
def imp_fte(y):
    return round(t25['claims'][y] / t25['rate'][y] * 1000, 1)
chk('implied_fte_2002', abs(imp_fte(2002) - 1677.9) < 0.2, imp_fte(2002))
chk('implied_fte_2015', abs(imp_fte(2015) - 2097.2) < 0.2, imp_fte(2015))
chk('implied_fte_2016', abs(imp_fte(2016) - 2197.1) < 0.2, imp_fte(2016))
chk('implied_fte_2025', abs(imp_fte(2025) - 2576.9) < 0.2, imp_fte(2025))
chk('implied_fte_change_2015_2016', round((imp_fte(2016) / imp_fte(2015) - 1) * 100, 2) == 4.76, round((imp_fte(2016) / imp_fte(2015) - 1) * 100, 2))
chk('implied_fte_change_2002_2025', round((imp_fte(2025) / imp_fte(2002) - 1) * 100, 1) == 53.6, round((imp_fte(2025) / imp_fte(2002) - 1) * 100, 1))

# 4) revisions 2023 vs 2025
rev = {}
for k in ['claims', 'rate', 'people', 'entitlement', 'ent_rate', 'ent_share', 'fatal']:
    rev[k] = {y: round(t25[k][y] - t23[k][y], 2) for y in range(2002, 2024) if t25[k][y] != t23[k][y]}
chk('rev_claims', rev['claims'] == {2018: 0.3, 2019: 0.2, 2020: 0.2, 2021: 0.2, 2022: -1.1, 2023: 2.1}, rev['claims'])
chk('rev_rate', rev['rate'] == {2019: 1, 2021: 1, 2022: 1, 2023: 2}, rev['rate'])
chk('rev_fatal', rev['fatal'] == {2018: 3, 2019: 3, 2021: -3, 2022: 3, 2023: 30}, rev['fatal'])
chk('rev_entitlement', rev['entitlement'] == {2020: 0.1, 2022: 0.3, 2023: 3.9}, rev['entitlement'])
chk('rev_fatal_2023_pct', pc(54, 84) == 55.56, pc(54, 84))
chk('rev_claims_2023_pct', pc(226.6, 228.7) == 0.93, pc(226.6, 228.7))
chk('rev_claims_2022_pct', pc(225.4, 224.3) == -0.49, pc(225.4, 224.3))
chk('rev_entitlement_2023_pct', pc(43.2, 47.1) == 9.03, pc(43.2, 47.1))
chk('rev_rate_2023_pct', pc(86, 88) == 2.33, pc(86, 88))

# 5) type series
ws = W25T['Table 2']
yc = years_header(ws, 8, 4)
def row_by_label(ws, label, col=1):
    for r in range(1, ws.max_row + 1):
        v = ws.cell(r, col).value
        if v is not None and str(v).strip().startswith(label):
            return r
    return None
ou_row = row_by_label(ws, 'Other and undefined')
tot_row = None
for r in range(8, 30):
    if ws.cell(r, 1).value and str(ws.cell(r, 1).value).strip() == 'Total':
        tot_row = r; break
chk('t2_total_row', tot_row is not None, tot_row)
chk('t2_ou_row', ou_row is not None, ou_row)
ou = {y: rval(ws, ou_row, c) for y, (c, s) in yc.items()}
tt = {y: rval(ws, tot_row, c) for y, (c, s) in yc.items()}
chk('ou_2011', ou[2011] == 7.1 and round(ou[2011] / tt[2011] * 100, 2) == 3.31, (ou[2011], round(ou[2011] / tt[2011] * 100, 2)))
chk('ou_2012', ou[2012] == 34.0 and round(ou[2012] / tt[2012] * 100, 2) == 16.22, ou[2012])
chk('ou_2013', ou[2013] == 34.7 and round(ou[2013] / tt[2013] * 100, 2) == 16.2, ou[2013])
chk('ou_2014', ou[2014] == 36.9 and round(ou[2014] / tt[2014] * 100, 2) == 16.54, ou[2014])
chk('ou_2015', ou[2015] == 9.3 and round(ou[2015] / tt[2015] * 100, 2) == 4.11, ou[2015])
chk('ou_2024', ou[2024] == 9.9 and round(ou[2024] / tt[2024] * 100, 2) == 4.66, ou[2024])
chk('ou_2025', ou[2025] == 9.1 and round(ou[2025] / tt[2025] * 100, 2) == 4.53, ou[2025])
chk('ou_peak_2014', max(ou, key=lambda y: ou[y] / tt[y]) == 2014, max(ou, key=lambda y: ou[y] / tt[y]))
chk('ou_2012_vs_2011_ratio', round((ou[2012] / tt[2012]) / (ou[2011] / tt[2011]), 1) == 4.9, round((ou[2012] / tt[2012]) / (ou[2011] / tt[2011]), 2))
# type 2025 distribution
soft = row_by_label(ws, 'Soft tissue injury', 3)
chk('soft_2025_k', rval(ws, soft, yc[2025][0]) == 134.2, rval(ws, soft, yc[2025][0]))
deaf = row_by_label(ws, 'Industrial deafness', 3)
chk('deaf_2025_k', rval(ws, deaf, yc[2025][0]) == 3.7, rval(ws, deaf, yc[2025][0]))

# 6) Table 5 experimental industry
ws5 = W25T['Table 5']
yc5 = years_header(ws5, 7, 4)
def t5row(label):
    for r in range(1, ws5.max_row + 1):
        v = ws5.cell(r, 1).value
        if v is not None and str(v).strip() == label:
            return r
    return None
rows5 = {lbl: t5row(lbl) for lbl in ['Health care and social assistance', 'Arts and recreation services', 'Other services', 'Administrative and support services', 'Not specified', 'Total']}
chk('t5_rows_found', all(v is not None for v in rows5.values()), rows5)
def t5val(lbl, y):
    return rval(ws5, rows5[lbl], yc5[y][0])
chk('admin_2021', t5val('Administrative and support services', 2021) == 3.7, t5val('Administrative and support services', 2021))
chk('admin_2022', t5val('Administrative and support services', 2022) == 9.6, t5val('Administrative and support services', 2022))
chk('admin_jump_pct', pc(3.7, 9.6) == 159.46, pc(3.7, 9.6))
chk('admin_2025', t5val('Administrative and support services', 2025) == 7.1)
chk('notspec_exp_2009', round(t5val('Not specified', 2009) / t5val('Total', 2009) * 100, 2) == 16.18)
chk('notspec_exp_2012', round(t5val('Not specified', 2012) / t5val('Total', 2012) * 100, 2) == 8.21)
chk('notspec_exp_2025', round(t5val('Not specified', 2025) / t5val('Total', 2025) * 100, 2) == 14.53)
# duplicate rows 2002-2006 & sum excess
dup = {y: (t5val('Health care and social assistance', y), t5val('Arts and recreation services', y), t5val('Other services', y)) for y in range(2002, 2007)}
chk('t5_dup_rows_2002_2006', all(a == b == c for a, b, c in dup.values()), dup)
chk('t5_arts_other_zero_2007', t5val('Arts and recreation services', 2007) == 0 and t5val('Other services', 2007) == 0)
excess = {}
for y in range(2002, 2026):
    s = 0
    for r in range(9, rows5['Total']):
        lbl = ws5.cell(r, 1).value
        if lbl and str(lbl).strip() not in ('', 'Total'):
            v = rval(ws5, r, yc5[y][0])
            if isinstance(v, (int, float)):
                s += v
    excess[y] = round(s - t5val('Total', y), 1)
chk('t5_excess_2002_2006_high', all(excess[y] >= 11.5 for y in range(2002, 2007)), excess)
chk('t5_excess_late_small', all(abs(excess[y]) <= 0.5 for y in range(2007, 2026)), {k: v for k, v in excess.items() if abs(v) > 0.5})

# 7) year-specific tables
def t1_total(w):
    ws = w['Table 1']
    for r in range(1, 15):
        if ws.cell(r, 1).value and str(ws.cell(r, 1).value).strip() == 'Total':
            return {'male': rval(ws, r, 3), 'female': rval(ws, r, 4), 'total': rval(ws, r, 5), 'pct': rval(ws, r, 6), 'fte_k': rval(ws, r, 7), 'rate': rval(ws, r, 8)}, r
    return None, None

tot25p, _ = t1_total(W25P25)
tot24, _ = t1_total(W25F24)
tot23, _ = t1_total(W25F23)
tot23p, _ = t1_total(W23P23)
tot22, _ = t1_total(W23F22)
chk('t1_tot_25p', tot25p == {'male': 135.8, 'female': 64.8, 'total': 201.0, 'pct': 100.0, 'fte_k': 2569.0, 'rate': 78.0}, tot25p)
chk('t1_tot_24f', tot24['total'] == 212.5 and tot24['rate'] == 82.0 and tot24['fte_k'] == 2593.0, tot24)
chk('t1_tot_23f', tot23['total'] == 228.7 and tot23['rate'] == 88.0 and tot23['fte_k'] == 2600.0, tot23)
chk('t1_tot_23p', tot23p['total'] == 226.6 and tot23p['rate'] == 86.0 and tot23p['fte_k'] == 2627.0, tot23p)
chk('t1_tot_22f', tot22['total'] == 225.4 and tot22['rate'] == 88.0 and tot22['fte_k'] == 2548.0, tot22)
chk('t1_fte_rev_2023', round((2600 - 2627) / 2627 * 100, 2) == -1.03, round((2600 - 2627) / 2627 * 100, 2))
chk('t1_fte_24_25', pc(2593.0, 2569.0) == -0.93, pc(2593.0, 2569.0))

def reported_by(w):
    ws = w['Table 1']
    for r in range(1, 8):
        for c in range(1, 4):
            v = ws.cell(r, c).value
            if isinstance(v, str) and v.strip().lower().startswith('reported by'):
                return v.strip()
    return None
chk('reported_2025_tables', all(reported_by(w) == 'Reported by 20 June 2026' for w in [W25P25, W25F24, W25F23]), [reported_by(w) for w in [W25P25, W25F24, W25F23]])
chk('reported_2023_tables', all(reported_by(w) == 'Reported by 20 June 2024' for w in [W23P23, W23F22]), [reported_by(w) for w in [W23P23, W23F22]])

# 2025 Table 1 blocks values
def find_block_items(w, sheet, header_prefix, stop_prefixes):
    ws = w[sheet]
    out = []; started = False
    for r in range(1, ws.max_row + 1):
        a = ws.cell(r, 1).value
        if a is None:
            continue
        a = str(a).strip()
        if a.startswith(header_prefix):
            started = True; continue
        if started:
            if any(a.startswith(p) for p in stop_prefixes):
                break
            if a.startswith(('1 ', '2 ', '3 ', '4 ', '5 ', '6 ', '7 ', '8 ', '9 ', '10', '11', '12', '13', '14', '15', 'Note', 'Symbol', 'Source')):
                continue
            c = ws.cell(r, 2).value
            label = a if c is None or str(c).strip() == '' else f'{a} / {c}'
            v = rval(ws, r, 5)
            if isinstance(v, (int, float)):
                out.append((label, v))
    return out

reg = find_block_items(W25P25, 'Table 1', 'Geographic region', ['Scene of injury'])
scene = find_block_items(W25P25, 'Table 1', 'Scene of injury', ['Body site of injury'])
body = find_block_items(W25P25, 'Table 1', 'Body site of injury', ['Occupation'])
occ = find_block_items(W25P25, 'Table 1', 'Occupation', ['Type of payment'])
pay = find_block_items(W25P25, 'Table 1', 'Type of payment', ['1 Injuries occurring'])
eth = find_block_items(W25P25, 'Table 1', 'Ethnic group', ['Geographic region'])
chk('t1_region_sum', round(sum(v for _, v in reg), 1) == 200.9, round(sum(v for _, v in reg), 1))
chk('t1_scene_sum', round(sum(v for _, v in scene), 1) == 201.1, round(sum(v for _, v in scene), 1))
chk('t1_body_sum', round(sum(v for _, v in body), 1) == 200.8, round(sum(v for _, v in body), 1))
chk('t1_occ_sum', round(sum(v for _, v in occ), 1) == 200.8, round(sum(v for _, v in occ), 1))
chk('t1_pay_sum', round(sum(v for _, v in pay), 1) == 201.0, round(sum(v for _, v in pay), 1))
chk('t1_eth_sum_over_total', round(sum(v for _, v in eth), 1) == 209.5, round(sum(v for _, v in eth), 1))
chk('t1_eth_sum_gt_total', sum(v for _, v in eth) > 201.0)
dpay = dict(pay)
chk('t1_medical_fees', dpay.get('Medical fees only') == 156.6, dpay)
chk('t1_medical_fees_share', round(156.6 / 201.0 * 100, 2) == 77.91, round(156.6 / 201.0 * 100, 2))
dreg = dict(reg)
chk('t1_gisborne', dreg.get("Gisborne/Hawke's Bay") == 12.2)
chk('t1_wellington', dreg.get('Wellington') == 15.0)
db = dict(body)
chk('t1_abdomen', db.get('Abdomen (including pelvis, kidney, lower back/spine)') == 38.2)
chk('t1_wrist', db.get('Wrist and hand') == 37.3)

# Table 2 2025 industry/type
ws2 = W25P25['Table 2']
ind_rows = []
sec = None
for r in range(1, ws2.max_row + 1):
    a = ws2.cell(r, 1).value; c = ws2.cell(r, 3).value
    if a is not None and str(a).strip().startswith('Industry'):
        sec = 'ind'; continue
    if a is not None and str(a).strip().startswith('Type of injury'):
        sec = 'type'; continue
    if sec == 'ind':
        if a and str(a).strip() == 'Total':
            continue
        if a and (ws2.cell(r, 2).value is None) and isinstance(rval(ws2, r, 6), (int, float)):
            ind_rows.append((str(a).strip(), rval(ws2, r, 6), rval(ws2, r, 8), rval(ws2, r, 9)))
chk('t2_ind_l1_n', len(ind_rows) == 20, len(ind_rows))
l1sum = round(sum(x[1] for x in ind_rows), 1)
chk('t2_ind_l1_sum', l1sum == 201.1, l1sum)
dind = {x[0]: x[1] for x in ind_rows}
chk('t2_notspec', dind.get('Not specified') == 29.2, dind.get('Not specified'))
chk('t2_notspec_share', round(29.2 / 201.0 * 100, 2) == 14.53, round(29.2 / 201.0 * 100, 2))
dr_ind = {x[0]: x[3] for x in ind_rows}
chk('t2_rates_top', dr_ind.get('Agriculture, forestry, and fishing') == 132 and dr_ind.get('Arts and recreation services') == 123 and dr_ind.get('Manufacturing') == 113 and dr_ind.get('Construction') == 106, dr_ind)
chk('t2_rate_finance', dr_ind.get('Financial and insurance services') == 8)
chk('t2_total_fte', rval(ws2, 10, 8) == 2569, rval(ws2, 10, 8))

# Table 3 2025 age / employment
ws3 = W25P25['Table 3']
def t3section(prefix, stop):
    out = []; on = False
    for r in range(1, ws3.max_row + 1):
        a = ws3.cell(r, 1).value
        if a is None:
            continue
        a = str(a).strip()
        if a.startswith(prefix):
            on = True; continue
        if on:
            if a.startswith(stop):
                break
            if a.startswith(('1 ', '2 ', '3 ', '4 ', '5 ', '6 ', '7 ', '8 ', 'Note', 'Symbol', 'Source')):
                continue
            v = rval(ws3, r, 5)
            if isinstance(v, (int, float)):
                out.append((a, v, rval(ws3, r, 14)))
    return out
age3 = t3section('Age group', 'Employment status')
emp3 = t3section('Employment status', '1 Injuries')
chk('t3_age_sum', round(sum(x[1] for x in age3), 1) == 201.1, round(sum(x[1] for x in age3), 1))
chk('t3_emp_sum', round(sum(x[1] for x in emp3), 1) == 200.9, round(sum(x[1] for x in emp3), 1))
dage = {x[0]: (x[1], x[2]) for x in age3}
chk('t3_75plus', dage.get('75 and over') == (2.6, 116), dage.get('75 and over'))
chk('t3_15_24', dage.get('15–24') == (29.2, 101), dage.get('15–24'))
demp = {x[0]: x[1] for x in emp3}
chk('t3_emp_worker', demp.get('Employee') == 174.1 and demp.get('Self-employed') == 26.8, demp)

# Table 7 fatal
def t7total(w):
    ws = w['Table 7']
    for r in range(1, 20):
        a = ws.cell(r, 1).value
        if a and str(a).strip().startswith('Total'):
            return {'count': rval(ws, r, 4), 'pct': rval(ws, r, 5), 'rate': rval(ws, r, 6)}
    return None
chk('t7_2025_total', t7total(W25P25)['count'] == 57 and t7total(W25P25)['rate'] == 2, t7total(W25P25))
chk('t7_2024_total', t7total(W25F24)['count'] == 69, t7total(W25F24))
chk('t7_2023_total', t7total(W25F23)['count'] == 84, t7total(W25F23))
chk('t7_2023p_total', t7total(W23P23)['count'] == 54, t7total(W23P23))
chk('t7_2022_total', t7total(W23F22)['count'] == 81, t7total(W23F22))

def t7block(w, block_prefix, stop_list):
    ws = w['Table 7']
    out = {}; on = False
    for r in range(1, ws.max_row + 1):
        a = ws.cell(r, 1).value
        if a is None:
            continue
        a = str(a).strip()
        if a.startswith(block_prefix):
            on = True; continue
        if on:
            if any(a.startswith(s) for s in stop_list):
                break
            if a.startswith(('1 ', '2 ', '3 ', '4 ', '5 ', '6 ', '7 ', '8 ', '9 ', '10', '11', 'Note', 'Symbol', 'Source')):
                continue
            v = rval(ws, r, 4)
            if isinstance(v, (int, float)):
                out[a] = v
    return out
sex25 = t7block(W25P25, 'Sex', ['Age group'])
sex24 = t7block(W25F24, 'Sex', ['Age group'])
sex23 = t7block(W25F23, 'Sex', ['Age group'])
chk('t7_2025_sex', sex25 == {'Male': 51, 'Female': 6}, sex25)
chk('t7_2024_sex_rounding', sex24 == {'Male': 72, 'Female': 0} and sum(sex24.values()) == 72 and 72 > 69, sex24)
chk('t7_2023_sex_rounding', sex23 == {'Male': 78, 'Female': 9} and sum(sex23.values()) == 87 and 87 > 84, sex23)
ind7_25 = t7block(W25P25, 'Industry', ['Occupation'])
occ7_25 = t7block(W25P25, 'Occupation', ['1 Injuries'])
ind7_24 = t7block(W25F24, 'Industry', ['Occupation'])
occ7_24 = t7block(W25F24, 'Occupation', ['1 Injuries'])
chk('t7_2025_ind_notspec', ind7_25.get('Not specified') == 27, ind7_25.get('Not specified'))
chk('t7_2025_ind_share', round(27 / 57 * 100, 1) == 47.4, round(27 / 57 * 100, 1))
chk('t7_2025_occ_notspec', occ7_25.get('Not specified') == 36, occ7_25.get('Not specified'))
chk('t7_2025_occ_share', round(36 / 57 * 100, 1) == 63.2, round(36 / 57 * 100, 1))
chk('t7_2024_ind_notspec', ind7_24.get('Not specified') == 33, ind7_24.get('Not specified'))
chk('t7_2024_occ_notspec', occ7_24.get('Not specified') == 48, occ7_24.get('Not specified'))

# 8) notes tokens in workbooks
def wb_text(w):
    parts = []
    for sn in w.w.sheetnames:
        ws = w.w[sn]
        for row in ws.iter_rows(values_only=True):
            for v in row:
                if isinstance(v, str):
                    parts.append(v)
    return ' '.join(parts)
txt25 = wb_text(W25T) + ' ' + wb_text(W25P25) + ' ' + wb_text(W25F24) + ' ' + wb_text(W25F23)
txt23 = wb_text(W23T) + ' ' + wb_text(W23P23) + ' ' + wb_text(W23F22)
for tok in ['up to two years', 'Random rounding to base 3', 'Household Labour Force Survey (HLFS) redevelopment', 'rounded to the nearest hundred', 'Other and undefined', 'other and unspecified', 'full-time equivalent employees (FTEs)']:
    chk(f'txt25_tok_{tok[:30]}', tok.lower() in txt25.lower(), tok)
chk('txt25_fatal_final_note', 'fatal work-related injuries can take up to two years to become finalised' in txt25.lower())
chk('txt25_hlfs_note', 'hlfs' in txt25.lower() and 'redevelopment' in txt25.lower())
chk('txt23_provisional_note', '2023' in txt23 and 'provisional' in txt23.lower())

# 9) release pages
p25 = (CACHE / 'page_2025_release.html').read_text(encoding='utf-8', errors='ignore')
p24 = (CACHE / 'page_2024_release_withdrawn.html').read_text(encoding='utf-8', errors='ignore')
p23 = (CACHE / 'page_2023_release_archive.html').read_text(encoding='utf-8', errors='ignore')
def page_unwrap(t):
    s = t.replace('\\/', '/').replace('\\"', '"').replace('\\n', '<br>')
    s = html.unescape(html.unescape(s))
    return s
u25 = page_unwrap(p25); u24 = page_unwrap(p24); u23 = page_unwrap(p23)
for tok in ['A total of 201,000 work-related claims were made in 2025 (down 11,500 from 2024)',
            '78 claims per 1,000 full-time equivalent employees',
            '91 percent of claimants made only one work-related injury claim',
            '97 claims per 1,000 FTEs', '56 claims per 1,000 FTEs',
            '116 claims per 1,000 FTEs', '101 claims per 1,000 FTEs',
            '132 for agriculture, forestry, and fishing', '123 for arts and recreation services',
            '113 for manufacturing', '106 for construction',
            '117 for Gisborne/Hawke', '111 for Otago/Southland', '107 for Northland', '52 for Wellington', '64 for Auckland',
            '38,200 claims', '37,300 claims', '134,200 claims', '3,700 claims',
            'provisional statistics for work-related claims for injuries in the 2025 calendar year']:
    chk(f'p25_tok_{tok[:28]}', tok in u25, tok)
chk('p25_placeholder', 'will be released in September 2027' in u25)
for tok in ['removed the Excel tables and key facts from this page because of errors in the data',
            '23 September 2026', 'corrected data', 'final tables for 2024, updated trend data, and the final tables for 2023']:
    chk(f'p24_tok_{tok[:28]}', tok in u24, tok)
chk('p24_no_xlsx_links', '.xlsx' not in p24 and 'Download-data' not in p24)
for tok in ['226,600 work-related injury claims', '86 claims per 1,000 full-time equivalent employees',
            '43,200 work-related injury claims involving entitlement payments', 'total number of fatal work-related injury claims in 2023 was 54',
            'down from 81 in 2022', 'lowest number of fatal claims in a single year since the start of the series in 2002']:
    chk(f'p23_tok_{tok[:28]}', tok in u23, tok)

# 10) DataInfo+ snapshots
dq = (CACHE / 'datainfo_data_quality_general.md').read_text(encoding='utf-8')
dc = (CACHE / 'datainfo_wri_2025_datacollection.md').read_text(encoding='utf-8')
for tok in ['as reported by 28 July 2026', 'Work-related injury claims 2025 data collection', '2025 figures are provisional; final figures for 2025 will be published in 2027']:
    chk(f'dc_tok_{tok[:30]}', tok in dc, tok)
for tok in ['accepted by 20 June 2025', 'provisional statistics for work-related claims for injuries in the 2024 calendar year',
            'It also includes final statistics for injuries in the 2023 calendar year', 'Before 2015 we excluded them because of data quality issues',
            "categorised as 'Other and undefined' for 2012-14", "categorised as 'Unobtainable' for 2012-15",
            'over counted by approximately 2.6% on average each year', 'was redeveloped', 'On 2 July 2025, the HLFS underwent a population rebase',
            'random rounding to base 3', 'rounded to the nearest hundred', 'Treatment lasting less than three hours',
            'Level 1 ANZSIC', 'we do not recommend comparing the results from Injury statistics - work-related claims: 2017 release']:
    chk(f'dq_tok_{tok[:30]}', tok in dq, tok)
chk('dq_stale_ref_period', '2024 calendar year' in dq and '2023 calendar year' in dq and '20 June 2025' in dq)
chk('dq_conflict_reporting_cutoff', ('28 July 2026' in dc) and ('20 June 2026' not in dc) and ('20 June 2025' in dq))
concept = (CACHE / 'datainfo_wri_concept.md').read_text(encoding='utf-8')
chk('concept_occupation_rates_unavailable', 'Occupation incidence rates are not available' in concept, 'concept snapshot')
chk('concept_aep_from_2015', 'AEP claims included from 2015' in concept)
chk('concept_provisional_two_years', 'provisional for one year, becoming final after two years' in concept)

# 11) SIOI context snapshots
sioi = (CACHE / 'page_sioi_2025_release.html').read_text(encoding='utf-8', errors='ignore')
usioi = page_unwrap(sioi)
for tok in ['undercounted by 12', 'undercounted by 17', '2023 and 2024 releases have been removed',
            'modernised data processing system for injury statistics', 'incorrect in the legacy system']:
    chk(f'sioi_tok_{tok[:30]}', tok in usioi, tok)

failed = [c for c in checks if not c['ok']]
out = {
    'stage': '阶段1-B-工作相关索赔测量审计',
    'date': '2026-12-27',
    'source': 'Stats NZ Injury statistics - work-related claims: 2025 release (published 2026-09-23); 2023 release archived workbooks; 2024 release withdrawn page; DataInfo+ text snapshots; SIOI 2000-2025 correction notice (context)',
    'n_checks': len(checks), 'n_failed': len(failed), 'failed': failed, 'checks': checks,
    'manifest_summary': {'workbooks': [{'release': w['release'], 'name': w['name'], 'bytes': w['bytes'], 'sha256': w['sha256']} for w in wbs],
                         'pages': [{'file': it['file'], 'bytes': it['bytes'], 'sha256': it['sha256']} for it in man['items'] if it['file'].endswith('.html')]},
}
(OUT / 'stage1_statsnz_check.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('checks', len(checks), 'failed', len(failed))
for f in failed[:30]:
    print('FAIL', f['name'], f['detail'])
print('saved', OUT / 'stage1_statsnz_check.json')
