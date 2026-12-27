# -*- coding: utf-8 -*-
import html
p = r'C:/Users/ThinkBook/Desktop/MyAIWork/论文流水线/阶段1-B-工作相关索赔测量审计/_cache/page_2025_release.html'
t = open(p, encoding='utf-8', errors='ignore').read()
s = t.replace('\\/', '/').replace('\\"', '"').replace('\\n', '<br>')
s = html.unescape(html.unescape(s))
for kw in ['released in September', '2026 will', 'September 2027']:
    i = s.find(kw)
    print(kw, i)
    if i >= 0:
        print(repr(s[i-150:i+120]))
print('raw find:', t.find('September 2027'))
i = t.find('September 2027')
print(t[i-200:i+100])
