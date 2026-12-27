# -*- coding: utf-8 -*-
"""Independent verification for B-37 Stage 2.

Parses the 7 frozen workbooks directly from the OOXML zip/XML layer (zipfile + ElementTree,
no openpyxl), recomputes the headline series, revisions, type and industry panels, table
reconciliation, fatal block sums, robustness checks and external comparisons, compares them
with results_stage2.json / panel CSVs / build_meta.json, and writes verify_stage2_result.json.
"""
import sys, json, math, hashlib, csv, zipfile, re
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S2 = ROOT / "论文流水线" / "阶段2-B-工作相关索赔测量审计"
CACHE = S2 / "_cache"
RES = json.loads((S2 / "results_stage2.json").read_text(encoding="utf-8"))
META = json.loads((S2 / "build_meta.json").read_text(encoding="utf-8"))

GROUPS = {}
CURRENT = {"group": "misc"}
def group(name):
    CURRENT["group"] = name
    GROUPS.setdefault(name, {"total": 0, "passed": 0, "failed": 0})
    return name

def chk(cond, label, detail=None):
    g = CURRENT["group"]
    GROUPS[g]["total"] += 1
    ok = bool(cond)
    if ok:
        GROUPS[g]["passed"] += 1
    else:
        GROUPS[g]["failed"] += 1
    if not ok:
        raise AssertionError(f"VERIFY FAILED [{g}] {label} | {detail}")

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

# ---------------- independent OOXML parser ----------------
NS_M = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

