# -*- coding: utf-8 -*-
import re, html
from pathlib import Path
CACHE = Path(r'C:/Users/ThinkBook/Desktop/MyAIWork/论文流水线/阶段1-B-工作相关索赔测量审计/_cache')
for name in ['page_2025_release.html', 'page_2024_release_withdrawn.html', 'page_2023_release_archive.html']:
    t = (CACHE / name).read_text(encoding='utf-8', errors='ignore')
    title = re.findall(r'<title>([^<]*)</title>', t)
    print('==', name, 'title:', title[:1])
    for kw in ['PublicationDate', 'DateString', 'Published', '2025-10-17', '17 October 2025', '2026-09-23', '23 September 2026', '24 September 2024']:
        i = t.find(kw)
        if i >= 0:
            print('  ', kw, '->', re.sub(r'\s+', ' ', t[max(0, i-120):i+160])[:280])
    # emails in page
    for m in set(re.findall(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', t)):
        print('  email:', m)
