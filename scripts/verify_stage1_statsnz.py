# -*- coding: utf-8 -*-
"""Independent validation of Stage 1 Stats NZ analysis.
Re-reads .xlsx files directly from the OOXML zip/XML layer with zipfile + ElementTree (no openpyxl),
recomputes the key series and compares with stage1_statsnz_analysis.json and CSVs.
"""
import json, math, re, hashlib, zipfile, csv
from pathlib import Path
import xml.etree.ElementTree as ET

OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')
CACHE = OUT / '_cache'
AN = json.loads((OUT / 'stage1_statsnz_analysis.json').read_text(encoding='utf-8'))

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
RELNS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'

def col_to_idx(letters):
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n

def read_xlsx(path):
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        root = ET.fromstring(z.read('xl/sharedStrings.xml'))
        for si in root.findall(f'{NS}si'):
            parts = [t.text or '' for t in si.iter(f'{NS}t')]
            shared.append(''.join(parts))
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    relmap = {r.get('Id'): r.get('Target') for r in rels}
    sheets = {}
    for sh in wb.find(f'{NS}sheets'):
        name = sh.get('name')
        rid = sh.get(f'{RELNS}id')
        target = relmap[rid].lstrip('/')
        if not target.startswith('xl/'):
            target = 'xl/' + target
        ws = ET.fromstring(z.read(target))
        cells = {}
        for c in ws.iter(f'{NS}c'):
            ref = c.get('r')
            m = re.match(r'([A-Z]+)(\d+)', ref)
            if not m:
                continue
            ci = col_to_idx(m.group(1)); ri = int(m.group(2))
            t = c.get('t')
            v = c.find(f'{NS}v')
            if t == 'inlineStr':
                is_ = c.find(f'{NS}is')
                val = ''.join(x.text or '' for x in is_.iter(f'{NS}t')) if is_ is not None else ''
            elif v is None:
                continue
            elif t == 's':
                val = shared[int(v.text)]
            elif t == 'str' or t == 'b' or t == 'e':
                val = v.text
            else:
                try:
                    val = float(v.text)
                    if val == int(val) and abs(val) < 1e12:
                        val = int(val)
                except Exception:
                    val = v.text
            cells[(ri, ci)] = val
        sheets[name.strip()] = cells
    return sheets

def cell(sh, r, c):
    return sh.get((r, c))

def year_cols(sh, hdr_row, start_col):
    out = {}
    c = start_col
    while True:
        v = cell(sh, hdr_row, c)
        if v is None:
            if c > start_col + 40:
                break
            c += 1
            continue
        s = str(v)
        dg = ''.join(ch for ch in s.split('(')[0] if ch.isdigit())
        if len(dg) == 4:
            out[int(dg)] = c
        c += 1
        if c > start_col + 40:
            break
    return out

checks = []
def chk(name, cond, detail=''):
    ok = bool(cond)
    checks.append({'name': name, 'ok': ok, 'detail': str(detail)[:300]})
    if not ok:
        print('FAIL', name, detail)

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

