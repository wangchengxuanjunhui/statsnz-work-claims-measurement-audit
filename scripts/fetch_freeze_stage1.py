# -*- coding: utf-8 -*-
"""Fetch and freeze Stats NZ work-related claims release pages, DataInfo+ page and workbooks for Stage 1.
Writes raw copies to 阶段1-B-工作相关索赔测量审计/_cache/ and records bytes + SHA-256 in stage1_statsnz_cache_manifest.json.
Read-only network fetch; no shared ledger/lock/board files touched.
"""
import json, hashlib, re, time
from pathlib import Path
import requests

BASE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_statsnz')
OUT = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计')
CACHE = OUT / '_cache'
CACHE.mkdir(parents=True, exist_ok=True)
R24 = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\_src\round024_radar\_cache_r24\statsnz')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36'}

manifest = {'stage': '阶段1-B-工作相关索赔测量审计', 'fetched_at': time.strftime('%Y-%m-%dT%H:%M:%S'), 'items': []}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def save(name, content, url, note=''):
    p = CACHE / name
    p.write_bytes(content)
    manifest['items'].append({'file': name, 'url': url, 'bytes': len(content), 'sha256': sha(content), 'note': note})
    print('saved', name, len(content), sha(content)[:16])

def get(url, tries=3):
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, headers=H, timeout=60)
            if r.status_code == 200:
                return r.content
            last = f'HTTP {r.status_code}'
        except Exception as e:
            last = repr(e)[:160]
        time.sleep(2)
    print('FAIL', url, last)
    return None

# 1) Release pages
pages = [
    ('page_2025_release.html', 'https://www.stats.govt.nz/information-releases/injury-statistics-work-related-claims-2025/'),
    ('page_2023_release_archive.html', 'https://www.stats.govt.nz/information-releases/injury-statistics-work-related-claims-2023/'),
    ('page_2024_release_withdrawn.html', 'https://www.stats.govt.nz/information-releases/injury-statistics-work-related-claims-2024/'),
]
page_texts = {}
for name, url in pages:
    b = get(url)
    if b is not None:
        save(name, b, url, 'release page')
        page_texts[name] = b.decode('utf-8', 'ignore')
    elif (R24.parent / name).exists():
        b = (R24.parent / name).read_bytes()
        save(name, b, url, 'from radar cache (network failed)')
        page_texts[name] = b.decode('utf-8', 'ignore')

# 2) find DataInfo+ links in 2025/2024 pages
links = set()
for t in page_texts.values():
    for m in re.findall(r'https?://[^"\'\s<>]*datainfo[^"\'\s<>]*', t, re.I):
        links.add(m)
    for m in re.findall(r'href="([^"]*datainfo[^"]*)"', t, re.I):
        links.add(m)
    for m in re.findall(r'https?://[^"\'\s<>]*info-plus[^"\'\s<>]*', t, re.I):
        links.add(m)
print('datainfo links', len(links))
for m in sorted(links)[:20]:
    print('  ', m[:220])

# 3) Workbooks: 2025 release (4) + 2023 release archived (3)
wb_base = 'https://www.stats.govt.nz/assets/Uploads/Injury-statistics-work-related-claims/Injury-statistics-work-related-claims-{rel}/Download-data/injury-statistics-work-related-claims-{rel}-{name}.xlsx'
wbs = [
    ('2025', 'final-tables-for-2023'),
    ('2025', 'final-tables-for-2024'),
    ('2025', 'provisional-tables-for-2025'),
    ('2025', 'trends-tables-for-2002-2025'),
    ('2023', 'final-tables-for-2022'),
    ('2023', 'provisional-tables-for-2023'),
    ('2023', 'trends-tables-for-2002-2023'),
]
wb_info = []
for rel, name in wbs:
    url = wb_base.format(rel=rel, name=name)
    local = R24 / f'{rel}_{name}.xlsx'
    b = get(url)
    src = 'network'
    if b is None and local.exists():
        b = local.read_bytes()
        src = 'radar_cache'
    if b is not None:
        fname = f'workbook_{rel}_{name}.xlsx'
        save(fname, b, url, f'workbook {rel} {name} ({src})')
        same = None
        if local.exists():
            same = sha(local.read_bytes()) == sha(b)
        wb_info.append({'release': rel, 'name': name, 'file': fname, 'bytes': len(b), 'sha256': sha(b), 'source': src, 'matches_radar_cache': same})

manifest['datainfo_links'] = sorted(links)
manifest['workbooks'] = wb_info

# 4) Try DataInfo+ item page candidates derived from typical Stats NZ structure
candidates = []
for l in sorted(links):
    if l not in candidates:
        candidates.append(l)
# add known Stats NZ datainfoplus search page
candidates.append('https://datainfoplus.stats.govt.nz/item/nz.govt.stats/')
for i, url in enumerate(candidates[:12]):
    b = get(url, tries=1)
    if b is not None and len(b) > 1000:
        fname = f'datainfo_{i}.html'
        save(fname, b, url, 'DataInfo+ page candidate')

(BASE / 'stage1_statsnz_cache_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')
print('manifest written', len(manifest['items']))
