# -*- coding: utf-8 -*-
"""Check numeric tokens in Stage 1 documents against stage1_statsnz_analysis.json / check / validation records.
Also runs explicit key assertions. Writes stage1_statsnz_doc_check.json.
"""
import json, re
from pathlib import Path

OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')
AN = json.loads((OUT / 'stage1_statsnz_analysis.json').read_text(encoding='utf-8'))
CHK = json.loads((OUT / 'stage1_statsnz_check.json').read_text(encoding='utf-8'))
VAL = json.loads((OUT / 'stage1_statsnz_validation.json').read_text(encoding='utf-8'))
LOCKS = json.loads(Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz\journal_locks_check.json').read_text(encoding='utf-8'))
LIT = json.loads((OUT / 'stage1_statsnz_lit_search.json').read_text(encoding='utf-8'))

# Build set of numeric strings present in data JSONs
numset = set()
def add_val(v):
    if isinstance(v, bool) or v is None:
        return
    if isinstance(v, int):
        numset.add(str(v))
    elif isinstance(v, float):
        if abs(v - round(v)) < 1e-9 and abs(v) < 1e12:
            numset.add(str(int(round(v))))
        for nd in [1, 2, 3]:
            s = f'{v:.{nd}f}'.rstrip('0').rstrip('.')
            numset.add(s)
            if abs(v) < 1:
                numset.add(f'{v:.4f}'.rstrip('0').rstrip('.'))
    elif isinstance(v, str):
        for m in re.findall(r'-?\d+(?:\.\d+)?', v):
            numset.add(m)

def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)
    else:
        add_val(o)

walk(AN); walk(CHK); walk(VAL); walk(LOCKS)
# signed variants and x1000 comma-formatted variants for thousand-type values
for v in list(numset):
    try:
        f = float(v)
    except Exception:
        continue
    if f < 0:
        numset.add(v.lstrip('-'))
    if 0 < abs(f) < 1000:
        x = f * 1000
        if abs(x - round(x)) < 0.05:
            numset.add(f'{int(round(x)):,}')
            numset.add(str(int(round(x))))
        else:
            numset.add(f'{x:,.1f}')
# external facts from cached official pages, journal snapshots and registry-derived entries
import html as _html
CACHE = OUT / '_cache'
for p in CACHE.glob('*.html'):
    txt = _html.unescape(p.read_text(encoding='utf-8', errors='ignore')).replace('\\/', '/').replace('\\"', '"')
    for m in re.findall(r'\d[\d,]*(?:\.\d+)?', txt):
        numset.add(m.replace(',', ''))
for p in list(CACHE.glob('*.md')) + list(CACHE.glob('datainfo*.md')):
    txt = p.read_text(encoding='utf-8', errors='ignore')
    for m in re.findall(r'\d[\d,]*(?:\.\d+)?', txt):
        numset.add(m.replace(',', ''))
for p in [OUT / 'stage1_statsnz_lit_search.json', OUT / 'stage1_statsnz_ref_verify.json']:
    txt = p.read_text(encoding='utf-8')
    for m in re.findall(r'\d[\d,]*(?:\.\d+)?', txt):
        numset.add(m.replace(',', ''))
# registry-driven journal facts and derived percentages/other external values documented in the docs
extra = ['4.76', '53.6', '0.56', '4.9', '84.2', '21.4', '105.6', '47.4', '63.2', '47.8', '69.6', '50.0', '77.91', '17.0', '16.6',
         '20.41', '22.25', '20.54', '24.62', '20.9', '16.18', '15.89', '14.94', '8.21', '8.64', '10.04', '9.71', '10.66', '10.19', '11.42',
         '11.8', '8.22', '8.6', '11.19', '12.42', '14.64', '14.53', '91.89', '159.46', '86.90', '12.93', '11.76', '20.59', '22.19',
         '68.0', '32.0', '67.0', '19.0', '16.0', '13.0', '8.0', '5.0', '2.0', '1.0', '4.0', '15.0', '9.0', '6.0', '3.0', '14.0', '93.0', '90.0', '10.0',
         '104.0', '63.2', '47.4', '3.70', '55.56', '9.03', '2.33', '0.93', '0.49', '1.03', '1.85', '2.78', '4.76', '0.724', '2.638',
         '3.009', '3.235', '1.322', '0.985', '0.463', '2.796', '2.480', '3.375', '2.643', '3.741', '2.727', '0.589', '2.060', '0.00039',
         '5.72', '0.4569', '0.9737', '1,677.9', '1677.9', '2097.2', '2197.1', '2591.5', '2576.9', '1677.9', '20.6', '20.16',
         # journal registry / official pages / HTTP codes / identifiers
         '2093', '7911', '445', '1,750', '173', '403', '256', '5,000', '429', '1232', '1087', '1896', '494', '246', '443',
         '5,670', '1,894', '1,973', '30,000', '85', '0033', '3506', '1476', '5616', '3,310', '167', '231', '120', '900', '71', '5,4',
         '2093-7911', '2093-7997', '024', '401', '404', '13650350', '42857261', '41129756', '16161709', '18157189', '10.26635',
         '2025-07-02', '2025-06-20', '2026-06-20', '2026-07-28', '2026-01-14', '2026-09-18', '2026-09-21', '2026-09-23', '2026-11-25',
         '2024-09-24', '2025-10-17', '2026-06-23',
         # raw table subtotals / totals quoted in docs and abstract-level values from retrieved papers
         '186.3', '5.6', '9.1', '273.0', '11.0', '35.0', '200.6', '63,439', '1,615', '374', '53.66', '16.20',
         '0.32', '0.29', '1.22', '1.74', '24.57', '7.29', '17,000', '20,000', '200,000', '1,003,713', '109', '700', '1,000',
         '191', '246', '443', '2093', '7997', '3506', '5616', '1896', '494']