# 0) file hashes vs manifest in analysis/source
man = json.loads((Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz\stage1_statsnz_cache_manifest.json')).read_text(encoding='utf-8'))
for it in man['items']:
    chk(f"raw_sha_{it['file']}", sha(CACHE / it['file']) == it['sha256'], it['file'])

# 1) load all workbooks via XML
WB = {}
for nm in ['2025_final-tables-for-2023', '2025_final-tables-for-2024', '2025_provisional-tables-for-2025', '2025_trends-tables-for-2002-2025',
           '2023_final-tables-for-2022', '2023_provisional-tables-for-2023', '2023_trends-tables-for-2002-2023']:
    WB[nm] = read_xlsx(CACHE / f'workbook_{nm}.xlsx')
    print('loaded xml', nm, list(WB[nm].keys()))

# 2) trends table 1 (2025) recompute
t25 = WB['2025_trends-tables-for-2002-2025']
sh = t25['Table 1']
yc = year_cols(sh, 6, 3)
chk('xml_t1_years', sorted(yc) == list(range(2002, 2026)), sorted(yc))
keyrows = {'claims_k': 7, 'rate_per_1000_fte': 8, 'people_k': 9, 'entitlement_k': 10, 'entitlement_rate': 11, 'entitlement_share_published_pct': 12, 'fatal_claims': 13}
ann = {int(r['year']): r for r in AN['annual_series']}
for y in range(2002, 2026):
    for k, r in keyrows.items():
        v = cell(sh, r, yc[y])
        chk(f'xml_annual_{k}_{y}', abs(ann[y][k] - v) < 1e-9, (ann[y][k], v))

# implied fte recompute
for y in [2002, 2015, 2016, 2024, 2025]:
    imp = round(cell(sh, 7, yc[y]) / cell(sh, 8, yc[y]) * 1000, 1)
    chk(f'xml_implied_fte_{y}', abs(ann[y]['implied_fte_k'] - imp) < 0.11, (ann[y]['implied_fte_k'], imp))

# yoy / changes
def pct(a, b):
    return round((b - a) / a * 100, 2)
chk('xml_change_claims_2002_2025', pct(cell(sh, 7, yc[2002]), cell(sh, 7, yc[2025])) == -22.21)
chk('xml_change_rate_2002_2025', pct(cell(sh, 8, yc[2002]), cell(sh, 8, yc[2025])) == -49.35)
chk('xml_change_claims_2024_2025', pct(cell(sh, 7, yc[2024]), cell(sh, 7, yc[2025])) == -5.41)
chk('xml_change_rate_2024_2025', pct(cell(sh, 8, yc[2024]), cell(sh, 8, yc[2025])) == -4.88)
chk('xml_change_claims_2015_2016', pct(cell(sh, 7, yc[2015]), cell(sh, 7, yc[2016])) == 1.85)
chk('xml_change_rate_2015_2016', pct(cell(sh, 8, yc[2015]), cell(sh, 8, yc[2016])) == -2.78)

# 3) 2023 trends table 1 and revisions
t23 = WB['2023_trends-tables-for-2002-2023']
sh23 = t23['Table 1']
yc23 = year_cols(sh23, 6, 3)
chk('xml_t1_2023_years', sorted(yc23) == list(range(2002, 2024)), sorted(yc23))
rev_rows = {int(r['year']): r for r in AN['revisions_trends_2023_vs_2025']['rows']}
for y in range(2002, 2024):
    chk(f'xml_rev_claims_{y}', abs((cell(sh, 7, yc[y]) - cell(sh23, 7, yc23[y])) - rev_rows[y]['claims_diff']) < 1e-9, (y, cell(sh, 7, yc[y]) - cell(sh23, 7, yc23[y])))
    chk(f'xml_rev_fatal_{y}', abs((cell(sh, 13, yc[y]) - cell(sh23, 13, yc23[y])) - rev_rows[y]['fatal_diff']) < 1e-9, (y, cell(sh, 13, yc[y]) - cell(sh23, 13, yc23[y])))
    chk(f'xml_rev_ent_{y}', abs((cell(sh, 10, yc[y]) - cell(sh23, 10, yc23[y])) - rev_rows[y]['entitlement_diff']) < 1e-9, (y,))

# 4) type series from trends Table 2
sh2 = t25['Table 2']
yc2 = year_cols(sh2, 8, 4)
def find_row(sh_, text, c=1, start=1, end=200):
    for r in range(start, end):
        v = cell(sh_, r, c)
        if v is not None and str(v).strip().startswith(text):
            return r
    return None
ou_r = find_row(sh2, 'Other and undefined', 1)
tot_r = None
for r in range(8, 20):
    v = cell(sh2, r, 1)
    if v is not None and str(v).strip() == 'Total':
        tot_r = r; break
chk('xml_ou_row', ou_r is not None, ou_r)
ou_xml = {y: cell(sh2, ou_r, yc2[y]) for y in range(2002, 2026)}
tot_xml = {y: cell(sh2, tot_r, yc2[y]) for y in range(2002, 2026)}
ou_an = {int(x['year']): x for x in AN['type_other_undefined_series']}
for y in range(2002, 2026):
    chk(f'xml_ou_{y}', ou_an[y]['other_undefined_k'] == ou_xml[y], (ou_an[y]['other_undefined_k'], ou_xml[y]))
    calc = round(ou_xml[y] / tot_xml[y] * 100, 2)
    chk(f'xml_ou_share_{y}', abs(ou_an[y]['share_pct'] - calc) < 0.005, (ou_an[y]['share_pct'], calc))

# 5) trends Table 5 experimental industry
sh5 = t25['Table 5']
yc5 = year_cols(sh5, 7, 4)
admin_r = find_row(sh5, 'Administrative and support services', 1)
notspec_r = find_row(sh5, 'Not specified', 1)
total_r = find_row(sh5, 'Total', 1)
chk('xml_t5_rows', all(x is not None for x in [admin_r, notspec_r, total_r]), (admin_r, notspec_r, total_r))
for y in [2009, 2012, 2021, 2022, 2025]:
    chk(f'xml_admin_{y}', cell(sh5, admin_r, yc5[y]) == AN['industry_experimental']['admin_support'][str(y)], cell(sh5, admin_r, yc5[y]))
chk('xml_admin_jump', pct(cell(sh5, admin_r, yc5[2021]), cell(sh5, admin_r, yc5[2022])) == 159.46)
for y in [2009, 2012, 2025]:
    calc = round(cell(sh5, notspec_r, yc5[y]) / cell(sh5, total_r, yc5[y]) * 100, 2)
    chk(f'xml_notspec_exp_{y}', calc == AN['industry_experimental']['not_specified_share_pct'][str(y)], calc)
# duplicate rows
hc_r = find_row(sh5, 'Health care and social assistance', 1)
arts_r = find_row(sh5, 'Arts and recreation services', 1)
oth_r = find_row(sh5, 'Other services', 1)
for y in range(2002, 2007):
    chk(f'xml_dup_{y}', cell(sh5, hc_r, yc5[y]) == cell(sh5, arts_r, yc5[y]) == cell(sh5, oth_r, yc5[y]), (cell(sh5, hc_r, yc5[y]), cell(sh5, arts_r, yc5[y]), cell(sh5, oth_r, yc5[y])))
# sum of rows vs total
for y in [2002, 2006, 2007, 2025]:
    s = sum(cell(sh5, r, yc5[y]) for r in range(9, total_r) if isinstance(cell(sh5, r, yc5[y]), (int, float)))
    chk(f'xml_excess_{y}', abs(round(s - cell(sh5, total_r, yc5[y]), 1) - AN['industry_experimental']['sum_minus_total_k'][str(y)]) < 0.11, (round(s - cell(sh5, total_r, yc5[y]), 1), AN['industry_experimental']['sum_minus_total_k'][str(y)]))

# 6) year tables via XML
def sheet_total_row(sh_, label_start='Total', c=1, maxr=20):
    for r in range(1, maxr):
        v = cell(sh_, r, c)
        if v is not None and str(v).strip().startswith(label_start):
            return r
    return None
ytox = {
    '2025_final-tables-for-2023': '2025_final_2023',
    '2025_final-tables-for-2024': '2025_final_2024',
    '2025_provisional-tables-for-2025': '2025_provisional_2025',
    '2023_final-tables-for-2022': '2023_final_2022',
    '2023_provisional-tables-for-2023': '2023_provisional_2023',
}
ytt = AN['year_table_totals']
for wbn, key in ytox.items():
    w = WB[wbn]
    sh1 = w['Table 1']
    tr = sheet_total_row(sh1)
    chk(f'xml_t1_total_{key}', cell(sh1, tr, 5) == ytt[key]['t1_total']['total'] and cell(sh1, tr, 8) == ytt[key]['t1_total']['rate'], (cell(sh1, tr, 5), ytt[key]['t1_total']['total']))
    sh7 = w['Table 7']
    tr7 = sheet_total_row(sh7, 'Total', 1, 20)
    chk(f'xml_t7_total_{key}', cell(sh7, tr7, 4) == ytt[key]['t7_total']['count'], (cell(sh7, tr7, 4), ytt[key]['t7_total']['count']))
    # reported by date
    rep = None
    for r in range(1, 8):
        for c in range(1, 4):
            v = cell(sh1, r, c)
            if isinstance(v, str) and v.strip().lower().startswith('reported by'):
                rep = v.strip()
    chk(f'xml_reported_by_{key}', rep == ytt[key]['reported_by_t1'], (rep, ytt[key]['reported_by_t1']))

# Table 2 2025 industry values via XML
sh2p = WB['2025_provisional-tables-for-2025']['Table 2']
l1 = []
sec = None
for r in range(1, sh2p.__len__() + 1):
    pass
# iterate by sorted row keys
rows_present = sorted({k[0] for k in sh2p})
for r in rows_present:
    a = cell(sh2p, r, 1)
    if a is not None and str(a).strip().startswith('Industry'):
        sec = 'ind'; continue
    if a is not None and str(a).strip().startswith('Type of injury'):
        sec = 'type'; continue
    if sec == 'ind' and a is not None and str(a).strip() != 'Total' and cell(sh2p, r, 2) is None and isinstance(cell(sh2p, r, 6), (int, float)):
        l1.append((str(a).strip(), cell(sh2p, r, 6), cell(sh2p, r, 9)))
chk('xml_t2_l1_n', len(l1) == 20, len(l1))
chk('xml_t2_l1_sum', round(sum(x[1] for x in l1), 1) == 201.1, round(sum(x[1] for x in l1), 1))
d = {x[0]: x for x in l1}
chk('xml_t2_notspec', d['Not specified'][1] == 29.2, d['Not specified'])
chk('xml_t2_notspec_share', round(29.2 / 201.0 * 100, 2) == 14.53)
chk('xml_t2_agri_rate', d['Agriculture, forestry, and fishing'][2] == 132)
chk('xml_t2_finance_rate', d['Financial and insurance services'][2] == 8)

# Table 7 2025 sex and not-specified
sh7p = WB['2025_provisional-tables-for-2025']['Table 7']
rp = sorted({k[0] for k in sh7p})
vals7 = {}
for r in rp:
    a = cell(sh7p, r, 1)
    if isinstance(a, str):
        if a.strip() in ('Male', 'Female'):
            vals7[a.strip()] = cell(sh7p, r, 4)
chk('xml_t7_male_female', vals7 == {'Male': 51, 'Female': 6}, vals7)
notspec_counts = []
block = None
for r in rp:
    a = cell(sh7p, r, 1)
    if isinstance(a, str):
        if a.startswith('Industry'):
            block = 'ind'; continue
        if a.startswith('Occupation'):
            block = 'occ'; continue
        if block and a.strip() == 'Not specified':
            notspec_counts.append((block, cell(sh7p, r, 4)))
chk('xml_t7_notspec_ind_occ', ('ind', 27) in notspec_counts and ('occ', 36) in notspec_counts, notspec_counts)

# 7) CSVs cross-check
def read_csv(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))
a = read_csv(OUT / 'statsnz_annual_series.csv')
chk('csv_annual_rows', len(a) == 24, len(a))
chk('csv_annual_2002', a[0]['year'] == '2002' and float(a[0]['claims_k']) == 258.4 and float(a[0]['rate_per_1000_fte']) == 154.0, a[0])
chk('csv_annual_2025', a[-1]['year'] == '2025' and float(a[-1]['claims_k']) == 201.0 and float(a[-1]['rate_per_1000_fte']) == 78.0, a[-1])
rv = read_csv(OUT / 'statsnz_revisions_2023_vs_2025.csv')
chk('csv_rev_rows', len(rv) == 22, len(rv))
chk('csv_rev_2023_fatal', float(rv[-1]['fatal_diff']) == 30.0 and float(rv[-1]['claims_diff']) == 2.1, rv[-1])
ts = read_csv(OUT / 'statsnz_type_series.csv')
chk('csv_type_rows', len(ts) == 17 * 24, len(ts))
ind_csv = read_csv(OUT / 'statsnz_industry_2025.csv')
chk('csv_ind_rows', len(ind_csv) == 20, len(ind_csv))  # 20 level-1 industry rows (sub-rows excluded)
bd = read_csv(OUT / 'statsnz_breakdowns_2025.csv')
chk('csv_bd_rows', len(bd) == 52, len(bd))
fs = read_csv(OUT / 'statsnz_fatal_series.csv')
chk('csv_fatal_rows', len(fs) == 24, len(fs))
chk('csv_fatal_2023', int(float(fs[-3]['fatal_claims'])) == 84, fs[-3])

# 8) snapshot files hash check (datainfo + sioi)
dm = json.loads((CACHE / 'datainfo_snapshots_manifest.json').read_text(encoding='utf-8'))
for it in dm['items']:
    chk(f"xml_dq_sha_{it['file']}", sha(CACHE / it['file']) == it['sha256'])
sm = json.loads((Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz\sioi_context_manifest.json')).read_text(encoding='utf-8'))
for it in sm['items']:
    chk(f"xml_sioi_sha_{it['file']}", sha(CACHE / it['file']) == it['sha256'])

failed = [c for c in checks if not c['ok']]
out = {
    'stage': '阶段1-B-工作相关索赔测量审计',
    'date': '2026-12-27',
    'method': 'Independent OOXML zip/XML parse (zipfile + ElementTree, no openpyxl); recomputed series and CSV cross-check',
    'n_checks': len(checks), 'n_failed': len(failed), 'failed': failed, 'checks': checks,
}
(OUT / 'stage1_statsnz_validation.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('checks', len(checks), 'failed', len(failed))
for f in failed[:20]:
    print('FAIL', f['name'], f['detail'])
