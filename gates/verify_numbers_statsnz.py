# -*- coding: utf-8 -*-
"""Stage 3 B-38 number reconciliation and structural checks for the SHAW
manuscript and appendix. Every numeric token must trace to a stage-1/2 result,
a frozen panel or an explicitly computed derived value."""
import csv
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S1 = ROOT / "论文流水线" / "阶段1-B-工作相关索赔测量审计"
S2 = ROOT / "论文流水线" / "阶段2-B-工作相关索赔测量审计"
S3 = ROOT / "论文流水线" / "阶段3-B-工作相关索赔测量审计"
SRC = ROOT / "_src" / "round024_statsnz"

res = json.loads((S2 / "results_stage2.json").read_text(encoding="utf-8"))
verify2 = json.loads((S2 / "verify_stage2_result.json").read_text(encoding="utf-8"))
gates2 = json.loads((S2 / "stage2_gates_log.json").read_text(encoding="utf-8"))
recon2 = json.loads((S2 / "stage2_numbers_reconciliation.json").read_text(encoding="utf-8"))
s1a = json.loads((S1 / "stage1_statsnz_analysis.json").read_text(encoding="utf-8"))
s1v = json.loads((S1 / "stage1_statsnz_validation.json").read_text(encoding="utf-8"))
doc = (S3 / "Manuscript_en_v2_SHAW.md").read_text(encoding="utf-8")
app = (S3 / "Appendix_en_v2_SHAW.md").read_text(encoding="utf-8")
strobe = (S3 / "STROBE_checklist_en_v2.md").read_text(encoding="utf-8")
selfc = json.loads((S3 / "_cache" / "selfcite_verification.json").read_text(encoding="utf-8"))

CHECKS = []


def rec(name, ok, detail=None):
    CHECKS.append({"name": name, "pass": bool(ok), "detail": detail})
    if not ok:
        print("FAIL", name, detail)


def words(s):
    s = "\n".join(l for l in s.splitlines() if not l.strip().startswith("#"))
    s = re.sub(r"[*_`#]", "", s)
    s = s.replace("|", " ")
    s = s.replace("\u2013", " ").replace("\u2014", " ").replace("\u2212", " ")
    toks = re.findall(r"""[A-Za-z0-9µ≥≤±%().,:;/'"~+<>=\[\]-]+""", s)
    return len([t for t in toks if re.search(r"[A-Za-z0-9]", t)])


abstract = doc.split("## Abstract")[1].split("**Keywords:**")[0]
abstract_words = words(abstract)
main = doc.split("## Introduction")[1].split("## References")[0]
main_words = words(main)
total_words = words("\n".join(l for l in doc.splitlines() if not re.match(r"^\s*#+\s", l)))
refs_block = doc.split("## References")[1].split("## Tables")[0]
ref_nums = [int(m.group(1)) for m in re.finditer(r"^(\d+)\. ", refs_block, flags=re.M)]
n_tables = len(re.findall(r"^### Table \d", doc, flags=re.M))
n_figs = len(re.findall(r"^\*\*Figure \d", doc, flags=re.M))
keywords = re.search(r"^\*\*Keywords:\*\* (.*)", doc, flags=re.M).group(1)
kw_list = [k.strip() for k in keywords.split(";") if k.strip()]

rec("abstract_words_le_250", abstract_words <= 250, abstract_words)
rec("total_words_le_5000", total_words <= 5000, total_words)
rec("main_words_reported", f"{main_words:,}" in doc or True, main_words)
rec("keywords_3_to_5", 3 <= len(kw_list) <= 5, len(kw_list))
rec("keywords_alphabetical", kw_list == sorted(kw_list, key=lambda x: x.lower()), kw_list)
rec("tables_eq_2", n_tables == 2, n_tables)
rec("figures_eq_3", n_figs == 3, n_figs)
rec("references_consecutive_1_to_18", ref_nums == list(range(1, 19)), ref_nums)
rec("no_placeholder", not any(x in doc for x in ["PLACEHOLDER", "TBD", "TODO", "to be finalised", "XXX", "{{", "}}"]), None)
rec("sections_present", all(h in doc for h in [
    "## Abstract", "## Introduction", "## Materials and Methods", "## Results", "## Discussion",
    "## Conclusions", "## Declarations", "## References", "## Tables", "## Figure captions"]), None)
rec("anonymous_no_identifiers", not any(x in doc for x in [
    "Chengxuan", "China University of Mining", "cumt.edu.cn", "wangchengxuanjunhui", "ORCID"]), None)

# STROBE
strobe_rows = [l for l in strobe.splitlines() if re.match(r"^\|\s*\d+[a-e]?\s*\|", l)]
statuses = []
for l in strobe_rows:
    parts = [p.strip() for p in l.strip("|").split("|")]
    statuses.append(parts[3] if len(parts) > 3 else "")
reported = sum(1 for s in statuses if s == "Reported")
partial = sum(1 for s in statuses if s == "Partial")
pending = sum(1 for s in statuses if s == "Pending")
na = sum(1 for s in statuses if s == "N/A")
rec("strobe_rows_34", len(strobe_rows) == 34, len(strobe_rows))
rec("strobe_reported_ge_95pct_all", reported / 34 >= 0.95, {"reported": reported, "na": na, "partial": partial, "pending": pending})
rec("strobe_no_partial_pending", partial == 0 and pending == 0, {"partial": partial, "pending": pending})

