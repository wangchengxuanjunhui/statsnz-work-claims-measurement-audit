# -*- coding: utf-8 -*-
import re, html
p = r'C:/Users/ThinkBook/Desktop/MyAIWork/论文流水线/阶段1-B-工作相关索赔测量审计/_cache/ijomeh_home.html'
t = open(p, encoding='utf-8', errors='ignore').read()
hrefs = sorted(set(re.findall(r'href="([^"]+)"', t)))
for h in hrefs:
    if any(k in h.lower() for k in ['about', 'author', 'instruct', 'scope', 'aim', 'submission', 'journal']):
        print(h[:200])
print('title', re.findall(r'<title>([^<]+)</title>', t)[:2])
for kw in ['Aims', 'Scope', 'occupational', 'ISSN', '1232-1087']:
    i = t.find(kw)
    print('---', kw, i)
    if i >= 0:
        seg = re.sub(r'<[^>]+>', ' ', html.unescape(t[max(0, i-200):i+600]))
        print(re.sub(r'\s+', ' ', seg)[:600])
