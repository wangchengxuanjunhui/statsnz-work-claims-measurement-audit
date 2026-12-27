import sys, re, html
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
C = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段1-B-工作相关索赔测量审计\_cache")
def unwrap(t):
    s = t.replace('\\/', '/').replace('\\"', '"').replace('\\n', '\n')
    return html.unescape(html.unescape(s))
raw = (C / "page_2023_release_archive.html").read_text(encoding="utf-8", errors="ignore")
s = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", unwrap(raw)))
for kw in ["39,000", "lowest rate since", "43,200", "54", "226,600", "1,200", "86 claims", "Trades workers"]:
    i = s.find(kw)
    print(kw, "->", i, "|", s[max(0,i-60):i+120] if i>=0 else "")
