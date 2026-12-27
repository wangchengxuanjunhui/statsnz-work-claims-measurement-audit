# -*- coding: utf-8 -*-
"""Extract readable text from frozen release pages for fact verification."""
import sys, re, html, json
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path

CACHE = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache")

def unwrap(t):
    s = t.replace('\\/', '/').replace('\\"', '"').replace('\\n', '\n')
    s = html.unescape(html.unescape(s))
    return s

def text_of(name):
    raw = (CACHE / name).read_text(encoding="utf-8", errors="ignore")
    s = unwrap(raw)
    s = re.sub(r"<script.*?</script>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<style.*?</style>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s

for name in ["page_2025_release.html", "page_2023_release_archive.html", "page_2024_release_withdrawn.html", "page_sioi_2025_release.html"]:
    t = text_of(name)
    print("=" * 20, name, len(t))
    for kw in ["A total of", "201,000", "78 claims", "91 percent", "key facts", "226,600", "removed the Excel", "undercounted", "provisional statistics"]:
        idx = t.lower().find(kw.lower())
        if idx >= 0:
            print(f"  [{kw}] ...{t[max(0,idx-120):idx+260]}...")
    print()
