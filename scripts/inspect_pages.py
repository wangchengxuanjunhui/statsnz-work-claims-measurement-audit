# -*- coding: utf-8 -*-
import re
from pathlib import Path
CACHE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache')
for name in ['page_2025_release.html', 'page_2024_release_withdrawn.html', 'page_2023_release_archive.html']:
    t = (CACHE / name).read_text(encoding='utf-8', errors='ignore')
    print('==', name, len(t))
    # show all hrefs containing info or definition or data
    hrefs = re.findall(r'href="([^"]+)"', t)
    interesting = [h for h in hrefs if any(k in h.lower() for k in ['info', 'define', 'data', 'method', 'release', 'download'])]
    seen = set()
    for h in interesting:
        if h in seen: continue
        seen.add(h)
        print('  ', h[:200])
    # text around 'removed'
    for m in re.finditer(r'removed', t, re.I):
        s = max(0, m.start()-200); e = min(len(t), m.end()+400)
        txt = re.sub(r'<[^>]+>', ' ', t[s:e])
        txt = re.sub(r'\s+', ' ', txt)
        print('  REMOVED:', txt[:500])
        break
    for m in re.finditer(r'Datainfo', t, re.I):
        s = max(0, m.start()-300); e = min(len(t), m.end()+300)
        txt = re.sub(r'<[^>]+>', ' ', t[s:e]); txt = re.sub(r'\s+', ' ', txt)
        print('  DATAINFO:', txt[:500])
        break
