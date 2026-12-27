# -*- coding: utf-8 -*-
import re, html, json
from pathlib import Path
CACHE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache')
for name in ['page_2025_release.html', 'page_2024_release_withdrawn.html', 'page_2023_release_archive.html']:
    t = (CACHE / name).read_text(encoding='utf-8', errors='ignore')
    print('=' * 20, name)
    for kw in ['201,000', '212,500', '228,700', 'removed', 'because of errors', '23 September 2026', '78 per', 'rate of 78', '20 June 2026', '28 July 2026']:
        idx = t.find(kw)
        print(f'  kw {kw!r}: idx={idx}')
        if idx >= 0:
            seg = t[max(0, idx - 200): idx + 400]
            seg = seg.replace('\\n', ' ').replace('\\"', '"')
            seg = re.sub(r'\\u003c[^\\]*?\\u003e', ' ', seg)
            print('     ', seg[:600])