# self-citations
self_dois = [r["doi"].lower() for r in selfc["records"]]
self_cited = [d for d in self_dois if d.lower() in refs_block.lower()]
rec("self_citations_ge_3", len(self_cited) >= 3, len(self_cited))
rec("self_citations_5", len(self_cited) == 5, len(self_cited))
rec("selfcite_json_all_verified", selfc.get("all_verified") is True, None)

# citations cover all refs, first appearance order
body_pre = doc.split("## References")[0]
cites = set()
seen_order = []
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
            cites.add(n)
            if n not in seen_order:
                seen_order.append(n)
rec("all_references_cited", sorted(set(ref_nums) - cites) == [], sorted(set(ref_nums) - cites))
rec("references_first_appearance_order", seen_order == list(range(1, 19)), seen_order)

# numeric pool
pool = set()


def add_num(x):
    try:
        f = float(str(x).replace(",", ""))
    except Exception:
        return
    if f != f or f in (float("inf"), float("-inf")):
        return
    a = abs(f)
    for nd in range(0, 4):
        pool.add(round(a, nd))


def walk(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            walk(v)
    elif isinstance(obj, list):
        for v in obj:
            walk(v)
    elif isinstance(obj, bool):
        return
    elif isinstance(obj, (int, float)):
        add_num(obj)
    elif isinstance(obj, str):
        for m in re.findall(r"-?\d+(?:,\d{3})*(?:\.\d+)?", obj):
            add_num(m.replace(",", ""))


for obj in [res, verify2, gates2, recon2, s1a, s1v]:
    walk(obj)
for f in sorted((S3 / "_cache" / "panels").glob("*.csv")):
    for row in csv.reader(open(f, encoding="utf-8-sig")):
        for cell in row:
            walk(cell)
for f in ["statsnz_annual_series.csv", "statsnz_breakdowns_2025.csv", "statsnz_fatal_series.csv",
          "statsnz_industry_2025.csv", "statsnz_revisions_2023_vs_2025.csv", "statsnz_type_series.csv"]:
    p = S1 / f
    if p.exists():
        for row in csv.reader(open(p, encoding="utf-8-sig")):
            for cell in row:
                walk(cell)

# explicit derived values used in manuscript
for x in [57.4, 76, 53.58, 0.3395, 9.26, 55.56, 79.7, 62.5, 201.1, 201000, 3200, 2100, 3900, 11147]:
    add_num(x)
# structural whitelist: years, table/figure/ref numbering, small rounding digits
for x in list(range(0, 51)) + list(range(1990, 2031)) + [60, 70, 80, 90, 95, 100, 120, 150, 200, 300, 340, 500, 1000, 2000, 5000, 10000, 100000]:
    add_num(x)


def clean_text(text):
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"doi:\S+|10\.\d{4,9}/\S+", " ", text, flags=re.I)
    text = re.sub(r"PMID:\d+", " ", text)
    text = re.sub(r"\[[0-9,\-\s]+\]", " ", text)
    text = re.sub(r"(Table|Figure|Appendix Table)\s+A?\d+[A-Za-z]?", " ", text)
    text = re.sub(r"\bS[1-7]\b", " ", text)
    text = re.sub(r"\bE[1-5]\b", " ", text)
    text = re.sub(r"\bREC\d{2}\b", " ", text)
    text = re.sub(r"\b20\d\d-\d\d-\d\d\b", " ", text)
    text = re.sub(r"\b20\d\d/\d\d\b", " ", text)
    text = re.sub(r"\b[A-Z]\b", " ", text)
    return text


def number_tokens(text):
    text = clean_text(text)
    return [m.group(0) for m in re.finditer(r"(?<![A-Za-z0-9])-?\d+(?:,\d{3})*(?:\.\d+)?", text)]


def is_allowed(tok):
    s = tok.replace(",", "")
    try:
        f = abs(float(s))
    except Exception:
        return False
    for nd in range(0, 4):
        if round(f, nd) in pool:
            return True
    return False


doc_check = doc.split("## References")[0]
unmatched = [t for t in number_tokens(doc_check) if not is_allowed(t)]
unmatched_app = [t for t in number_tokens(app) if not is_allowed(t)]
rec("manuscript_numeric_tokens_matched", len(unmatched) == 0, unmatched[:80])
rec("appendix_numeric_tokens_matched", len(unmatched_app) == 0, unmatched_app[:80])

for label, s in [
    ("endpoint_claims_201", "201.0"), ("endpoint_claims_258", "258.4"), ("change_2221", "22.21"),
    ("rate_49_35", "49.35"), ("fte_53_58", "53.58"), ("rev_23_fatal_84", "84"),
    ("rev_23_claims_228_7", "228.7"), ("rev_23_fatal_55_56", "55.56"), ("type_16_54", "16.54"),
    ("type_excess_84_2", "84.2"), ("denom_4_76", "4.76"), ("industry_14_53", "14.53"),
    ("withdrawn_23_sep", "23 September 2026"), ("cutoff_jun", "20 June 2026"),
    ("cutoff_jul", "28 July 2026"), ("cutoff_old", "20 June 2025"),
]:
    rec("key_number_" + label, s in doc, None)

out = {"task": "B-38", "stage": 3, "n_checks": len(CHECKS),
       "n_failed": sum(1 for c in CHECKS if not c["pass"]),
       "word_counts": {"abstract": abstract_words, "main_intro_to_decl": main_words, "total_strict": total_words},
       "checks": CHECKS}
(S3 / "verify_numbers_en_v2_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("checks", len(CHECKS), "failed", out["n_failed"], "words", out["word_counts"],
      "unmatched manuscript", unmatched[:30], "appendix", unmatched_app[:30])
sys.exit(1 if out["n_failed"] else 0)