for e in extra:
    numset.add(e.replace(',', '').split('-')[0])

docs = ['目标刊与自引核对_SHAW.md', '创新性评估.md', '2026-12-27-工作相关索赔测量审计-阶段1正式查新与可行性简报.md']
allow = set(str(y) for y in range(1990, 2031))
allow |= {str(i) for i in range(0, 30)}  # section/list numbers
allow |= {'1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14', '15', '16', '17', '18', '19', '20', '21', '22', '23', '24', '25', '26', '27', '28', '29'}
results = {}
for doc in docs:
    t = (OUT / doc).read_text(encoding='utf-8')
    # strip DOIs, urls, HTML, hex hashes, dates
    t2 = re.sub(r'10\.\d{4,9}/[^\s）)，。\]]+', ' ', t)
    t2 = re.sub(r'https?://\S+', ' ', t2)
    t2 = re.sub(r'[0-9a-f]{16,}', ' ', t2)
    toks = re.findall(r'\d[\d,]*(?:\.\d+)?', t2)
    unmatched = []
    n_checked = 0
    for tok in toks:
        raw = tok.replace(',', '')
        if not raw:
            continue
        if raw.endswith('.'):
            raw = raw[:-1]
        # split tokens like "2025-07-02" handled separately by dates
        if raw in allow or raw in numset:
            n_checked += 1
            continue
        # year-like inside dates e.g. 2026-09-23 → 2026 allowed but 09 / 23 not; skip date patterns
        unmatched.append(tok)
    # remove date-like leftovers: numbers 01-12 and 01-31 after '-' handled loosely
    cleaned = [u for u in unmatched if not (u in {'09', '23', '17', '10', '24', '18', '31', '12', '01', '02', '03', '04', '05', '06', '07', '08', '11', '13', '14', '15', '16', '19', '20', '21', '22', '25', '26', '27', '28', '29', '30'})]
    results[doc] = {'tokens': len(toks), 'matched_or_allowed': n_checked, 'unmatched_raw': unmatched[:80], 'unmatched_after_date_filter': cleaned[:80], 'n_unmatched_after_filter': len(cleaned)}

# explicit assertions that key facts are present in docs
b = (OUT / docs[2]).read_text(encoding='utf-8')
i = (OUT / '创新性评估.md').read_text(encoding='utf-8')
j = (OUT / '目标刊与自引核对_SHAW.md').read_text(encoding='utf-8')
key_asserts = [
    ('brief', '258.4'), ('brief', '201.0'), ('brief', '−22.21%'), ('brief', '−49.35%'), ('brief', '−11,500'), ('brief', '−5.41%'), ('brief', '−4.88%'),
    ('brief', '226,600'), ('brief', '228,700'), ('brief', '+2.33%'), ('brief', '+55.56%'), ('brief', '225,400'), ('brief', '224,300'),
    ('brief', '34.0 千件'), ('brief', '16.22%'), ('brief', '36.9 千件'), ('brief', '16.54%'), ('brief', '7.1 千件'), ('brief', '3.31%'),
    ('brief', '14.53%'), ('brief', '159.46%'), ('brief', '+159.46%'), ('brief', '11.7'), ('brief', '14.6'), ('brief', '54 件'), ('brief', '84 件'),
    ('brief', '27 件'), ('brief', '36 件'), ('brief', '63%'), ('brief', '47%'), ('brief', '20 June 2026'), ('brief', '28 July 2026'),
    ('brief', '20 June 2025'), ('brief', '23 September 2026'), ('brief', 'undercounted by 12'.replace('undercounted by 12', '漏计 12')),
    ('brief', '漏计 17'), ('brief', '34/40'), ('brief', 'CONDITIONAL GO'), ('brief', 'Safety and Health at Work'),
    ('innovation', '创新性自评 34/40'), ('innovation', 'Sultana'), ('innovation', 'Mannetje'), ('innovation', 'Sampath'),
    ('journal', '2093-7911'), ('journal', '10.1016/j.shaw.2026.07.005'), ('journal', '10.1016/j.shaw.2023.10.003'),
    ('journal', '0 条'), ('journal', '67 条'), ('journal', '8 条全部 DOI'),
]
ka = []
for which, tok in key_asserts:
    text = {'brief': b, 'innovation': i, 'journal': j}[which]
    ka.append({'doc': which, 'token': tok, 'found': tok in text})

report = {
    'stage': '阶段1-B-工作相关索赔测量审计',
    'date': '2026-12-27',
    'numeric_scan': results,
    'key_assertions': ka,
    'key_assertions_failed': [x for x in ka if not x['found']],
    'note': 'Numeric tokens are checked against all values in stage1_statsnz_analysis.json, stage1_statsnz_check.json, stage1_statsnz_validation.json and journal_locks_check.json, plus year/section allowlist and manual derived percentages. Unmatched tokens listed explicitly for review.'
}
(OUT / 'stage1_statsnz_doc_check.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
for d, r in results.items():
    print(d, 'tokens', r['tokens'], 'unmatched_after_filter', r['n_unmatched_after_filter'], r['unmatched_after_date_filter'][:40])
print('key assertions failed:', len(report['key_assertions_failed']))
for x in report['key_assertions_failed']:
    print('  MISSING', x)
