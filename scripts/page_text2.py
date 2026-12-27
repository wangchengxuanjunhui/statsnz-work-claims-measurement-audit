# -*- coding: utf-8 -*-
import re, html, json
from pathlib import Path
CACHE = Path(r'C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache')

def extract_fragments(t):
    # unescape twice to reveal embedded html fragments in JSON strings
    s = t.replace('\\/', '/').replace('\\"', '"').replace('\\n', '\n')
    s = html.unescape(s)
    # collect text of p/h/li/strong tags
    frags = []
    for m in re.finditer(r'<(p|h1|h2|h3|h4|li|td|th)[^>]*>([\s\S]*?)</\1>', s):
        txt = re.sub(r'<[^>]+>', ' ', m.group(2))
        txt = html.unescape(txt)
        txt = re.sub(r'\s+', ' ', txt).strip()
        if txt and len(txt) > 15:
            frags.append(txt)
    # dedupe preserve order
    seen = set(); out = []
    for f in frags:
        if f in seen: continue
        seen.add(f); out.append(f)
    return out

for name in ['page_2025_release.html', 'page_2024_release_withdrawn.html', 'page_2023_release_archive.html']:
    t = (CACHE / name).read_text(encoding='utf-8', errors='ignore')
    frags = extract_fragments(t)
    print('=' * 20, name, len(frags))
    for f in frags[:35]:
        print('  -', f[:500])
