# -*- coding: utf-8 -*-
"""Print full key-facts text block from 2025 and 2023 release pages."""
import sys, re, html
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path

CACHE = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache")

def unwrap(t):
    s = t.replace('\\/', '/').replace('\\"', '"').replace('\\n', '\n')
    s = html.unescape(html.unescape(s))
    return s

for name in ["page_2025_release.html", "page_2023_release_archive.html"]:
    raw = (CACHE / name).read_text(encoding="utf-8", errors="ignore")
    s = unwrap(raw)
    idx = s.find("Key facts")
    if idx < 0:
        idx = s.find("key facts")
    print("=" * 30, name, idx)
    chunk = s[idx: idx + 9000]
    chunk = re.sub(r"<[^>]+>", " ", chunk)
    chunk = re.sub(r"\s+", " ", chunk)
    print(chunk[:6000])
    print()
