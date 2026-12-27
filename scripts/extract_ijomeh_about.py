# -*- coding: utf-8 -*-
import re, html
from pathlib import Path
CACHE = Path(r'C:/Users/ThinkBook/Desktop/MyAIWork/论文流水线/阶段1-B-工作相关索赔测量审计/_cache')
t = (CACHE / 'ijomeh_about.html').read_text(encoding='utf-8', errors='ignore')
t2 = re.sub(r'<script[\s\S]*?</script>', ' ', t)
t2 = re.sub(r'<style[\s\S]*?</style>', ' ', t2)
t2 = re.sub(r'<[^>]+>', '\n', t2)
t2 = html.unescape(t2)
lines = [re.sub(r'\s+', ' ', l).strip() for l in t2.splitlines()]
lines = [l for l in lines if len(l) > 20]
seen = []
for l in lines:
    if l not in seen:
        seen.append(l)
for l in seen[:40]:
    print('-', l[:500])
print('=====INSTRUCTIONS=====')
t = (CACHE / 'ijomeh_instructions.html').read_text(encoding='utf-8', errors='ignore')
t2 = re.sub(r'<script[\s\S]*?</script>', ' ', t)
t2 = re.sub(r'<style[\s\S]*?</style>', ' ', t2)
t2 = re.sub(r'<[^>]+>', '\n', t2)
t2 = html.unescape(t2)
lines = [re.sub(r'\s+', ' ', l).strip() for l in t2.splitlines()]
lines = [l for l in lines if len(l) > 20]
for l in lines[:40]:
    print('-', l[:400])
