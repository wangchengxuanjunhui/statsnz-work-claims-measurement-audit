# -*- coding: utf-8 -*-
import re, json, html
from pathlib import Path
CACHE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache')
for name in ['page_2025_release.html', 'page_2024_release_withdrawn.html', 'page_2023_release_archive.html']:
    t = (CACHE / name).read_text(encoding='utf-8', errors='ignore')
    # strip scripts/styles
    t2 = re.sub(r'<script[\s\S]*?</script>', ' ', t)
    t2 = re.sub(r'<style[\s\S]*?</style>', ' ', t2)
    t2 = re.sub(r'<[^>]+>', '\n', t2)
    t2 = html.unescape(t2)
    lines = [re.sub(r'\s+', ' ', l).strip() for l in t2.splitlines()]
    lines = [l for l in lines if l and len(l) > 2]
    print('=' * 20, name, len(lines))
    # print lines containing key phrases
    keys = ['201,000', '212,500', '228,700', 'removed', 'because of errors', '78', '82', '88', '23 September 2026', '20 June', '28 July', 'provisional', 'corrected', '11,500', '5.4', 'incidence']
    shown = 0
    for l in lines:
        if any(k.lower() in l.lower() for k in keys) and shown < 40:
            print('  ', l[:300])
            shown += 1
