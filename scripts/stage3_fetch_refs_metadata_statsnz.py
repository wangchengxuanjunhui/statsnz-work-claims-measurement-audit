# -*- coding: utf-8 -*-
"""Fetch authoritative reference metadata (Crossref / Europe PMC) for B-38."""
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
S3 = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-工作相关索赔测量审计")
UA = "dsh-statsnz-audit/1.0 (mailto:16263597@cumt.edu.cn)"

DOIS = [
    "10.1016/j.shaw.2026.07.005", "10.1016/j.shaw.2023.10.003", "10.1016/j.shaw.2020.01.004",
    "10.1016/j.shaw.2026.05.002", "10.1016/j.shaw.2022.09.003", "10.5491/shaw.2011.2.1.52",
    "10.5491/shaw.2011.2.2.148", "10.1016/j.shaw.2020.05.003",
    "10.5271/sjweh.882", "10.26635/6965.6878", "10.1177/20552076231176695",
    "10.1186/s12889-023-15487-0", "10.1186/s40621-019-0193-z", "10.1186/1471-2458-9-260",
    "10.1371/journal.pmed.0040296", "10.1136/jech-2024-222808", "10.26635/6965.5821",
]


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


out = {"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "crossref": {}, "europepmc": {}, "errors": {}}
for doi in DOIS:
    try:
        d = get_json("https://api.crossref.org/works/" + doi)
        m = d["message"]
        out["crossref"][doi] = {
            "doi": m.get("DOI"), "title": (m.get("title") or [""])[0],
            "container": (m.get("container-title") or [""])[0],
            "short_container": (m.get("short-container-title") or [""])[0],
            "volume": m.get("volume"), "issue": m.get("issue"), "page": m.get("page"),
            "article_number": m.get("article-number"),
            "published": m.get("published", {}).get("date-parts"),
            "published_print": m.get("published-print", {}).get("date-parts"),
            "published_online": m.get("published-online", {}).get("date-parts"),
            "authors": [{"family": a.get("family"), "given": a.get("given")} for a in m.get("author", [])],
            "type": m.get("type"), "URL": m.get("URL"),
        }
    except Exception as e:
        out["errors"]["crossref:" + doi] = repr(e)
    time.sleep(0.4)

# Europe PMC for the 2007 NZMJ article (PMID 18157189)
try:
    d = get_json("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:18157189%20AND%20SRC:MED&format=json&resultType=core")
    recs = d.get("resultList", {}).get("result", [])
    if recs:
        r = recs[0]
        out["europepmc"]["18157189"] = {
            "id": r.get("id"), "pmid": r.get("pmid"), "doi": r.get("doi"),
            "title": r.get("title"), "journal": (r.get("journalInfo") or {}).get("journal", {}).get("title"),
            "journal_abbr": (r.get("journalInfo") or {}).get("journal", {}).get("medlineAbbreviation"),
            "year": (r.get("journalInfo") or {}).get("yearOfPublication"),
            "volume": (r.get("journalInfo") or {}).get("volume"),
            "issue": (r.get("journalInfo") or {}).get("issue"),
            "pageInfo": r.get("pageInfo"),
            "authorString": r.get("authorString"),
        }
except Exception as e:
    out["errors"]["europepmc:18157189"] = repr(e)

(S3 / "_cache" / "refs_metadata.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
for doi, m in out["crossref"].items():
    print(doi, "|", (m["authors"][0]["family"] if m["authors"] else "?"), m["published"], "|", m["container"], "|", m["volume"], m["issue"], m["page"], m["article_number"], "|", m["title"][:70])
if out["europepmc"]:
    print("EPMC", out["europepmc"]["18157189"])
print("errors", out["errors"])