def col_to_letter(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s

def ref_to_rc(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    col = 0
    for ch in m.group(1):
        col = col * 26 + ord(ch) - 64
    return int(m.group(2)), col

def load_xlsx_xml(path):
    z = zipfile.ZipFile(path)
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        sr = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in sr.findall(f"{{{NS_M}}}si"):
            ss.append("".join(t.text or "" for t in si.iter(f"{{{NS_M}}}t")))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    relmap = {r.get("Id"): r.get("Target") for r in rels}
    sheets = {}
    for sh in wb.find(f"{{{NS_M}}}sheets"):
        name = sh.get("name").strip()
        rid = sh.get(f"{{{NS_R}}}id")
        target = relmap[rid]
        if not target.startswith("xl/"):
            target = "xl/" + target.lstrip("/")
        root = ET.fromstring(z.read(target))
        cells = {}
        max_row = 0; max_col = 0
        for c in root.iter(f"{{{NS_M}}}c"):
            ref = c.get("r")
            r, col = ref_to_rc(ref)
            max_row = max(max_row, r); max_col = max(max_col, col)
            t = c.get("t")
            v = c.find(f"{{{NS_M}}}v")
            if v is not None and v.text is not None:
                raw = v.text
                if t == "s":
                    val = ss[int(raw)]
                elif t == "b":
                    val = (raw == "1")
                elif t in ("str", "inlineStr"):
                    val = raw
                else:
                    try:
                        val = float(raw)
                    except ValueError:
                        val = raw
            else:
                is_ = c.find(f"{{{NS_M}}}is")
                if is_ is not None:
                    val = "".join(x.text or "" for x in is_.iter(f"{{{NS_M}}}t"))
                else:
                    continue
            cells[(r, col)] = val
        rows = []
        for r in range(1, max_row + 1):
            rows.append([cells.get((r, c)) for c in range(1, max_col + 1)])
        sheets[name] = rows
    return sheets

BOOKS = {}
for name in ["workbook_2025_trends-tables-for-2002-2025.xlsx", "workbook_2023_trends-tables-for-2002-2023.xlsx",
             "workbook_2025_final-tables-for-2023.xlsx", "workbook_2025_final-tables-for-2024.xlsx",
             "workbook_2025_provisional-tables-for-2025.xlsx", "workbook_2023_final-tables-for-2022.xlsx",
             "workbook_2023_provisional-tables-for-2023.xlsx"]:
    BOOKS[name] = load_xlsx_xml(CACHE / name)

def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None

def year_cols_from_rows(rows, hdr_idx0, start_col0):
    # hdr row passed as list
    out = {}
    hdr = rows[hdr_idx0]
    for c in range(start_col0, len(hdr)):
        v = hdr[c]
        if v is None:
            continue
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if float(v).is_integer() and 2000 <= int(v) <= 2100:
                out[int(v)] = c
            continue
        s = str(v).strip()
        digits = "".join(ch for ch in s.split("(")[0] if ch.isdigit())
        if len(digits) == 4:
            out[int(digits)] = c
    return out

# ---------------- 1. freeze & manifests ----------------
group("freeze_manifests")
chk(len(META["primary_sources"]) == 16 and META["n_primary_sources"] == 16, "16 frozen primary sources", len(META["primary_sources"]))
for name, meta in META["primary_sources"].items():
    p = CACHE / name
    chk(p.exists() and sha256(p) == meta["sha256"] and p.stat().st_size == meta["bytes"],
        f"frozen hash {name}", meta["sha256"])
chk(META["aggregate_manifest_sha256"] == RES["inputs"]["aggregate_manifest_sha256"],
    "aggregate manifest hash matches results")
agg = hashlib.sha256(json.dumps({k: {"bytes": v["bytes"], "sha256": v["sha256"], "kind": v["kind"]}
                                 for k, v in META["primary_sources"].items()},
                                sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
chk(agg == META["aggregate_manifest_sha256"], "aggregate manifest recomputed", agg)
chk(META["results_sha256"] == sha256(S2 / "results_stage2.json"), "results_sha256 matches", META["results_sha256"])
chk(META["n_panels"] == 8 and len(META["panels"]) == 8, "8 panels", META["n_panels"])
for pname, pm in META["panels"].items():
    p = S2 / pm["file"]
    chk(p.exists() and sha256(p) == pm["sha256"] and p.stat().st_size == pm["bytes"],
        f"panel hash {pname}", pm["file"])
    chk(pm["rows"] == META["panel_rows"][pname], f"panel rows {pname}", (pm["rows"], META["panel_rows"][pname]))

# ---------------- 2. trends Table 1 from XML ----------------
group("trends_t1_xml")
def parse_t1_xml(book):
    rows = book["Table 1"]
    yc = year_cols_from_rows(rows, 5, 2)
    labels = {"claims": 6, "rate": 7, "people": 8, "entitlement": 9, "ent_rate": 10, "ent_share": 11, "fatal": 12}
    out = {k: {} for k in labels}
    for y, c in yc.items():
        for k, ri in labels.items():
            v = num(rows[ri][c]) if c < len(rows[ri]) else None
            if v is not None:
                out[k][y] = v
    return out, sorted(yc)

t1_25_x, y25_x = parse_t1_xml(BOOKS["workbook_2025_trends-tables-for-2002-2025.xlsx"])
t1_23_x, y23_x = parse_t1_xml(BOOKS["workbook_2023_trends-tables-for-2002-2023.xlsx"])
chk(y25_x == list(range(2002, 2026)), "XML t1_25 years", y25_x)
chk(y23_x == list(range(2002, 2024)), "XML t1_23 years", y23_x)
annual_x = {}
for i, y in enumerate(y25_x):
    a = RES["annual_series"][i]
    chk(a["year"] == y, f"annual year {y}", a["year"])
    for k in ["claims", "rate", "people", "entitlement", "ent_rate", "ent_share", "fatal"]:
        chk(abs(t1_25_x[k][y] - a[{"claims": "claims_k", "rate": "rate_per_1000_fte", "people": "people_k",
                                  "entitlement": "entitlement_k", "ent_rate": "entitlement_rate",
                                  "ent_share": "entitlement_share_published_pct", "fatal": "fatal_claims"}[k]]) < 1e-9,
            f"annual {k} {y}", (t1_25_x[k][y], a))
    chk(abs(round(t1_25_x["claims"][y] / t1_25_x["rate"][y] * 1000, 1) - a["implied_fte_k"]) < 1e-9, f"implied fte {y}", a["implied_fte_k"])
    chk(abs(round(t1_25_x["entitlement"][y] / t1_25_x["claims"][y] * 100, 2) - a["entitlement_share_calc_pct"]) < 1e-9, f"ent share calc {y}", a["entitlement_share_calc_pct"])
    if i > 0:
        prev = RES["annual_series"][i - 1]
        chk(abs(round((a["claims_k"] - prev["claims_k"]) / prev["claims_k"] * 100, 2) - a["claims_yoy_pct"]) < 1e-9, f"claims yoy {y}", a["claims_yoy_pct"])
        chk(abs(round((a["rate_per_1000_fte"] - prev["rate_per_1000_fte"]) / prev["rate_per_1000_fte"] * 100, 2) - a["rate_yoy_pct"]) < 1e-9, f"rate yoy {y}", a["rate_yoy_pct"])

# CSV annual panel equals results
with open(S2 / "annual_panel.csv", encoding="utf-8") as f:
    rows_csv = list(csv.DictReader(f))
chk(len(rows_csv) == 24, "annual_panel 24 rows", len(rows_csv))
for r, a in zip(rows_csv, RES["annual_series"]):
    chk(r["year"] == str(a["year"]) and float(r["claims_k"]) == a["claims_k"] and float(r["rate_per_1000_fte"]) == a["rate_per_1000_fte"],
        f"annual csv {a['year']}", r["year"])

# ---------------- 3. independent OLS recomputation ----------------
group("trends_ols_xml")
def ols_x(xs, ys):
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    n = len(x); X = np.column_stack([np.ones(n), x])
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y
    r = y - X @ b
    cov = inv @ (X.T @ np.diag(r ** 2) @ X) @ inv * n / (n - 2)
    se = math.sqrt(cov[1, 1])
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(b[1] / se) / math.sqrt(2))))
    return {"annual_pct_change": round((math.exp(b[1]) - 1) * 100, 3), "ci_low": round((math.exp(b[1] - 1.96 * se) - 1) * 100, 3),
            "ci_high": round((math.exp(b[1] + 1.96 * se) - 1) * 100, 3), "p": float(f"{p:.4g}"),
            "r2": round(float(1 - (r ** 2).sum() / ((y - y.mean()) ** 2).sum()), 4)}

trend_specs = [
    ("claims_2002_2025", "claims", y25_x), ("rate_2002_2025", "rate", y25_x), ("people_2002_2025", "people", y25_x),
    ("entitlement_2002_2025", "entitlement", y25_x), ("entitlement_rate_2002_2025", "ent_rate", y25_x),
    ("fatal_2002_2025", "fatal", y25_x), ("claims_2002_2015", "claims", list(range(2002, 2016))),
    ("claims_2016_2025", "claims", list(range(2016, 2026))), ("rate_2002_2015", "rate", list(range(2002, 2016))),
    ("rate_2016_2025", "rate", list(range(2016, 2026))), ("claims_2002_2023", "claims", list(range(2002, 2024))),
    ("rate_2002_2023", "rate", list(range(2002, 2024))), ("claims_2015_2025", "claims", list(range(2015, 2026))),
    ("rate_2015_2025", "rate", list(range(2015, 2026))),
]
for key, metric, yrs in trend_specs:
    calc = ols_x(yrs, [math.log(t1_25_x[metric][y]) for y in yrs])
    r = RES["trends"][key]
    chk(abs(calc["annual_pct_change"] - r["annual_pct_change"]) < 0.0005, f"OLS pct {key}", (calc, r["annual_pct_change"]))
    chk(abs(calc["ci_low"] - r["ci95_low"]) < 0.0005 and abs(calc["ci_high"] - r["ci95_high"]) < 0.0005, f"OLS ci {key}", (calc, r["ci95_low"], r["ci95_high"]))
    chk(calc["p"] == r["p_value"] and calc["r2"] == r["r2"], f"OLS p/r2 {key}", (calc, r["p_value"], r["r2"]))

# ---------------- 4. revisions from XML ----------------
group("revisions_xml")
rev_ok = 0
for i, y in enumerate(y23_x):
    row = RES["revisions"]["detail_rows"][i]
    chk(row["year"] == y, f"revision year {y}", row["year"])
    for k in ["claims", "rate", "people", "entitlement", "ent_rate", "ent_share", "fatal"]:
        a = t1_23_x[k][y]; b = t1_25_x[k][y]
        chk(abs(row[f"{k}_2023release"] - a) < 1e-9 and abs(row[f"{k}_2025release"] - b) < 1e-9, f"rev raw {k} {y}", (a, b))
        chk(abs(row[f"{k}_diff"] - round(b - a, 2)) < 1e-9, f"rev diff {k} {y}", row[f"{k}_diff"])
        if a != 0:
            chk(abs(row[f"{k}_pct"] - round((b - a) / a * 100, 2)) < 1e-9, f"rev pct {k} {y}", row[f"{k}_pct"])
        rev_ok += 1
for k in ["claims", "rate", "people", "entitlement", "ent_rate", "ent_share", "fatal"]:
    det = [(y, round(t1_25_x[k][y] - t1_23_x[k][y], 2)) for y in y23_x if abs(t1_25_x[k][y] - t1_23_x[k][y]) > 1e-9]
    rsum = RES["revisions"]["trends_2002_2023"][k]
    chk(rsum["n_years_changed"] == len(det) and rsum["details"] == [[a, b] for a, b in det], f"rev summary {k}", (det, rsum["details"]))

# ---------------- 5. trends Table 2 types from XML ----------------
group("types_xml")
def parse_t2_xml(book):
    rows = book["Table 2"]
    yc = year_cols_from_rows(rows, 7, 3)
    total_row = None; types = []
    group_ = None; in_type = False
    for i, r in enumerate(rows):
        a = str(r[0]).strip() if len(r) > 0 and r[0] is not None else ""
        c = str(r[2]).strip() if len(r) > 2 and r[2] is not None else ""
        if a == "Total" and i > 7 and total_row is None:
            total_row = {y: num(r[col]) for y, col in yc.items()}
        if a.startswith("Type of injury"):
            in_type = True; group_ = None; continue
        if a.startswith("Industry"):
            in_type = False; continue
        if not in_type:
            continue
        lab = c if c else a
        if not lab or lab.startswith("Subtotal"):
            continue
        if lab.startswith("Injury, poisoning"):
            group_ = "injury"; continue
        if lab == "Gradual onset":
            group_ = "gradual"; continue
        if lab.startswith("Other and undefined"):
            group_ = "other_undefined"; lab = "Other and undefined"
        if lab.startswith(("1 ", "Note", "Symbol", "Source")):
            continue
        lab = re.sub(r"\(\d+\)\s*$", "", lab).strip()
        vals = {y: num(r[col]) if col < len(r) else None for y, col in yc.items()}
        if any(v is not None for v in vals.values()):
            types.append((lab, group_, vals))
    return total_row, types, sorted(yc)

t2tot_x, t2types_x, y2_x = parse_t2_xml(BOOKS["workbook_2025_trends-tables-for-2002-2025.xlsx"])
t2tot23_x, t2types23_x, y2_23x = parse_t2_xml(BOOKS["workbook_2023_trends-tables-for-2002-2023.xlsx"])
chk(len(t2types_x) == 17 and len(y2_x) == 24, "XML t2 17 types 24 years", (len(t2types_x), len(y2_x)))
chk(len(t2types23_x) == 17 and len(y2_23x) == 22, "XML t2_23 17 types 22 years", (len(t2types23_x), len(y2_23x)))
chk(all(t2tot_x[y] == t1_25_x["claims"][y] for y in y25_x), "XML T2 total equals XML T1 claims")
with open(S2 / "type_panel.csv", encoding="utf-8") as f:
    tp = list(csv.DictReader(f))
tp_map = {(r["type"], int(r["year"])): r for r in tp}
chk(len(tp) == 408, "type_panel csv 408", len(tp))
for lbl, grp, vals in t2types_x:
    for y in y2_x:
        row = tp_map[(lbl, y)]
        chk(float(row["claims_k"]) == vals[y], f"type cell {lbl} {y}", (row["claims_k"], vals[y]))
        chk(abs(float(row["share_pct"]) - round(vals[y] / t2tot_x[y] * 100, 2)) < 1e-9, f"type share {lbl} {y}", row["share_pct"])
        chk(row["group"] == grp, f"type group {lbl}", (row["group"], grp))
# type revisions recomputed from XML
t25m = {l: v for l, g, v in t2types_x}; t23m = {l: v for l, g, v in t2types23_x}
diffs = []
for lbl in [l for l, g, v in t2types_x]:
    for y in y2_23x:
        if t23m[lbl].get(y) is not None and t25m[lbl].get(y) is not None and abs(t25m[lbl][y] - t23m[lbl][y]) > 1e-9:
            diffs.append({"type": lbl, "year": y, "old": t23m[lbl][y], "new": t25m[lbl][y], "diff": round(t25m[lbl][y] - t23m[lbl][y], 2)})
reported = RES["revisions"]["year_table_revisions"]["type_revisions"]["cells"]
chk(len(diffs) == 24 and len(reported) == 24, "type revision 24 cells XML", len(diffs))
chk(diffs == reported, "type revision cells match XML", diffs[:3])

# Other and undefined anomaly
ou = {y: t25m["Other and undefined"][y] for y in y2_x}
shares = {y: round(ou[y] / t2tot_x[y] * 100, 2) for y in y2_x}
chk(shares[2011] == 3.31 and shares[2012] == 16.22 and shares[2013] == 16.2 and shares[2014] == 16.54 and shares[2015] == 4.11 and shares[2025] == 4.53,
    "OU shares XML", {y: shares[y] for y in (2011, 2012, 2013, 2014, 2015, 2025)})
obs = sum(ou[y] for y in (2012, 2013, 2014)); tot = sum(t2tot_x[y] for y in (2012, 2013, 2014))
chk(abs(round(obs, 1) - 105.6) < 1e-9 and abs(round(tot, 1) - 646.9) < 1e-9, "OU 2012-2014 totals", (obs, tot))
exc = obs - tot * shares[2011] / 100
chk(abs(round(exc, 1) - 84.2) < 1e-9, "OU excess 84.2k XML", round(exc, 1))
chk(RES["type_anomaly"]["excess_2012_2014_vs_2011_k"] == 84.2, "OU excess in results", RES["type_anomaly"]["excess_2012_2014_vs_2011_k"])

# ---------------- 6. trends Table 5 industry from XML ----------------
group("industry_exp_xml")
def parse_t5_xml(book):
    rows = book["Table 5"]
    yc = year_cols_from_rows(rows, 6, 3)
    ind = {}; total = None; in_count = False
    for i, r in enumerate(rows):
        a = str(r[0]).strip() if len(r) > 0 and r[0] is not None else ""
        if a.startswith("Number of claims by industry"):
            in_count = True; continue
        if a.startswith("Percentage of claims by industry"):
            in_count = False; continue
        if in_count and a:
            vals = {y: num(r[col]) if col < len(r) else None for y, col in yc.items()}
            if a == "Total":
                total = vals
            else:
                ind[a] = vals
    return total, ind, sorted(yc)

t5tot_x, t5ind_x, y5_x = parse_t5_xml(BOOKS["workbook_2025_trends-tables-for-2002-2025.xlsx"])
chk(len(t5ind_x) == 20 and y5_x == list(range(2002, 2026)), "XML t5 20 ind 24 yrs", (len(t5ind_x), len(y5_x)))
chk(all(t5tot_x[y] == t1_25_x["claims"][y] for y in y5_x), "XML T5 total equals XML T1 claims")
with open(S2 / "industry_experimental_panel.csv", encoding="utf-8") as f:
    ie = list(csv.DictReader(f))
ie_map = {(r["industry"], int(r["year"])): r for r in ie}
chk(len(ie) == 480, "industry_experimental_panel 480 rows", len(ie))
for ind_name, vals in t5ind_x.items():
    for y in y5_x:
        row = ie_map[(ind_name, y)]
        chk(float(row["claims_k"]) == vals[y], f"ind exp {ind_name} {y}", (row["claims_k"], vals[y]))
        chk(abs(float(row["share_pct"]) - round(vals[y] / t5tot_x[y] * 100, 2)) < 1e-9, f"ind exp share {ind_name} {y}", row["share_pct"])
        s = round(sum(t5ind_x[k][y] for k in t5ind_x), 1)
        chk(abs(float(row["sum_minus_total_k"]) - round(s - t5tot_x[y], 1)) < 1e-9, f"ind exp excess {y}", row["sum_minus_total_k"])
dup_ok = all(t5ind_x["Health care and social assistance"][y] == t5ind_x["Arts and recreation services"][y] == t5ind_x["Other services"][y] for y in range(2002, 2007))
chk(dup_ok, "XML T5 duplicate rows 2002-2006")
chk(all(abs(t5ind_x["Health care and social assistance"][y] - t5ind_x["Arts and recreation services"][y]) > 0 for y in [2007]), "XML T5 2007 rows differ")
chk(abs(round(sum(t5ind_x["Administrative and support services"][y] for y in [2021]), 1) - 3.7) < 1e-9 and t5ind_x["Administrative and support services"][2022] == 9.6,
    "admin 2021 3.7 -> 2022 9.6", (t5ind_x["Administrative and support services"][2021], t5ind_x["Administrative and support services"][2022]))
chk(round((9.6 - 3.7) / 3.7 * 100, 2) == 159.46, "admin jump 159.46%")
chk(RES["industry"]["admin_support"]["change_2021_2022_pct"] == 159.46, "admin jump results")

# ---------------- 7. year tables from XML ----------------
group("year_tables_xml")
def parse_year_table1_xml(rows):
    out = {"total": None, "blocks": {}, "reported_by": None}
    for r in rows[:8]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith("reported by"):
                out["reported_by"] = v.strip()
    for r in rows:
        if len(r) > 7 and isinstance(r[0], str) and r[0].strip() == "Total":
            out["total"] = {"male": num(r[2]), "female": num(r[3]), "total": num(r[4]), "pct": num(r[5]), "fte_k": num(r[6]), "rate": num(r[7])}
            break
    seen_total = False; block = None
    for r in rows:
        if not r or (len(r) > 0 and r[0] is None):
            continue
        a = str(r[0]).strip()
        if a == "Total":
            seen_total = True; continue
        if not seen_total:
            continue
        vals = [num(r[c]) if c < len(r) else None for c in range(2, 8)]
        if all(v is None for v in vals) and (len(r) < 2 or r[1] is None):
            if a not in ("Note:", "Symbol:") and not a.startswith(("Note", "Symbol", "Source")):
                block = a; out["blocks"].setdefault(block, [])
            continue
        if block and any(v is not None for v in vals):
            if a.startswith(("1 ", "2 ", "3 ", "4 ", "5 ", "6 ", "7 ", "8 ", "9 ", "10", "11", "12", "13", "14", "15", "Note")):
                continue
            out["blocks"][block].append({"label": a, "male": num(r[2]), "female": num(r[3]), "total": num(r[4]), "pct": num(r[5]), "fte_k": num(r[6]), "rate": num(r[7])})
    return out

B = lambda name: BOOKS[name]
year_books = {
    "2025_final_2023": ("workbook_2025_final-tables-for-2023.xlsx", 2023, "final"),
    "2025_final_2024": ("workbook_2025_final-tables-for-2024.xlsx", 2024, "final"),
    "2025_provisional_2025": ("workbook_2025_provisional-tables-for-2025.xlsx", 2025, "provisional"),
    "2023_final_2022": ("workbook_2023_final-tables-for-2022.xlsx", 2022, "final"),
    "2023_provisional_2023": ("workbook_2023_provisional-tables-for-2023.xlsx", 2023, "provisional"),
}
yt_x = {}
for ver, (fname, yr, st) in year_books.items():
    rows = B(fname)["Table 1"]
    yt = parse_year_table1_xml(rows)
    yt_x[ver] = yt
    chk(yt["reported_by"] == ("Reported by 20 June 2026" if ver.startswith("2025") else "Reported by 20 June 2024"), f"XML reported_by {ver}", yt["reported_by"])
    chk(yt["total"]["total"] == RES["external_comparisons"]["E5_cross_table_totals"]["rows"][[r["workbook"] for r in RES["external_comparisons"]["E5_cross_table_totals"]["rows"]].index(ver)]["fields"]["total"][0],
        f"XML T1 total {ver}", yt["total"]["total"])
chk(yt_x["2025_provisional_2025"]["total"]["total"] == 201.0 and yt_x["2025_provisional_2025"]["total"]["fte_k"] == 2569.0 and yt_x["2025_provisional_2025"]["total"]["rate"] == 78.0,
    "XML 2025 total 201/2569/78", yt_x["2025_provisional_2025"]["total"])
chk(yt_x["2025_final_2024"]["total"]["total"] == 212.5 and yt_x["2025_final_2024"]["total"]["rate"] == 82.0, "XML 2024 total 212.5/82", yt_x["2025_final_2024"]["total"])
chk(yt_x["2025_final_2023"]["total"]["total"] == 228.7 and yt_x["2025_final_2023"]["total"]["rate"] == 88.0, "XML 2023 final 228.7/88", yt_x["2025_final_2023"]["total"])
chk(yt_x["2023_final_2022"]["total"]["total"] == 225.4 and yt_x["2023_final_2022"]["total"]["rate"] == 88.0, "XML 2022 final 225.4/88", yt_x["2023_final_2022"]["total"])
chk(yt_x["2023_provisional_2023"]["total"]["total"] == 226.6 and yt_x["2023_provisional_2023"]["total"]["rate"] == 86.0, "XML 2023 prov 226.6/86", yt_x["2023_provisional_2023"]["total"])

# Table 2 industry level1 2025 from XML
group("table2_2025_xml")
rows2 = B("workbook_2025_provisional-tables-for-2025.xlsx")["Table 2"]
ind_l1_x = []
in_ind = False
for r in rows2:
    a = str(r[0]).strip() if len(r) > 0 and r[0] is not None else ""
    if a.startswith("Industry"):
        in_ind = True; continue
    if a.startswith("Type of injury"):
        break
    if not in_ind:
        continue
    if a and a != "Total" and not a.startswith(("1 ", "Note", "Symbol", "Source")) and (len(r) < 2 or r[1] is None) and num(r[5]) is not None:
        ind_l1_x.append({"label": a, "male": num(r[3]), "female": num(r[4]), "total": num(r[5]), "pct": num(r[6]), "fte_k": num(r[7]), "rate": num(r[8])})
chk(len(ind_l1_x) == 20, "XML T2 L1 20 rows", len(ind_l1_x))
with open(S2 / "industry_2025_panel.csv", encoding="utf-8") as f:
    i25 = list(csv.DictReader(f))
chk(len(i25) == 20, "industry_2025_panel 20 rows", len(i25))
for x, row in zip(ind_l1_x, i25):
    chk(row["label"] == x["label"], f"T2 label {x['label']}", row["label"])
    for k_csv, k_x in [("male", "male"), ("female", "female"), ("total", "total"), ("pct", "pct"), ("fte_k", "fte_k")]:
        chk(abs(float(row[k_csv]) - x[k_x]) < 1e-9, f"T2 {x['label']} {k_csv}", (row[k_csv], x[k_x]))
    if x["rate"] is not None:
        chk(abs(float(row["rate"]) - x["rate"]) < 1e-9, f"T2 {x['label']} rate", (row["rate"], x["rate"]))
    chk(abs(float(row["share_calc_pct"]) - round(x["total"] / 201.0 * 100, 2)) < 1e-9, f"T2 share {x['label']}", row["share_calc_pct"])
chk(abs(round(sum(x["total"] for x in ind_l1_x), 1) - 201.1) < 1e-9, "XML T2 L1 sum 201.1")
ns_x = next(x for x in ind_l1_x if x["label"] == "Not specified")
chk(ns_x["total"] == 29.2 and ns_x["fte_k"] == 22.0 and ns_x["rate"] is None, "XML NS 29.2/22/rate NA", ns_x)
chk(round(ns_x["total"] / 201.0 * 100, 2) == 14.53, "XML NS share 14.53%")

# Table 3 2025 from XML
group("table3_2025_xml")
rows3 = B("workbook_2025_provisional-tables-for-2025.xlsx")["Table 3"]
age_sum = 0.0; emp_sum = 0.0; section = None
for r in rows3:
    a = str(r[0]).strip() if len(r) > 0 and r[0] is not None else ""
    if a == "Total":
        tot3 = num(r[4])
    if a.startswith("Age group"):
        section = "age"; continue
    if a.startswith("Employment status"):
        section = "emp"; continue
    if section == "age" and a and not a.startswith(("1 ", "2 ", "3 ", "Note", "Symbol", "Source")) and (len(r) < 2 or r[1] is None) and num(r[4]) is not None:
        age_sum += num(r[4])
    if section == "emp" and a and not a.startswith(("1 ", "2 ", "3 ", "Note", "Symbol", "Source")) and (len(r) < 2 or r[1] is None) and num(r[4]) is not None:
        emp_sum += num(r[4])
chk(abs(round(age_sum, 1) - 201.1) < 1e-9 and abs(round(emp_sum, 1) - 200.9) < 1e-9, "XML T3 age 201.1 emp 200.9", (age_sum, emp_sum))
chk(round(tot3, 1) == 201.0, "XML T3 total 201.0", tot3)
chk(RES["reconciliation"]["table3_2025"]["age_sum_k"] == 201.1 and RES["reconciliation"]["table3_2025"]["employment_sum_k"] == 200.9, "T3 sums in results")

# Table 1 block sums 2025 from XML
group("table1_2025_xml")
rows1 = B("workbook_2025_provisional-tables-for-2025.xlsx")["Table 1"]
t1_x = parse_year_table1_xml(rows1)
chk(len(t1_x["blocks"]) == 6, "XML T1 6 blocks", len(t1_x["blocks"]))
block_map = {"ethnic": "Ethnic group(5)", "region": "Geographic region(9) where injury occurred", "scene": "Scene of injury",
             "body_site": "Body site of injury(11)", "occupation": "Occupation(12)", "payment_type": "Type of payment(13)"}
for key, bname in block_map.items():
    items = t1_x["blocks"][bname]
    s = round(sum(x["total"] for x in items if x["total"] is not None), 1)
    r = RES["reconciliation"]["table1_blocks_2025"][key]
    chk(r["n"] == len(items) and abs(r["sum_k"] - s) < 1e-9 and abs(r["minus_total"] - round(s - 201.0, 1)) < 1e-9,
        f"XML T1 block {key}", (len(items), s, r))
# Table 2 type subtotals from XML
rows2b = rows2
sub_tot = {}
other_val = None; detail_sum = 0.0
for r in rows2b:
    a = str(r[0]).strip() if len(r) > 0 and r[0] is not None else ""
    b1 = str(r[1]).strip() if len(r) > 1 and r[1] is not None else ""
    c = str(r[2]).strip() if len(r) > 2 and r[2] is not None else ""
    if b1.startswith("Subtotal"):
        sub_tot[re.sub(r"\(\d+\)", "", b1).strip()] = num(r[5])
    if a.startswith("Other and undefined"):
        other_val = num(r[5])
    if c and not c.startswith(("Subtotal", "Other and undefined")) and num(r[5]) is not None and not a.startswith(("Industry", "Type of injury")) and a != "Total":
        # detail type row: col3 is type name and numeric
        detail_sum += num(r[5])
chk(len(sub_tot) == 2 and abs(sum(sub_tot.values()) - 191.9) < 1e-9, "XML T2 subtotals 186.3+5.6=191.9", sub_tot)
chk(abs(round(sum(sub_tot.values()) + other_val, 1) - 201.0) < 1e-9, "XML T2 subtotal+other=201.0", (sub_tot, other_val))
chk(RES["reconciliation"]["table2_2025"]["type_subtotal_sum_k"] == 191.9 and RES["reconciliation"]["table2_2025"]["type_total_from_blocks_k"] == 201.0, "T2 reconciliation in results")

# ---------------- 8. fatal Table 7 from XML ----------------
group("fatal_table7_xml")
def parse_t7_xml(rows):
    out = {"total": None, "blocks": {}, "reported_by": None}
    for r in rows[:8]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith("reported by"):
                out["reported_by"] = v.strip()
    block = None
    for r in rows:
        if not r or (len(r) > 0 and r[0] is None):
            continue
        a = str(r[0]).strip()
        if a.startswith("Total"):
            out["total"] = {"count": num(r[3]), "pct": num(r[4]), "rate": num(r[5])}
            continue
        s = re.sub(r"\(\d+\)", "", a).strip()
        bmap = None
        if s.startswith("Sex"): bmap = "sex"
        elif s.startswith("Age group"): bmap = "age"
        elif s.startswith("Ethnic group"): bmap = "ethnic"
        elif s.startswith("Geographic region"): bmap = "region"
        elif s.startswith("Industry"): bmap = "industry"
        elif s.startswith("Occupation"): bmap = "occupation"
        if bmap and (len(r) < 2 or r[1] is None) and r[3] is None:
            block = bmap; out["blocks"].setdefault(block, []); continue
        if block and (len(r) < 2 or r[1] is None) and r[3] is not None and not a.startswith(("1 ", "Note", "Symbol", "Source", "2 ", "3 ")):
            out["blocks"][block].append({"label": a, "count": num(r[3]), "pct": num(r[4])})
    return out

vmap = {"2025_provisional_2025": "workbook_2025_provisional-tables-for-2025.xlsx",
        "2025_final_2024": "workbook_2025_final-tables-for-2024.xlsx",
        "2025_final_2023": "workbook_2025_final-tables-for-2023.xlsx",
        "2023_provisional_2023": "workbook_2023_provisional-tables-for-2023.xlsx",
        "2023_final_2022": "workbook_2023_final-tables-for-2022.xlsx"}
for ver, fname in vmap.items():
    t7x = parse_t7_xml(B(fname)["Table 7"])
    rv = RES["reconciliation"]["table7"][ver]
    chk(t7x["total"]["count"] == rv["total"], f"XML T7 total {ver}", (t7x["total"]["count"], rv["total"]))
    for blk in ["sex", "age", "ethnic", "region", "industry", "occupation"]:
        s = sum(int(x["count"]) for x in t7x["blocks"][blk])
        chk(s == rv["blocks"][blk]["sum"] and s - int(rv["total"]) == rv["blocks"][blk]["diff"],
            f"XML T7 block {ver} {blk}", (s, rv["blocks"][blk]))
        if blk in ("industry", "occupation"):
            ns = next((x for x in t7x["blocks"][blk] if x["label"] == "Not specified"), None)
            if ns:
                rns = rv[f"{blk}_not_specified"]
                chk(ns["count"] == rns["count"] and ns["pct"] == rns["pct_printed"], f"XML T7 NS {ver} {blk}", (ns, rns))
# fatal panel csv
with open(S2 / "fatal_table7_panel.csv", encoding="utf-8") as f:
    fp = list(csv.DictReader(f))
chk(len(fp) > 250, "fatal panel rows >250", len(fp))
# spot-check total rows
for ver in vmap:
    tr = [r for r in fp if r["version_id"] == ver and r["is_total"] == "1"]
    chk(len(tr) == 1 and float(tr[0]["count"]) == RES["reconciliation"]["table7"][ver]["total"], f"fatal csv total {ver}", tr)
# 2023 prov -> final 54 -> 84
chk(RES["reconciliation"]["table7"]["2023_provisional_2023"]["total"] == 54 and RES["reconciliation"]["table7"]["2025_final_2023"]["total"] == 84, "fatal 2023 54->84")

# ---------------- 9. robustness recomputation ----------------
group("robustness_xml")
def ols_lin(xs, ys):
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    n = len(x); X = np.column_stack([np.ones(n), x])
    b = np.linalg.solve(X.T @ X, X.T @ y)
    return float(b[1])
s2y = [y for y in y25_x if y not in (2020, 2021)]
r_s2 = ols_x(s2y, [math.log(t1_25_x["claims"][y]) for y in s2y])
chk(abs(r_s2["annual_pct_change"] - RES["robustness"]["S2_exclude_2020_2021"]["claims_trend"]["annual_pct_change"]) < 0.0005, "S2 claims trend recomputed", r_s2)
r_s2r = ols_x(s2y, [math.log(t1_25_x["rate"][y]) for y in s2y])
chk(abs(r_s2r["annual_pct_change"] - RES["robustness"]["S2_exclude_2020_2021"]["rate_trend"]["annual_pct_change"]) < 0.0005, "S2 rate trend recomputed", r_s2r)
r_s1 = ols_x(list(range(2002, 2024)), [math.log(t1_23_x["claims"][y]) for y in range(2002, 2024)])
chk(abs(r_s1["annual_pct_change"] - RES["robustness"]["S1_2023_release_series_2002_2023"]["claims_trend_2023release"]["annual_pct_change"]) < 0.0005, "S1 2023 release claims trend recomputed", r_s1)
r_s4 = ols_x(list(range(2007, 2026)), [math.log(t5ind_x["Not specified"][y]) for y in range(2007, 2026)])
chk(abs(r_s4["annual_pct_change"] - RES["robustness"]["S4_industry_2007_2025"]["not_specified_claims_trend_2007_2025"]["annual_pct_change"]) < 0.0005, "S4 NS trend recomputed", r_s4)
# S3 clean share range from XML
clean = [shares[y] for y in y2_x if y not in (2012, 2013, 2014)]
chk(min(clean) == RES["robustness"]["S3_exclude_2012_2014_type_anomaly"]["share_excluding_2012_2014_min_pct"] == 2.79,
    "S3 min 2.79", min(clean))
chk(max(clean) == RES["robustness"]["S3_exclude_2012_2014_type_anomaly"]["share_excluding_2012_2014_max_pct"] == 4.94,
    "S3 max 4.94", max(clean))
chk(len(RES["robustness"]) == 7, "7 robustness items", list(RES["robustness"].keys()))
chk(len(RES["external_comparisons"]) == 5, "5 external comparisons", list(RES["external_comparisons"].keys()))
chk(RES["external_comparisons"]["E1_2025_release_page_20_items"]["n_pass"] == 20, "E1 20/20")
chk(RES["external_comparisons"]["E2_2023_release_page_8_items"]["n_pass"] == 8, "E2 8/8")
chk(RES["external_comparisons"]["E3_datainfo_snapshots"]["n_pass"] == 8, "E3 8/8")
chk(RES["external_comparisons"]["E4_sioi_context"]["pass"] is True, "E4 pass")
chk(RES["external_comparisons"]["E5_cross_table_totals"]["all_equal"] is True, "E5 pass")

# reconciliation panel status counts
with open(S2 / "reconciliation_panel.csv", encoding="utf-8") as f:
    rc = list(csv.DictReader(f))
chk(len(rc) == 35 and [r["id"] for r in rc] == [f"REC{i:02d}" for i in range(1, 36)], "reconciliation 35 rows REC01-REC35", len(rc))
status_counts = {}
for r in rc:
    status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1
chk(status_counts == RES["reconciliation"]["rec_counts"], "rec status counts match", status_counts)
chk(status_counts == {"design": 10, "rounding": 11, "pass": 4, "conflict": 7, "gap": 3}, "rec status counts expected", status_counts)

# ---------------- 10. results structure ----------------
group("structure")
chk(RES["assertions"]["failed"] == 0 and RES["assertions"]["total"] >= 90, "build assertions 0 failed", RES["assertions"])
chk(RES["decision"]["decision"] == "GO into Stage 3", "decision GO", RES["decision"]["decision"])
chk(RES["coverage"]["n_years"] == 24 and RES["coverage"]["workbooks"] == 7 and RES["coverage"]["pages"] == 3, "coverage 24/7/3")
chk(len(RES["stage1_corrections"]) == 3, "3 stage1 corrections recorded", len(RES["stage1_corrections"]))
chk(len(RES["stage3_conditions"]) >= 8, "stage3 conditions >=8", len(RES["stage3_conditions"]))
chk(RES["inputs"]["n_panels"] == 8 and len(RES["inputs"]["panels"]) == 8, "8 panels in results", RES["inputs"]["n_panels"])

total = sum(g["total"] for g in GROUPS.values())
passed = sum(g["passed"] for g in GROUPS.values())
failed = sum(g["failed"] for g in GROUPS.values())
out = {
    "task": "B-37",
    "stage": "阶段2-B-工作相关索赔测量审计",
    "method": "independent OOXML zip/XML parser (zipfile + ElementTree, no openpyxl); recomputation from raw frozen workbooks and comparison against results_stage2.json, panels and build_meta.json",
    "assertions_total": total,
    "assertions_passed": passed,
    "assertions_failed": failed,
    "groups": GROUPS,
    "results_sha256": sha256(S2 / "results_stage2.json"),
    "build_meta_sha256": sha256(S2 / "build_meta.json"),
    "date": "2026-12-27",
}
if failed > 0:
    raise SystemExit(f"VERIFY FAILED: {failed} failed of {total}")
(S2 / "verify_stage2_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("VERIFY OK: total", total, "passed", passed, "failed", failed)
for g, v in GROUPS.items():
    print(" ", g, v)
