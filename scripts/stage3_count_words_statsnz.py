# -*- coding: utf-8 -*-
"""Conservative word count for the SHAW manuscript (all text, abstract, tables,
figure legends and references; 5,000-word limit)."""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
P = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-工作相关索赔测量审计\Manuscript_en_v2_SHAW.md")
text = P.read_text(encoding="utf-8")


def clean(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"[*_`#]", " ", s)
    s = s.replace("|", " ")
    s = s.replace("\u2013", "-").replace("\u2014", " ").replace("\u2212", "-")
    return s


lines = [l for l in text.splitlines() if not re.match(r"^\s*#+\s", l)]
all_words = re.findall(r"[A-Za-z0-9µ≥≤±%().,:;/'\"~+<>=?\[\]-]+", clean("\n".join(lines)))
all_words = [w for w in all_words if re.search(r"[A-Za-z0-9]", w)]


def section(start, end=None):
    a = text.split(start)[1]
    if end:
        a = a.split(end)[0]
    return clean(a)


abstract = section("## Abstract", "## Introduction")
body = section("## Introduction", "## References")
refs = section("## References", "## Tables")
tables = section("## Tables", "## Figure captions")
captions = section("## Figure captions")
for name, s in [("abstract", abstract), ("body_intro_to_decl", body), ("references", refs),
                ("tables", tables), ("captions", captions), ("ALL", "\n".join(lines))]:
    toks = re.findall(r"[A-Za-z0-9µ≥≤±%().,:;/'\"~+<>=?\[\]-]+", s)
    n = len([t for t in toks if re.search(r"[A-Za-z0-9]", t)])
    print(f"{name}: {n}")

# citation first-appearance order
body_pre = text.split("## References")[0]
order = []
for m in re.finditer(r"\[([0-9,\-\s]+)\]", body_pre):
    for part in m.group(1).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-")
            nums = list(range(int(a), int(b) + 1))
        elif part.isdigit():
            nums = [int(part)]
        else:
            nums = []
        for n in nums:
            if n not in order:
                order.append(n)
print("citation_order:", order)
print("refs_defined:", re.findall(r"^(\d+)\.\s", refs, flags=re.M))
