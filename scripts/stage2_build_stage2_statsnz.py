# -*- coding: utf-8 -*-
"""B-37 Stage 2 build: Stats NZ ACC work-related injury claims 2002-2025 measurement audit.

Freezes the 16 source snapshots from the Stage 1 cache, verifies their SHA-256,
builds 8 panels and computes the main analysis, robustness, external comparisons,
reconciliation checks and assertion log. Writes panels + results_stage2.json + build_meta.json.
Descriptive measurement audit only; no causal modelling, no imputation.
"""
import sys, json, math, hashlib, csv, re, html, shutil
from pathlib import Path
from datetime import datetime
import openpyxl
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S1 = ROOT / "论文流水线" / "阶段1-B-工作相关索赔测量审计"
S1_CACHE = S1 / "_cache"
S2 = ROOT / "论文流水线" / "阶段2-B-工作相关索赔测量审计"
S2_CACHE = S2 / "_cache"
SRC = ROOT / "_src" / "round024_statsnz" / "stage2"
S2.mkdir(parents=True, exist_ok=True)
S2_CACHE.mkdir(parents=True, exist_ok=True)
SRC.mkdir(parents=True, exist_ok=True)

TODAY = "2026-12-27"

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def write_json(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str), encoding="utf-8")

# ============================================================ 1. source freeze
stage1_manifest_path = SRC.parent / "stage1_statsnz_cache_manifest.json"
stage1_manifest = json.loads(stage1_manifest_path.read_text(encoding="utf-8"))
datainfo_manifest = json.loads((S1_CACHE / "datainfo_snapshots_manifest.json").read_text(encoding="utf-8"))
sioi_manifest = json.loads((SRC.parent / "sioi_context_manifest.json").read_text(encoding="utf-8"))

PRIMARY_FILES = {}
for it in stage1_manifest["items"]:
    PRIMARY_FILES[it["file"]] = {"sha256": it["sha256"], "bytes": it["bytes"], "kind": ("workbook" if it["file"].endswith(".xlsx") else "page")}
for it in datainfo_manifest["items"]:
    PRIMARY_FILES[it["file"]] = {"sha256": it["sha256"], "bytes": it["bytes"], "kind": "datainfo"}
for it in sioi_manifest["items"]:
    PRIMARY_FILES[it["file"]] = {"sha256": it["sha256"], "bytes": it["bytes"], "kind": "sioi"}
assert len(PRIMARY_FILES) == 16, len(PRIMARY_FILES)

frozen = {}
for name, meta in sorted(PRIMARY_FILES.items()):
    src_p = S1_CACHE / name
    dst_p = S2_CACHE / name
    assert src_p.exists(), name
    if not dst_p.exists() or sha256(dst_p) != sha256(src_p):
        shutil.copy2(src_p, dst_p)
    h = sha256(dst_p)
    assert h == meta["sha256"], f"hash mismatch for {name}"
    frozen[name] = {"bytes": dst_p.stat().st_size, "sha256": h, "kind": meta["kind"]}
aggregate_manifest_sha256 = hashlib.sha256(
    json.dumps(frozen, sort_keys=True, ensure_ascii=False).encode("utf-8")
).hexdigest()

# copy stage1 manifests/snapshots used for text checks into stage2 cache (non-primary reference files)
for extra in ["datainfo_snapshots_manifest.json", "journal_snapshots_manifest.json"]:
    p = S1_CACHE / extra
    if p.exists():
        shutil.copy2(p, S2_CACHE / extra)

# ============================================================ 2. assertions
ASSERTIONS = []
def chk(cond, label, detail=None):
    rec = {"label": label, "pass": bool(cond), "detail": None if detail is None else str(detail)[:400]}
    ASSERTIONS.append(rec)
    if not cond:
        raise AssertionError(f"FAILED: {label} | {detail}")

# ============================================================ 3. parsing helpers
def wb(name):
    return openpyxl.load_workbook(S2_CACHE / name, data_only=True)

class WB(object):
    def __init__(self, w):
        self.w = w
        self._names = {str(n).strip(): n for n in w.sheetnames}
    def __getitem__(self, name):
        return self.w[self._names.get(name.strip(), name)]

def rows(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]

def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    return None

def year_cols(ws, hdr_row, start_col):
    out = {}
    for c in range(start_col, ws.max_column + 1):
        v = ws.cell(hdr_row, c).value
        if v is None:
            continue
        s = str(v).strip()
        digits = "".join(ch for ch in s.split("(")[0] if ch.isdigit())
        if len(digits) == 4:
            out[int(digits)] = c
    return out

def pct(a, b):
    return round((b - a) / a * 100, 2) if a else None

def r1(x):
    return None if x is None else round(float(x), 1)

def r2(x):
    return None if x is None else round(float(x), 2)

def ols_trend(xs, ys):
    """OLS log-linear trend with HC1 standard error (as in Stage 1)."""
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    n = len(x); X = np.column_stack([np.ones(n), x])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    r = y - X @ b
    meat = X.T @ np.diag(r ** 2) @ X
    cov = XtX_inv @ meat @ XtX_inv * n / (n - 2)
    se = math.sqrt(cov[1, 1])
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(b[1] / se) / math.sqrt(2))))
    return {
        "beta_log": round(float(b[1]), 6), "se_hc1": round(float(se), 6),
        "annual_pct_change": round((math.exp(b[1]) - 1) * 100, 3),
        "ci95_low": round((math.exp(b[1] - 1.96 * se) - 1) * 100, 3),
        "ci95_high": round((math.exp(b[1] + 1.96 * se) - 1) * 100, 3),
        "p_value": float(f"{p:.4g}"),
        "r2": round(float(1 - (r ** 2).sum() / ((y - y.mean()) ** 2).sum()), 4),
        "n": int(n),
    }

def ols_linear(xs, ys):
    """OLS linear trend with HC1 SE; slope in units per year."""
    x = np.asarray(xs, float); y = np.asarray(ys, float)
    n = len(x); X = np.column_stack([np.ones(n), x])
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    r = y - X @ b
    meat = X.T @ np.diag(r ** 2) @ X
    cov = XtX_inv @ meat @ XtX_inv * n / (n - 2)
    se = math.sqrt(cov[1, 1])
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(b[1] / se) / math.sqrt(2))))
    return {
        "slope_per_year": round(float(b[1]), 4), "se_hc1": round(float(se), 4),
        "ci95_low": round(float(b[1] - 1.96 * se), 4), "ci95_high": round(float(b[1] + 1.96 * se), 4),
        "p_value": float(f"{p:.4g}"), "n": int(n),
    }

# ============================================================ 4. trends tables
W25T = WB(wb("workbook_2025_trends-tables-for-2002-2025.xlsx"))
W23T = WB(wb("workbook_2023_trends-tables-for-2002-2023.xlsx"))

def parse_trends_t1(w):
    ws = w["Table 1"]
    yc = year_cols(ws, 6, 3)
    labels = {"claims": 7, "rate": 8, "people": 9, "entitlement": 10, "ent_rate": 11, "ent_share": 12, "fatal": 13}
    out = {k: {} for k in labels}
    for y, c in yc.items():
        for k, r in labels.items():
            v = num(ws.cell(r, c).value)
            if v is not None:
                out[k][y] = v
    return out, sorted(yc)

t1_25, years25 = parse_trends_t1(W25T)
t1_23, years23 = parse_trends_t1(W23T)
chk(len(years25) == 24 and years25[0] == 2002 and years25[-1] == 2025, "years25 24 rows 2002-2025", years25)
chk(len(years23) == 22 and years23[0] == 2002 and years23[-1] == 2023, "years23 22 rows 2002-2023", years23)
chk(all(len(v) == 24 for v in t1_25.values()), "t1_25 all 7 indicators x 24 years", {k: len(v) for k, v in t1_25.items()})
chk(all(len(v) == 22 for v in t1_23.values()), "t1_23 all 7 indicators x 22 years", {k: len(v) for k, v in t1_23.items()})

# ---- annual panel
annual = []
for y in years25:
    claims = t1_25["claims"][y]
    rate = t1_25["rate"][y]
    ent = t1_25["entitlement"][y]
    ent_share_calc = ent / claims * 100 if claims else None
    implied_fte = claims / rate * 1000 if rate else None
    annual.append({
        "year": y,
        "status": "provisional" if y == 2025 else "final",
        "claims_k": claims,
        "rate_per_1000_fte": rate,
        "people_k": t1_25["people"].get(y),
        "entitlement_k": ent,
        "entitlement_rate": t1_25["ent_rate"].get(y),
        "entitlement_share_published_pct": t1_25["ent_share"].get(y),
        "entitlement_share_calc_pct": r2(ent_share_calc),
        "fatal_claims": t1_25["fatal"].get(y),
        "implied_fte_k": r1(implied_fte) if implied_fte is not None else None,
        "implied_rate_calc": r1(claims / implied_fte * 1000) if implied_fte else None,
    })
for i, row in enumerate(annual):
    if i > 0:
        p = annual[i - 1]
        row["claims_yoy_pct"] = pct(p["claims_k"], row["claims_k"])
        row["rate_yoy_pct"] = pct(p["rate_per_1000_fte"], row["rate_per_1000_fte"])
        row["people_yoy_pct"] = pct(p["people_k"], row["people_k"])
        row["entitlement_yoy_pct"] = pct(p["entitlement_k"], row["entitlement_k"])
        row["fatal_change"] = row["fatal_claims"] - p["fatal_claims"]
        row["implied_fte_yoy_pct"] = pct(p["implied_fte_k"], row["implied_fte_k"])
    else:
        row["claims_yoy_pct"] = row["rate_yoy_pct"] = row["people_yoy_pct"] = None
        row["entitlement_yoy_pct"] = row["fatal_change"] = row["implied_fte_yoy_pct"] = None

# ---- revisions panel (2023 release vs 2025 release trends Table 1, 2002-2023)
REV_METRICS = ["claims", "rate", "people", "entitlement", "ent_rate", "ent_share", "fatal"]
rev_rows = []
for y in years23:
    row = {"year": y}
    for k in REV_METRICS:
        a = t1_23[k].get(y); b = t1_25[k].get(y)
        row[f"{k}_2023release"] = a
        row[f"{k}_2025release"] = b
        if a is not None and b is not None:
            row[f"{k}_diff"] = round(b - a, 2)
            row[f"{k}_pct"] = pct(a, b) if a != 0 else None
    rev_rows.append(row)

def rev_summary(key, rows_):
    det = [(r["year"], r[f"{key}_diff"]) for r in rows_ if r.get(f"{key}_diff") not in (None, 0)]
    return {
        "n_years_changed": len(det),
        "changed_years": [d[0] for d in det],
        "max_abs_diff": max((abs(d[1]) for d in det), default=0),
        "details": det,
        "total_abs_change": round(sum(abs(d[1]) for d in det), 2),
    }

revisions = {
    "note": "2023 release trends table 1 (final 2022, provisional 2023, reported by 20 June 2024) vs 2025 release trends table 1 (final 2024, provisional 2025, reported by 20 June 2026); overlapping years 2002-2023",
    "n_years": len(rev_rows),
    "metrics": REV_METRICS,
    "rows": rev_rows,
    "summary": {k: rev_summary(k, rev_rows) for k in REV_METRICS},
    "unchanged_through": 2017,
}
chk(revisions["summary"]["claims"]["details"] == [(2018, 0.3), (2019, 0.2), (2020, 0.2), (2021, 0.2), (2022, -1.1), (2023, 2.1)],
    "claims revisions 6 years exact", revisions["summary"]["claims"]["details"])
chk(revisions["summary"]["rate"]["details"] == [(2019, 1.0), (2021, 1.0), (2022, 1.0), (2023, 2.0)],
    "rate revisions 4 years exact", revisions["summary"]["rate"]["details"])
chk(revisions["summary"]["fatal"]["details"] == [(2018, 3.0), (2019, 3.0), (2021, -3.0), (2022, 3.0), (2023, 30.0)],
    "fatal revisions 5 years exact", revisions["summary"]["fatal"]["details"])
chk(all(all(r.get(f"{k}_diff") in (None, 0) for k in REV_METRICS) for r in rev_rows if r["year"] <= 2017),
    "no revisions before 2018 on any metric")
chk(revisions["summary"]["entitlement"]["n_years_changed"] == 3, "entitlement 3 changed years", revisions["summary"]["entitlement"]["details"])
chk(revisions["summary"]["people"]["n_years_changed"] == 6, "people 6 changed years", revisions["summary"]["people"]["details"])

# ---- trends Table 2 types
def parse_trends_t2_types(w):
    ws = w["Table 2"]
    yc = year_cols(ws, 8, 4)
    rs = rows(ws)
    total_row = None
    type_rows = []  # ordered list of (label, group, {year: value})
    group = None
    in_type = False
    for i, r in enumerate(rs, 1):
        a = str(r[0]).strip() if r and r[0] is not None else ""
        c = str(r[2]).strip() if r and len(r) > 2 and r[2] is not None else ""
        if a == "Total" and i > 8 and total_row is None:
            total_row = {y: num(ws.cell(i, col).value) for y, col in yc.items()}
        if a.startswith("Type of injury"):
            in_type = True; group = None; continue
        if a.startswith("Industry"):
            in_type = False; continue
        if in_type:
            label = c if c else a
            if not label:
                continue
            if label.startswith("Subtotal"):
                continue
            if label.startswith("Injury, poisoning"):
                group = "injury"; continue
            if label == "Gradual onset":
                group = "gradual"; continue
            if label.startswith("Other and undefined"):
                group = "other_undefined"
                label = "Other and undefined"
            if label.startswith(("1 ", "Note", "Symbol", "Source")):
                continue
            label = re.sub(r"\(\d+\)\s*$", "", label).strip()
            vals = {y: num(ws.cell(i, col).value) for y, col in yc.items()}
            if vals.get(max(yc)) is not None or vals.get(min(yc)) is not None:
                type_rows.append((label, group, vals))
    # dedupe keep first
    seen = set(); out = []
    for lbl, grp, vals in type_rows:
        if lbl in seen:
            continue
        seen.add(lbl); out.append((lbl, grp, vals))
    return total_row, out, sorted(yc)

t2_total_25, t2_types_25, y2_25 = parse_trends_t2_types(W25T)
t2_total_23, t2_types_23, y2_23 = parse_trends_t2_types(W23T)
chk(len(y2_25) == 24 and len(t2_types_25) == 17, "t2 17 types x 24 years", (len(t2_types_25), len(y2_25)))
chk(len(y2_23) == 22 and len(t2_types_23) == 17, "t2_23 17 types x 22 years", (len(t2_types_23), len(y2_23)))
chk(t2_total_25 == {y: t1_25["claims"][y] for y in years25}, "trends T2 total equals T1 claims all 24 years")

# ---- trends Table 5 industry experimental
def parse_trends_t5(w):
    ws = w["Table 5"]
    yc = year_cols(ws, 7, 4)
    rs = rows(ws)
    ind = {}
    total = None
    in_count = False
    for i, r in enumerate(rs, 1):
        a = str(r[0]).strip() if r and r[0] is not None else ""
        if a.startswith("Number of claims by industry"):
            in_count = True; continue
        if a.startswith("Percentage of claims by industry"):
            in_count = False; continue
        if in_count and a:
            vals = {y: num(ws.cell(i, col).value) for y, col in yc.items()}
            if a == "Total":
                total = vals
            else:
                ind[a] = vals
    return total, ind, sorted(yc)

t5_total_25, t5_ind_25, y5_25 = parse_trends_t5(W25T)
t5_total_23, t5_ind_23, y5_23 = parse_trends_t5(W23T)
IND_ORDER = [k for k in t5_ind_25.keys()]
chk(len(IND_ORDER) == 20 and "Not specified" in IND_ORDER, "t5 20 industry rows incl Not specified", IND_ORDER)
chk(len(y5_25) == 24, "t5 24 years", len(y5_25))
chk(t5_total_25 == {y: t1_25["claims"][y] for y in years25}, "trends T5 total equals T1 claims all 24 years")

# ---- year tables (5 workbooks)
def parse_year_table1(w):
    ws = w["Table 1"]
    rs = rows(ws)
    out = {"total": None, "blocks": {}, "reported_by": None}
    for r in rs[:8]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith("reported by"):
                out["reported_by"] = v.strip()
    for i, r in enumerate(rs):
        if r and isinstance(r[0], str) and r[0].strip() == "Total":
            out["total"] = {"male": num(r[2]), "female": num(r[3]), "total": num(r[4]), "pct": num(r[5]), "fte_k": num(r[6]), "rate": num(r[7])}
            break
    block_name = None
    seen_total = False
    for r in rs:
        if not r or r[0] is None:
            continue
        a = str(r[0]).strip()
        if a == "Total":
            seen_total = True
            continue
        if not seen_total:
            continue
        if a in ("Variable",) or (a.startswith("1") and len(a) < 4):
            continue
        vals = [num(r[c]) if c < len(r) else None for c in range(2, 8)]
        if all(v is None for v in vals) and (len(r) < 2 or r[1] is None):
            if a not in ("Note:", "Symbol:", "Source: Stats NZ using data from Accident Compensation Corporation") and not a.startswith(("Note", "Symbol", "Source")):
                block_name = a
                out["blocks"].setdefault(block_name, [])
            continue
        if block_name and any(v is not None for v in vals):
            label = a if len(r) < 2 or r[1] is None or str(r[1]).strip() == "" else f"{a} / {str(r[1]).strip()}"
            if a.startswith(("1 ", "2 ", "3 ", "4 ", "5 ", "6 ", "7 ", "8 ", "9 ", "10", "11", "12", "13", "14", "15", "Note")):
                continue
            out["blocks"][block_name].append({"label": label, "male": num(r[2]), "female": num(r[3]), "total": num(r[4]), "pct": num(r[5]), "fte_k": num(r[6]), "rate": num(r[7])})
    return out

def parse_year_table2(w):
    ws = w["Table 2"]
    rs = rows(ws)
    out = {"total": None, "reported_by": None, "industries": [], "types": []}
    for r in rs[:8]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith("reported by"):
                out["reported_by"] = v.strip()
    section = None
    for r in rs:
        if not r or (r[0] is None and (len(r) < 2 or r[1] is None) and (len(r) < 3 or r[2] is None)):
            continue
        a = str(r[0]).strip() if r[0] is not None else ""
        c = str(r[2]).strip() if len(r) > 2 and r[2] is not None else ""
        if a == "Total" and (len(r) < 2 or r[1] is None):
            out["total"] = {"male": num(r[3]), "female": num(r[4]), "total": num(r[5]), "pct": num(r[6]), "fte_k": num(r[7]), "rate": num(r[8])}
            continue
        if a.startswith("Industry"):
            section = "industry"; continue
        if a.startswith("Type of injury"):
            section = "type"; continue
        if section == "industry":
            if a.startswith(("1 ", "Note", "Symbol", "Source")):
                continue
            if a and (len(r) < 2 or r[1] is None) and r[6] is not None and r[2] is None:
                out["industries"].append({"label": a, "level": 1, "male": num(r[3]), "female": num(r[4]), "total": num(r[5]), "pct": num(r[6]), "fte_k": num(r[7]), "rate": num(r[8])})
            elif len(r) > 1 and r[1] is not None and str(r[1]).strip():
                out["industries"].append({"label": str(r[1]).strip(), "parent": a, "level": 2, "male": num(r[3]), "female": num(r[4]), "total": num(r[5]), "pct": num(r[6]), "fte_k": num(r[7]), "rate": num(r[8])})
        elif section == "type":
            b1 = str(r[1]).strip() if len(r) > 1 and r[1] is not None else ""
            if b1.startswith("Subtotal"):
                out["types"].append({"label": re.sub(r"\(\d+\)", "", b1).strip(), "subtotal": True, "male": num(r[3]), "female": num(r[4]), "total": num(r[5]), "pct": num(r[6])})
                continue
            lab = c if c else a
            if not lab:
                continue
            if lab.startswith(("Injury, poisoning", "Gradual onset")):
                continue
            if lab.startswith("Subtotal"):
                out["types"].append({"label": re.sub(r"\(\d+\)", "", lab).strip(), "subtotal": True, "male": num(r[3]), "female": num(r[4]), "total": num(r[5]), "pct": num(r[6])})
                continue
            if a.startswith(("1 ", "Note", "Symbol", "Source", "2 ", "3 ", "4 ", "5 ", "6 ", "7 ")) or lab.startswith(("1 ", "Note", "Symbol", "Source")):
                continue
            if lab.startswith("Other and undefined"):
                out["types"].append({"label": "Other and undefined", "group": "Other and undefined", "subtotal": False, "male": num(r[3]), "female": num(r[4]), "total": num(r[5]), "pct": num(r[6])})
                continue
            if r[5] is not None:
                out["types"].append({"label": lab, "group": a, "subtotal": False, "male": num(r[3]), "female": num(r[4]), "total": num(r[5]), "pct": num(r[6])})
    return out

def parse_year_table3(w):
    ws = w["Table 3"]
    rs = rows(ws)
    out = {"total": None, "reported_by": None, "age": [], "employment": []}
    for r in rs[:8]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith("reported by"):
                out["reported_by"] = v.strip()
    section = None
    for r in rs:
        if not r or r[0] is None:
            continue
        a = str(r[0]).strip()
        if a == "Total":
            out["total"] = {"male": num(r[2]), "female": num(r[3]), "total": num(r[4]), "pct_male": num(r[5]), "pct_female": num(r[6]), "pct_total": num(r[7]), "fte_male": num(r[8]), "fte_female": num(r[9]), "fte_total": num(r[10]), "rate_male": num(r[11]), "rate_female": num(r[12]), "rate_total": num(r[13])}
            continue
        if a.startswith("Age group"):
            section = "age"; continue
        if a.startswith("Employment status"):
            section = "emp"; continue
        if a.startswith(("1 ", "Note", "Symbol", "Source")) or a.startswith("2 "):
            continue
        if section == "age" and (len(r) < 2 or r[1] is None) and r[2] is not None:
            out["age"].append({"label": a, "male": num(r[2]), "female": num(r[3]), "total": num(r[4]), "pct_total": num(r[7]), "fte_total": num(r[10]), "rate_male": num(r[11]), "rate_female": num(r[12]), "rate_total": num(r[13])})
        if section == "emp" and (len(r) < 2 or r[1] is None) and r[2] is not None:
            out["employment"].append({"label": a, "male": num(r[2]), "female": num(r[3]), "total": num(r[4]), "pct_total": num(r[7]), "fte_total": num(r[10]), "rate_male": num(r[11]), "rate_female": num(r[12]), "rate_total": num(r[13])})
    return out

T7_BLOCK_KEYS = {
    "Sex": "sex",
    "Age group (years) at date of injury": "age",
    "Ethnic group(5)": "ethnic",
    "Geographic region(8) where injury occurred": "region",
}

def norm_t7_block(a):
    s = re.sub(r"\(\d+\)", "", a).strip()
    if s.startswith("Sex"):
        return "sex"
    if s.startswith("Age group"):
        return "age"
    if s.startswith("Ethnic group"):
        return "ethnic"
    if s.startswith("Geographic region"):
        return "region"
    if s.startswith("Industry"):
        return "industry"
    if s.startswith("Occupation"):
        return "occupation"
    return None

def parse_year_table7(w):
    ws = w["Table 7"]
    rs = rows(ws)
    out = {"total": None, "reported_by": None, "blocks": {}}
    for r in rs[:8]:
        for v in r:
            if isinstance(v, str) and v.strip().lower().startswith("reported by"):
                out["reported_by"] = v.strip()
    block = None
    for r in rs:
        if not r or r[0] is None:
            continue
        a = str(r[0]).strip()
        if a.startswith("Total"):
            out["total"] = {"count": num(r[3]), "pct": num(r[4]), "rate": num(r[5])}
            continue
        blk = norm_t7_block(a)
        if blk and (len(r) < 2 or r[1] is None) and r[3] is None:
            block = blk
            out["blocks"].setdefault(block, [])
            continue
        if block and (len(r) < 2 or r[1] is None) and r[3] is not None and not a.startswith(("1 ", "Note", "Symbol", "Source", "2 ", "3 ")):
            out["blocks"][block].append({"label": a, "count": num(r[3]), "pct": num(r[4])})
    return out

W25F23 = WB(wb("workbook_2025_final-tables-for-2023.xlsx"))
W25F24 = WB(wb("workbook_2025_final-tables-for-2024.xlsx"))
W25P25 = WB(wb("workbook_2025_provisional-tables-for-2025.xlsx"))
W23F22 = WB(wb("workbook_2023_final-tables-for-2022.xlsx"))
W23P23 = WB(wb("workbook_2023_provisional-tables-for-2023.xlsx"))

YEAR_TABLES = {
    "2025_final_2023": {"year": 2023, "status": "final", "release": "2025", "w": W25F23},
    "2025_final_2024": {"year": 2024, "status": "final", "release": "2025", "w": W25F24},
    "2025_provisional_2025": {"year": 2025, "status": "provisional", "release": "2025", "w": W25P25},
    "2023_final_2022": {"year": 2022, "status": "final", "release": "2023", "w": W23F22},
    "2023_provisional_2023": {"year": 2023, "status": "provisional", "release": "2023", "w": W23P23},
}
for k, meta in YEAR_TABLES.items():
    w = meta["w"]
    meta["t1"] = parse_year_table1(w)
    meta["t2"] = parse_year_table2(w)
    meta["t3"] = parse_year_table3(w)
    meta["t7"] = parse_year_table7(w)
    meta["reported_by"] = meta["t1"]["reported_by"]
    chk(meta["t1"]["reported_by"] == ("Reported by 20 June 2026" if meta["release"] == "2025" else "Reported by 20 June 2024"),
        f"reported_by {k}", meta["t1"]["reported_by"])

# ============================================================ 5. panels
def write_csv(name, rows_, fieldnames):
    p = S2 / name
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows_)
    return {"file": name, "rows": len(rows_), "cols": len(fieldnames), "bytes": p.stat().st_size, "sha256": sha256(p)}

PANELS = {}

# --- 1 annual_panel.csv
PANELS["annual_panel"] = write_csv("annual_panel.csv", annual, list(annual[0].keys()))

# --- 2 revisions_panel.csv
rev_fields = ["year"]
for k in REV_METRICS:
    rev_fields += [f"{k}_2023release", f"{k}_2025release", f"{k}_diff", f"{k}_pct"]
PANELS["revisions_panel"] = write_csv("revisions_panel.csv", rev_rows, rev_fields)

# --- 3 type_panel.csv
type_rows_panel = []
for lbl, grp, vals in t2_types_25:
    for y in y2_25:
        v = vals.get(y)
        tot = t2_total_25.get(y)
        type_rows_panel.append({
            "type": lbl, "group": grp, "year": y, "claims_k": v, "total_k": tot,
            "share_pct": r2(v / tot * 100) if (v is not None and tot) else None,
        })
PANELS["type_panel"] = write_csv("type_panel.csv", type_rows_panel, ["type", "group", "year", "claims_k", "total_k", "share_pct"])
chk(len(type_rows_panel) == 408, "type_panel 408 rows", len(type_rows_panel))

# --- 4 industry_experimental_panel.csv
ind_exp_rows = []
ind_sum_by_year = {}
for y in y5_25:
    s = round(sum((t5_ind_25[k].get(y) or 0) for k in IND_ORDER), 1)
    ind_sum_by_year[y] = s
    tot = t5_total_25[y]
    for k in IND_ORDER:
        v = t5_ind_25[k].get(y)
        ind_exp_rows.append({
            "year": y, "industry": k, "claims_k": v, "total_k": tot,
            "share_pct": r2(v / tot * 100) if (v is not None and tot) else None,
            "industry_sum_k": s, "sum_minus_total_k": r1(s - tot),
            "is_not_specified": 1 if k == "Not specified" else 0,
        })
PANELS["industry_experimental_panel"] = write_csv("industry_experimental_panel.csv", ind_exp_rows,
    ["year", "industry", "claims_k", "total_k", "share_pct", "industry_sum_k", "sum_minus_total_k", "is_not_specified"])
chk(len(ind_exp_rows) == 480, "industry_experimental_panel 480 rows", len(ind_exp_rows))

# --- 5 industry_2025_panel.csv (2025 provisional Table 2 Level 1, 20 rows)
t2_25p = YEAR_TABLES["2025_provisional_2025"]["t2"]
ind_l1 = [x for x in t2_25p["industries"] if x["level"] == 1]
ind_l2 = [x for x in t2_25p["industries"] if x["level"] == 2]
chk(len(ind_l1) == 20, "2025 Table 2 Level1 20 rows", len(ind_l1))
ind2025_rows = []
for x in ind_l1:
    ind2025_rows.append({
        "label": x["label"], "male": x["male"], "female": x["female"], "total": x["total"],
        "pct": x["pct"], "fte_k": x["fte_k"], "rate": x["rate"],
        "share_calc_pct": r2(x["total"] / t2_25p["total"]["total"] * 100),
        "is_not_specified": 1 if x["label"] == "Not specified" else 0,
    })
PANELS["industry_2025_panel"] = write_csv("industry_2025_panel.csv", ind2025_rows,
    ["label", "male", "female", "total", "pct", "fte_k", "rate", "share_calc_pct", "is_not_specified"])

# --- 6 breakdowns_2025_panel.csv (Table 1 six blocks + Table 3 age & employment)
t1_25p = YEAR_TABLES["2025_provisional_2025"]["t1"]
t3_25p = YEAR_TABLES["2025_provisional_2025"]["t3"]
T1_BLOCK_MAP = {
    "Ethnic group(5)": "ethnic",
    "Ethnic group(6)": "ethnic",
    "Geographic region(9) where injury occurred": "region",
    "Scene of injury": "scene",
    "Body site of injury(11)": "body_site",
    "Occupation(12)": "occupation",
    "Type of payment(13)": "payment_type",
}
bd_rows = []
t1_block_meta = {}
for blk, items in t1_25p["blocks"].items():
    key = None
    for k2, v2 in T1_BLOCK_MAP.items():
        if blk.startswith(k2.split("(")[0]):
            key = v2
    if key is None:
        key = blk
    s = round(sum(x["total"] for x in items if x.get("total") is not None), 1)
    t1_block_meta[key] = {"raw_block": blk, "items": items, "sum_k": s, "n": len(items),
                          "sum_minus_total": round(s - t1_25p["total"]["total"], 1)}
    for x in items:
        bd_rows.append({
            "source_table": "Table 1", "block": key, "label": x["label"],
            "male": x["male"], "female": x["female"], "total": x["total"], "pct": x["pct"],
            "fte_k": x["fte_k"], "rate": x["rate"],
            "block_sum_k": s, "block_minus_total_k": round(s - t1_25p["total"]["total"], 1),
        })
t3_age_sum = round(sum(x["total"] for x in t3_25p["age"] if x["total"] is not None), 1)
t3_emp_sum = round(sum(x["total"] for x in t3_25p["employment"] if x["total"] is not None), 1)
for x in t3_25p["age"]:
    bd_rows.append({
        "source_table": "Table 3", "block": "age", "label": x["label"],
        "male": x["male"], "female": x["female"], "total": x["total"], "pct": x["pct_total"],
        "fte_k": x["fte_total"], "rate": x["rate_total"],
        "block_sum_k": t3_age_sum, "block_minus_total_k": round(t3_age_sum - t3_25p["total"]["total"], 1),
    })
for x in t3_25p["employment"]:
    bd_rows.append({
        "source_table": "Table 3", "block": "employment", "label": x["label"],
        "male": x["male"], "female": x["female"], "total": x["total"], "pct": x["pct_total"],
        "fte_k": x["fte_total"], "rate": x["rate_total"],
        "block_sum_k": t3_emp_sum, "block_minus_total_k": round(t3_emp_sum - t3_25p["total"]["total"], 1),
    })
PANELS["breakdowns_2025_panel"] = write_csv("breakdowns_2025_panel.csv", bd_rows,
    ["source_table", "block", "label", "male", "female", "total", "pct", "fte_k", "rate", "block_sum_k", "block_minus_total_k"])
chk(len(bd_rows) == 63, "breakdowns_2025 63 rows (52 T1 + 11 T3)", len(bd_rows))

# --- 7 fatal_table7_panel.csv
fatal_rows = []
fatal_meta = {}
for ver in ["2025_provisional_2025", "2025_final_2024", "2025_final_2023", "2023_provisional_2023", "2023_final_2022"]:
    meta = YEAR_TABLES[ver]
    t7 = meta["t7"]
    tot = t7["total"]["count"]
    rec = {"version": ver, "target_year": meta["year"], "status": meta["status"], "release": meta["release"],
           "reported_by": t7["reported_by"], "total_count": tot, "blocks": {}}
    fatal_rows.append({
        "version_id": ver, "target_year": meta["year"], "status": meta["status"], "release": meta["release"],
        "reported_by": t7["reported_by"], "block": "Total", "label": "Total", "count": tot, "pct": t7["total"]["pct"],
        "total_count": tot, "block_sum": tot, "block_minus_total": 0, "is_not_specified": 0, "is_total": 1,
    })
    for blk in ["sex", "age", "ethnic", "region", "industry", "occupation"]:
        items = t7["blocks"].get(blk, [])
        s = sum(int(x["count"]) for x in items if x["count"] is not None)
        rec["blocks"][blk] = {"n": len(items), "sum": s, "diff": s - tot, "items": items}
        for x in items:
            fatal_rows.append({
                "version_id": ver, "target_year": meta["year"], "status": meta["status"], "release": meta["release"],
                "reported_by": t7["reported_by"], "block": blk, "label": x["label"], "count": x["count"], "pct": x["pct"],
                "total_count": tot, "block_sum": s, "block_minus_total": s - tot,
                "is_not_specified": 1 if str(x["label"]).strip() == "Not specified" else 0, "is_total": 0,
            })
    fatal_meta[ver] = rec
PANELS["fatal_table7_panel"] = write_csv("fatal_table7_panel.csv", fatal_rows,
    ["version_id", "target_year", "status", "release", "reported_by", "block", "label", "count", "pct",
     "total_count", "block_sum", "block_minus_total", "is_not_specified", "is_total"])
chk(len(fatal_rows) > 250, "fatal_table7_panel rows", len(fatal_rows))

print("panels built (except reconciliation):", len(PANELS))
print("annual 2002/2025 claims:", annual[0]["claims_k"], annual[-1]["claims_k"])
print("revisions claims:", revisions["summary"]["claims"]["details"])
print("fatal totals:", {k: v["total_count"] for k, v in fatal_meta.items()})

# ============================================================ 6. main analysis
ANNUAL_BY_YEAR = {r["year"]: r for r in annual}

def series_of(key):
    return {y: ANNUAL_BY_YEAR[y][key] for y in years25}

# ---- 6.1 trends (log-linear HC1)
trends = {}
trends["claims_2002_2025"] = ols_trend(years25, [math.log(t1_25["claims"][y]) for y in years25])
trends["rate_2002_2025"] = ols_trend(years25, [math.log(t1_25["rate"][y]) for y in years25])
trends["people_2002_2025"] = ols_trend(years25, [math.log(t1_25["people"][y]) for y in years25])
trends["entitlement_2002_2025"] = ols_trend(years25, [math.log(t1_25["entitlement"][y]) for y in years25])
trends["entitlement_rate_2002_2025"] = ols_trend(years25, [math.log(t1_25["ent_rate"][y]) for y in years25])
trends["fatal_2002_2025"] = ols_trend(years25, [math.log(t1_25["fatal"][y]) for y in years25])
trends["claims_2002_2015"] = ols_trend(list(range(2002, 2016)), [math.log(t1_25["claims"][y]) for y in range(2002, 2016)])
trends["claims_2016_2025"] = ols_trend(list(range(2016, 2026)), [math.log(t1_25["claims"][y]) for y in range(2016, 2026)])
trends["rate_2002_2015"] = ols_trend(list(range(2002, 2016)), [math.log(t1_25["rate"][y]) for y in range(2002, 2016)])
trends["rate_2016_2025"] = ols_trend(list(range(2016, 2026)), [math.log(t1_25["rate"][y]) for y in range(2016, 2026)])
trends["claims_2002_2023"] = ols_trend(list(range(2002, 2024)), [math.log(t1_25["claims"][y]) for y in range(2002, 2024)])
trends["rate_2002_2023"] = ols_trend(list(range(2002, 2024)), [math.log(t1_25["rate"][y]) for y in range(2002, 2024)])
trends["claims_2015_2025"] = ols_trend(list(range(2015, 2026)), [math.log(t1_25["claims"][y]) for y in range(2015, 2026)])
trends["rate_2015_2025"] = ols_trend(list(range(2015, 2026)), [math.log(t1_25["rate"][y]) for y in range(2015, 2026)])
trends["implied_fte_2002_2025"] = ols_trend(years25, [math.log(ANNUAL_BY_YEAR[y]["implied_fte_k"]) for y in years25])
trends["entitlement_share_calc_pp_per_year"] = ols_linear(years25, [ANNUAL_BY_YEAR[y]["entitlement_share_calc_pct"] for y in years25])

# ---- 6.2 endpoint changes
def endpoint(a, b, key):
    va = ANNUAL_BY_YEAR[a][key]; vb = ANNUAL_BY_YEAR[b][key]
    return {"from": va, "to": vb, "diff": round(vb - va, 2), "pct": pct(va, vb)}

ENDPOINTS = {}
for a, b in [(2002, 2025), (2024, 2025), (2015, 2016), (2011, 2012), (2014, 2015), (2021, 2022), (2022, 2023)]:
    ENDPOINTS[f"{a}_{b}"] = {k: endpoint(a, b, k) for k in
        ["claims_k", "rate_per_1000_fte", "people_k", "entitlement_k", "entitlement_rate",
         "entitlement_share_published_pct", "entitlement_share_calc_pct", "fatal_claims", "implied_fte_k"]}
chk(ENDPOINTS["2002_2025"]["claims_k"]["pct"] == -22.21, "claims 2002->2025 -22.21%", ENDPOINTS["2002_2025"]["claims_k"])
chk(ENDPOINTS["2002_2025"]["rate_per_1000_fte"]["pct"] == -49.35, "rate 2002->2025 -49.35%", ENDPOINTS["2002_2025"]["rate_per_1000_fte"])
chk(ENDPOINTS["2024_2025"]["claims_k"]["diff"] == -11.5, "claims 2024->2025 -11.5k", ENDPOINTS["2024_2025"]["claims_k"])
chk(ENDPOINTS["2015_2016"]["claims_k"]["pct"] == 1.85, "claims 2015->2016 +1.85%", ENDPOINTS["2015_2016"]["claims_k"])
chk(ENDPOINTS["2015_2016"]["rate_per_1000_fte"]["pct"] == -2.78, "rate 2015->2016 -2.78%", ENDPOINTS["2015_2016"]["rate_per_1000_fte"])
chk(ENDPOINTS["2015_2016"]["implied_fte_k"]["pct"] == 4.76, "implied FTE 2015->2016 +4.76%", ENDPOINTS["2015_2016"]["implied_fte_k"])
chk(ENDPOINTS["2024_2025"]["fatal_claims"]["diff"] == -12, "fatal 2024->2025 -12", ENDPOINTS["2024_2025"]["fatal_claims"])
chk(ENDPOINTS["2024_2025"]["entitlement_k"]["pct"] == -4.09, "entitlement 2024->2025 -4.09%", ENDPOINTS["2024_2025"]["entitlement_k"])

# ---- 6.3 revisions detail
rev_detail = {}
# 2023 provisional -> final
t1p23 = YEAR_TABLES["2023_provisional_2023"]["t1"]["total"]
t1f23 = YEAR_TABLES["2025_final_2023"]["t1"]["total"]
t3p23 = YEAR_TABLES["2023_provisional_2023"]["t3"]["total"]
t3f23 = YEAR_TABLES["2025_final_2023"]["t3"]["total"]
t7p23 = YEAR_TABLES["2023_provisional_2023"]["t7"]["total"]
t7f23 = YEAR_TABLES["2025_final_2023"]["t7"]["total"]
rev_detail["2023_provisional_to_final"] = {
    "claims_k": {"provisional": t1p23["total"], "final": t1f23["total"], "diff": round(t1f23["total"] - t1p23["total"], 2),
                 "pct": pct(t1p23["total"], t1f23["total"])},
    "rate": {"provisional": t1p23["rate"], "final": t1f23["rate"], "diff": round(t1f23["rate"] - t1p23["rate"], 2),
             "pct": pct(t1p23["rate"], t1f23["rate"])},
    "fte_k_published": {"provisional": t1p23["fte_k"], "final": t1f23["fte_k"], "diff": round(t1f23["fte_k"] - t1p23["fte_k"], 2),
                        "pct": pct(t1p23["fte_k"], t1f23["fte_k"])},
    "entitlement_k": {"provisional": t1_23["entitlement"][2023], "final": t1_25["entitlement"][2023],
                      "diff": round(t1_25["entitlement"][2023] - t1_23["entitlement"][2023], 2),
                      "pct": pct(t1_23["entitlement"][2023], t1_25["entitlement"][2023])},
    "entitlement_rate": {"provisional": t1_23["ent_rate"][2023], "final": t1_25["ent_rate"][2023]},
    "entitlement_share_published": {"provisional": t1_23["ent_share"][2023], "final": t1_25["ent_share"][2023]},
    "fatal_claims_t7": {"provisional": t7p23["count"], "final": t7f23["count"], "diff": t7f23["count"] - t7p23["count"],
                        "pct": pct(t7p23["count"], t7f23["count"])},
    "fatal_claims_trends": {"provisional": t1_23["fatal"][2023], "final": t1_25["fatal"][2023],
                            "diff": t1_25["fatal"][2023] - t1_23["fatal"][2023],
                            "pct": pct(t1_23["fatal"][2023], t1_25["fatal"][2023])},
    "people_k": {"provisional": t1_23["people"][2023], "final": t1_25["people"][2023],
                 "diff": round(t1_25["people"][2023] - t1_23["people"][2023], 2)},
}
chk(rev_detail["2023_provisional_to_final"]["claims_k"]["diff"] == 2.1, "2023 claims +2.1k", rev_detail["2023_provisional_to_final"]["claims_k"])
chk(rev_detail["2023_provisional_to_final"]["claims_k"]["pct"] == 0.93, "2023 claims +0.93%", rev_detail["2023_provisional_to_final"]["claims_k"])
chk(rev_detail["2023_provisional_to_final"]["entitlement_k"]["pct"] == 9.03, "2023 entitlement +9.03%", rev_detail["2023_provisional_to_final"]["entitlement_k"])
chk(rev_detail["2023_provisional_to_final"]["fatal_claims_t7"]["pct"] == 55.56, "2023 fatal 54->84 +55.56%", rev_detail["2023_provisional_to_final"]["fatal_claims_t7"])
chk(rev_detail["2023_provisional_to_final"]["rate"]["pct"] == 2.33, "2023 rate 86->88 +2.33%", rev_detail["2023_provisional_to_final"]["rate"])
chk(rev_detail["2023_provisional_to_final"]["fte_k_published"]["pct"] == -1.03, "2023 FTE 2627->2600 -1.03%", rev_detail["2023_provisional_to_final"]["fte_k_published"])

# 2022 final in 2023 release vs 2025 release trends
rev_detail["2022_final_re_revision"] = {
    k: {"2023release": t1_23[k][2022], "2025release": t1_25[k][2022],
        "diff": round(t1_25[k][2022] - t1_23[k][2022], 2),
        "pct": pct(t1_23[k][2022], t1_25[k][2022]) if k != "rate" else None}
    for k in ["claims", "rate", "people", "entitlement", "ent_rate", "ent_share", "fatal"]
}
chk(rev_detail["2022_final_re_revision"]["claims"]["diff"] == -1.1, "2022 claims -1.1k", rev_detail["2022_final_re_revision"]["claims"])
chk(rev_detail["2022_final_re_revision"]["fatal"]["diff"] == 3.0, "2022 fatal 81->84", rev_detail["2022_final_re_revision"]["fatal"])

# type revisions (trends Table 2 overlap 2002-2023)
t25_map = {lbl: vals for lbl, grp, vals in t2_types_25}
t23_map = {lbl: vals for lbl, grp, vals in t2_types_23}
type_cells = 0; type_diffs = []
for lbl in [x[0] for x in t2_types_25]:
    if lbl not in t23_map:
        continue
    for y in years23:
        a = t23_map[lbl].get(y); b = t25_map[lbl].get(y)
        if a is None or b is None:
            continue
        type_cells += 1
        if abs(b - a) > 1e-9:
            type_diffs.append({"type": lbl, "year": y, "old": a, "new": b, "diff": round(b - a, 2)})
chk(type_cells == 374, "type overlap cells 374", type_cells)
chk(len(type_diffs) == 24, "type cells differing 24", len(type_diffs))
rev_detail["type_revisions"] = {
    "overlap_cells": type_cells, "n_diff": len(type_diffs),
    "min_year_changed": min(x["year"] for x in type_diffs), "max_year_changed": max(x["year"] for x in type_diffs),
    "cells": type_diffs,
    "largest": sorted(type_diffs, key=lambda x: -abs(x["diff"]))[:5],
}
chk(max(x["year"] for x in type_diffs) == 2023 and min(x["year"] for x in type_diffs) >= 2018, "type diffs concentrated 2018-2023",
    (min(x["year"] for x in type_diffs), max(x["year"] for x in type_diffs)))
soft23 = next(x for x in type_diffs if x["type"] == "Soft tissue injury" and x["year"] == 2023)
chk(soft23["old"] == 146.5 and soft23["new"] == 149.2 and soft23["diff"] == 2.7,
    "soft tissue 2023 146.5->149.2 (+2.7); stage1 brief had direction reversed", soft23)

# ---- 6.4 type anomaly (Other and undefined)
other_undef = []
for y in years25:
    v = t25_map["Other and undefined"].get(y)
    tot = t2_total_25.get(y)
    other_undef.append({"year": y, "other_undefined_k": v, "total_k": tot, "share_pct": r2(v / tot * 100) if v is not None and tot else None})
ou_by_year = {x["year"]: x for x in other_undef}
base2011 = ou_by_year[2011]["share_pct"]
base2015 = ou_by_year[2015]["share_pct"]
tot_1214 = sum(ou_by_year[y]["total_k"] for y in (2012, 2013, 2014))
ou_1214 = sum(ou_by_year[y]["other_undefined_k"] for y in (2012, 2013, 2014))
exp_1214_2011 = tot_1214 * base2011 / 100
exp_1214_2015 = tot_1214 * base2015 / 100
type_anomaly = {
    "series": other_undef,
    "key_years": {str(y): ou_by_year[y] for y in (2011, 2012, 2013, 2014, 2015, 2024, 2025)},
    "baseline_2011_share_pct": base2011,
    "baseline_2015_share_pct": base2015,
    "total_2012_2014_k": round(tot_1214, 1),
    "other_undefined_2012_2014_k": round(ou_1214, 1),
    "expected_2012_2014_at_2011_share_k": round(exp_1214_2011, 1),
    "excess_2012_2014_vs_2011_k": round(ou_1214 - exp_1214_2011, 1),
    "excess_2012_2014_vs_2011_pct_of_observed": round((ou_1214 - exp_1214_2011) / ou_1214 * 100, 1),
    "expected_2012_2014_at_2015_share_k": round(exp_1214_2015, 1),
    "excess_2012_2014_vs_2015_k": round(ou_1214 - exp_1214_2015, 1),
    "peak_year": max(other_undef, key=lambda x: x["other_undefined_k"])["year"],
    "top5_2025": sorted([{"type": lbl, "claims_k": t25_map[lbl][2025], "share_pct": r2(t25_map[lbl][2025] / t2_total_25[2025] * 100)}
                         for lbl in t25_map], key=lambda x: -x["claims_k"])[:5],
}
chk(ou_by_year[2011]["share_pct"] == 3.31, "2011 Other share 3.31%", ou_by_year[2011])
chk(ou_by_year[2012]["share_pct"] == 16.22 and ou_by_year[2013]["share_pct"] == 16.20 and ou_by_year[2014]["share_pct"] == 16.54,
    "2012-2014 shares 16.22/16.20/16.54", [ou_by_year[y] for y in (2012, 2013, 2014)])
chk(ou_by_year[2015]["share_pct"] == 4.11 and ou_by_year[2025]["share_pct"] == 4.53, "2015 4.11%, 2025 4.53%", (ou_by_year[2015], ou_by_year[2025]))
chk(type_anomaly["peak_year"] == 2014, "peak year 2014", type_anomaly["peak_year"])
chk(type_anomaly["excess_2012_2014_vs_2011_k"] == 84.2, "excess 84.2k", type_anomaly["excess_2012_2014_vs_2011_k"])

# ---- 6.5 denominator break
denominator = {
    "2015_2016": {
        "claims_pct": pct(t1_25["claims"][2015], t1_25["claims"][2016]),
        "rate_pct": pct(t1_25["rate"][2015], t1_25["rate"][2016]),
        "implied_fte_k_2015": ANNUAL_BY_YEAR[2015]["implied_fte_k"],
        "implied_fte_k_2016": ANNUAL_BY_YEAR[2016]["implied_fte_k"],
        "implied_fte_pct": pct(ANNUAL_BY_YEAR[2015]["implied_fte_k"], ANNUAL_BY_YEAR[2016]["implied_fte_k"]),
        "claims_diff_k": round(t1_25["claims"][2016] - t1_25["claims"][2015], 1),
        "note": "claims rise while published incidence rate falls; HLFS redevelopment flagged in trends Table 1 note 3",
    },
    "2024_2025": {
        "claims_pct": pct(t1_25["claims"][2024], t1_25["claims"][2025]),
        "rate_pct": pct(t1_25["rate"][2024], t1_25["rate"][2025]),
        "implied_fte_pct": pct(ANNUAL_BY_YEAR[2024]["implied_fte_k"], ANNUAL_BY_YEAR[2025]["implied_fte_k"]),
        "published_fte_k_2024": YEAR_TABLES["2025_final_2024"]["t1"]["total"]["fte_k"],
        "published_fte_k_2025": YEAR_TABLES["2025_provisional_2025"]["t1"]["total"]["fte_k"],
        "published_fte_pct": pct(YEAR_TABLES["2025_final_2024"]["t1"]["total"]["fte_k"], YEAR_TABLES["2025_provisional_2025"]["t1"]["total"]["fte_k"]),
        "note": "claims and rate falls of similar size; implied FTE fall smaller than published FTE fall because implied FTE is derived from rounded rate",
    },
    "published_vs_implied_fte": {},
}
for y, ver in [(2023, "2025_final_2023"), (2024, "2025_final_2024"), (2025, "2025_provisional_2025")]:
    pub = YEAR_TABLES[ver]["t1"]["total"]["fte_k"]
    imp = ANNUAL_BY_YEAR[y]["implied_fte_k"]
    denominator["published_vs_implied_fte"][str(y)] = {
        "published_fte_k": pub, "implied_fte_k": imp, "diff_k": round(pub - imp, 1),
        "pct_diff": round((pub - imp) / imp * 100, 2),
        "published_rate": t1_25["rate"][y],
        "rate_from_published_fte": round(t1_25["claims"][y] / pub * 1000, 2),
    }
chk(denominator["2015_2016"]["claims_pct"] == 1.85 and denominator["2015_2016"]["rate_pct"] == -2.78,
    "2016 opposite direction", denominator["2015_2016"])
chk(abs(denominator["2015_2016"]["implied_fte_pct"] - 4.76) <= 0.01, "2016 implied FTE +4.76%", denominator["2015_2016"]["implied_fte_pct"])
chk(denominator["2024_2025"]["published_fte_pct"] == -0.93, "published FTE 2024->2025 -0.93%", denominator["2024_2025"]["published_fte_pct"])
rate_rev_vs_claims = []
for y in range(2018, 2024):
    cd = next((d for yy, d in revisions["summary"]["claims"]["details"] if yy == y), 0)
    rd = next((d for yy, d in revisions["summary"]["rate"]["details"] if yy == y), 0)
    old_imp = t1_23["claims"][y] / t1_23["rate"][y] * 1000
    new_imp = t1_25["claims"][y] / t1_25["rate"][y] * 1000
    rate_rev_vs_claims.append({
        "year": y, "claims_diff_k": cd, "rate_diff": rd,
        "implied_fte_2023release": r1(old_imp), "implied_fte_2025release": r1(new_imp),
        "implied_fte_pct_change": pct(old_imp, new_imp),
        "note": "both numerator and denominator changed between releases; not decomposable",
    })
denominator["rate_revisions_vs_claims"] = rate_rev_vs_claims

# ---- 6.6 industry
not_spec_series = []
for y in years25:
    v = t5_ind_25["Not specified"].get(y)
    tot = t5_total_25[y]
    not_spec_series.append({"year": y, "not_specified_k": v, "total_k": tot, "share_pct": r2(v / tot * 100) if v is not None and tot else None})
ns_by_year = {x["year"]: x for x in not_spec_series}
admin = {y: t5_ind_25["Administrative and support services"].get(y) for y in years25}
admin_share = {y: r2(v / t5_total_25[y] * 100) for y, v in admin.items() if v is not None}
dup_check = {}
for y in range(2002, 2007):
    dup_check[str(y)] = {
        "health_care": t5_ind_25["Health care and social assistance"].get(y),
        "arts": t5_ind_25["Arts and recreation services"].get(y),
        "other": t5_ind_25["Other services"].get(y),
        "all_equal": t5_ind_25["Health care and social assistance"].get(y) == t5_ind_25["Arts and recreation services"].get(y) == t5_ind_25["Other services"].get(y),
    }
chk(all(v["all_equal"] for v in dup_check.values()), "2002-2006 three rows identical", dup_check)
chk(t5_ind_25["Arts and recreation services"].get(2007) == 0.0 and t5_ind_25["Other services"].get(2007) == 0.0 and t5_ind_25["Health care and social assistance"].get(2007) == 6.2,
    "2007 arts/other 0.0 and health 6.2", [t5_ind_25[k].get(2007) for k in ["Health care and social assistance", "Arts and recreation services", "Other services"]])
sum_minus_total = {str(y): r1(ind_sum_by_year[y] - t5_total_25[y]) for y in years25}
industry = {
    "not_specified_series": not_spec_series,
    "key_years_share_pct": {str(y): ns_by_year[y]["share_pct"] for y in (2002, 2004, 2007, 2009, 2011, 2012, 2013, 2014, 2015, 2019, 2020, 2022, 2023, 2024, 2025)},
    "admin_support": {
        "values_k": {str(y): admin[y] for y in years25},
        "share_pct": {str(y): admin_share[y] for y in years25},
        "change_2021_2022_pct": pct(admin[2021], admin[2022]),
        "change_2021_2025_pct": pct(admin[2021], admin[2025]),
        "change_2019_2021_pct": pct(admin[2019], admin[2021]),
    },
    "sum_minus_total_k": sum_minus_total,
    "duplicate_rows_2002_2006": dup_check,
    "excess_2002_2006_k": round(sum(ind_sum_by_year[y] - t5_total_25[y] for y in range(2002, 2007)), 1),
    "max_abs_excess_2007_2025": max(abs(ind_sum_by_year[y] - t5_total_25[y]) for y in range(2007, 2026)),
    "industry_2025_table2": {
        "total": t2_25p["total"],
        "n_level1": len(ind_l1),
        "sum_level1_k": r1(sum(x["total"] for x in ind_l1)),
        "sum_level1_minus_total": r1(sum(x["total"] for x in ind_l1) - t2_25p["total"]["total"]),
        "not_specified": next(x for x in ind_l1 if x["label"] == "Not specified"),
        "not_specified_share_calc_pct": r2(next(x for x in ind_l1 if x["label"] == "Not specified")["total"] / t2_25p["total"]["total"] * 100),
        "top5_by_total": sorted([{"label": x["label"], "total": x["total"], "share_pct": r2(x["total"] / t2_25p["total"]["total"] * 100)} for x in ind_l1], key=lambda z: -z["total"])[:5],
        "top5_by_rate": sorted([{"label": x["label"], "rate": x["rate"], "total": x["total"]} for x in ind_l1 if x["rate"] is not None], key=lambda z: -z["rate"])[:5],
        "lowest3_by_rate": sorted([{"label": x["label"], "rate": x["rate"], "total": x["total"]} for x in ind_l1 if x["rate"] is not None], key=lambda z: z["rate"])[:3],
    },
}
chk(industry["admin_support"]["change_2021_2022_pct"] == 159.46, "admin 2021->2022 +159.46%", industry["admin_support"]["change_2021_2022_pct"])
chk(industry["admin_support"]["change_2021_2025_pct"] == 91.89, "admin 2021->2025 +91.89%", industry["admin_support"]["change_2021_2025_pct"])
chk(ns_by_year[2009]["share_pct"] == 16.18 and ns_by_year[2012]["share_pct"] == 8.21 and ns_by_year[2025]["share_pct"] == 14.53,
    "Not specified shares key years", [ns_by_year[y]["share_pct"] for y in (2009, 2012, 2025)])
chk(industry["excess_2002_2006_k"] == 62.5, "2002-2006 excess sum 62.5k", industry["excess_2002_2006_k"])
chk(industry["max_abs_excess_2007_2025"] <= 0.3 + 1e-9, "2007-2025 excess <=0.3k", industry["max_abs_excess_2007_2025"])
chk(industry["industry_2025_table2"]["n_level1"] == 20 and industry["industry_2025_table2"]["sum_level1_k"] == 201.1,
    "2025 T2 L1 sum 201.1", industry["industry_2025_table2"]["sum_level1_k"])
chk(industry["industry_2025_table2"]["not_specified_share_calc_pct"] == 14.53, "2025 T2 NS share 14.53%", industry["industry_2025_table2"]["not_specified_share_calc_pct"])

# ---- 6.7 reconciliation checks
def block_sum(block, field="total"):
    return r1(sum(x[field] for x in block if x.get(field) is not None))

t1_25_tot = t1_25p["total"]["total"]
t1_blocks = {}
for key, meta in t1_block_meta.items():
    t1_blocks[key] = {"n": meta["n"], "sum_k": meta["sum_k"], "minus_total": meta["sum_minus_total"], "items": meta["items"]}

# Table 2 2025 type structure
t2_types_25p = t2_25p["types"]
type_subtotals = {x["label"]: x["total"] for x in t2_types_25p if x["subtotal"]}
type_details = [x for x in t2_types_25p if not x["subtotal"]]
type_detail_sum = r1(sum(x["total"] for x in type_details if x["total"] is not None))
type_subtotal_sum = r1(sum(type_subtotals.values()))
type_total_sum = r1(type_subtotal_sum + next(x["total"] for x in type_details if x["label"] == "Other and undefined"))
chk(type_total_sum == 201.0, "T2 2025 subtotals + other = 201.0", (type_subtotal_sum, type_total_sum))

# Table 3 2025
t3_age_sum = r1(sum(x["total"] for x in t3_25p["age"] if x["total"] is not None))
t3_emp_sum = r1(sum(x["total"] for x in t3_25p["employment"] if x["total"] is not None))

# fatal block sums and ratios
fatal_checks = {}
for ver in ["2025_provisional_2025", "2025_final_2024", "2025_final_2023", "2023_provisional_2023", "2023_final_2022"]:
    fm = fatal_meta[ver]
    tot = fm["total_count"]
    rec = {"total": tot, "blocks": {}}
    for blk, bm in fm["blocks"].items():
        rec["blocks"][blk] = {"sum": bm["sum"], "diff": bm["diff"], "n_items": bm["n"]}
    # not specified counts for industry & occupation
    for blk in ["industry", "occupation"]:
        ns = next((x for x in fm["blocks"][blk]["items"] if x["label"] == "Not specified"), None)
        rec[f"{blk}_not_specified"] = {"count": ns["count"], "pct_printed": ns["pct"],
                                       "pct_of_total_calc": r1(ns["count"] / tot * 100)} if ns else None
    # male share
    male = next((x for x in fm["blocks"]["sex"]["items"] if x["label"] == "Male"), None)
    female = next((x for x in fm["blocks"]["sex"]["items"] if x["label"] == "Female"), None)
    rec["male"] = male; rec["female"] = female
    fatal_checks[ver] = rec

chk(fatal_checks["2025_provisional_2025"]["total"] == 57 and fatal_checks["2025_final_2024"]["total"] == 69
    and fatal_checks["2025_final_2023"]["total"] == 84 and fatal_checks["2023_provisional_2023"]["total"] == 54
    and fatal_checks["2023_final_2022"]["total"] == 81, "fatal totals 57/69/84/54/81",
    {k: v["total"] for k, v in fatal_checks.items()})
chk(fatal_checks["2025_provisional_2025"]["blocks"]["industry"]["sum"] == 54 and fatal_checks["2025_provisional_2025"]["blocks"]["occupation"]["sum"] == 63,
    "2025 industry 54 occupation 63", fatal_checks["2025_provisional_2025"]["blocks"])
chk(fatal_checks["2025_final_2024"]["blocks"]["sex"]["sum"] == 72 and fatal_checks["2025_final_2024"]["male"]["pct"] == 104,
    "2024 male 72 (104%) vs total 69", fatal_checks["2025_final_2024"]["male"])
chk(fatal_checks["2025_final_2023"]["blocks"]["sex"]["sum"] == 87, "2023 final sex sum 87 vs 84", fatal_checks["2025_final_2023"]["blocks"]["sex"])
chk(fatal_checks["2025_provisional_2025"]["industry_not_specified"]["count"] == 27 and fatal_checks["2025_provisional_2025"]["occupation_not_specified"]["count"] == 36,
    "2025 NS industry 27 occupation 36", (fatal_checks["2025_provisional_2025"]["industry_not_specified"], fatal_checks["2025_provisional_2025"]["occupation_not_specified"]))

# sum(20 industries) in Table 5 2025 vs Table 2 2025
t2_l1_map = {x["label"]: x["total"] for x in ind_l1}
t5_2025_map = {k: t5_ind_25[k].get(2025) for k in IND_ORDER}
ind_2025_match = [{"industry": k, "table5_2025": t5_2025_map[k], "table2_2025": t2_l1_map.get(k),
                   "match": t5_2025_map[k] == t2_l1_map.get(k)} for k in IND_ORDER]
n_ind_match = sum(1 for x in ind_2025_match if x["match"])
chk(n_ind_match == 20, "T5 2025 vs T2 2025 all 20 industries match", [x for x in ind_2025_match if not x["match"]])

# Table 5 vs Table 2 industry overlap 2009-2025 from trends T2 industry section
def parse_trends_t2_industry(w):
    ws = w["Table 2"]
    yc = year_cols(ws, 8, 4)
    rs = rows(ws)
    out = {}
    in_ind = False
    for i, r in enumerate(rs, 1):
        a = str(r[0]).strip() if r and r[0] is not None else ""
        c = str(r[2]).strip() if r and len(r) > 2 and r[2] is not None else ""
        if a.startswith("Industry"):
            in_ind = True; continue
        if not in_ind:
            continue
        if a.startswith(("1 ", "Note", "Symbol", "Source")):
            continue
        if a and (c == "") and (len(r) < 2 or r[1] is None):
            label = re.sub(r"\(\d+\)\s*$", "", a).strip()
            vals = {y: num(ws.cell(i, col).value) for y, col in yc.items()}
            if any(v is not None for v in vals.values()) and label not in out:
                out[label] = vals
    return out

t2_ind_25 = parse_trends_t2_industry(W25T)
t5_vs_t2_cells = 0; t5_vs_t2_mismatch = []
for k in IND_ORDER:
    for y in range(2009, 2026):
        a = t5_ind_25[k].get(y); b = t2_ind_25.get(k, {}).get(y)
        if a is None or b is None:
            continue
        t5_vs_t2_cells += 1
        if a != b:
            t5_vs_t2_mismatch.append({"industry": k, "year": y, "table5": a, "table2": b})
chk(t5_vs_t2_cells == 17 * 20, "T5 vs T2 overlap 340 cells", t5_vs_t2_cells)
chk(len(t5_vs_t2_mismatch) == 0, "T5 vs T2 2009-2025 all equal", t5_vs_t2_mismatch[:5])

print("main analysis part 1 ok")
print("trends claims/rate 2002-2025:", trends["claims_2002_2025"], trends["rate_2002_2025"])
print("type anomaly:", {k: v for k, v in type_anomaly.items() if k not in ("series", "top5_2025")})
print("fatal checks 2025:", fatal_checks["2025_provisional_2025"]["blocks"])
print("fatal checks 2022:", fatal_checks["2023_final_2022"]["blocks"])
print("t1 blocks:", {k: {"sum": v["sum_k"], "minus": v["minus_total"]} for k, v in t1_blocks.items()})

# ============================================================ 7. text snapshots & documents
def page_unwrap(t):
    s = t.replace("\\/", "/").replace('\\"', '"').replace("\\n", "<br>")
    return html.unescape(html.unescape(s))

p25_raw = (S2_CACHE / "page_2025_release.html").read_text(encoding="utf-8", errors="ignore")
p24_raw = (S2_CACHE / "page_2024_release_withdrawn.html").read_text(encoding="utf-8", errors="ignore")
p23_raw = (S2_CACHE / "page_2023_release_archive.html").read_text(encoding="utf-8", errors="ignore")
sioi_raw = (S2_CACHE / "page_sioi_2025_release.html").read_text(encoding="utf-8", errors="ignore")
u25 = page_unwrap(p25_raw); u24 = page_unwrap(p24_raw); u23 = page_unwrap(p23_raw); usioi = page_unwrap(sioi_raw)
dq = (S2_CACHE / "datainfo_data_quality_general.md").read_text(encoding="utf-8")
dc = (S2_CACHE / "datainfo_wri_2025_datacollection.md").read_text(encoding="utf-8")
concept = (S2_CACHE / "datainfo_wri_concept.md").read_text(encoding="utf-8")
ds = (S2_CACHE / "datainfo_wri_2025_dataset.md").read_text(encoding="utf-8")
scoop = (S2_CACHE / "scoop_sioi_2025_correction.md").read_text(encoding="utf-8")

# ---- 7.1 release events and document conflicts
release_events = {
    "2025_release": {
        "published": "2026-09-23 10:45:00",
        "contains": "provisional statistics for work-related claims for injuries in the 2025 calendar year; updated statistics for 2024 and 2023",
        "next_release": "Injury statistics - work-related claims: 2026 will be released in September 2027",
        "page_tokens": {t: (t in u25) for t in [
            "A total of 201,000 work-related claims were made in 2025 (down 11,500 from 2024)",
            "This release contains provisional statistics for work-related claims for injuries in the 2025 calendar year",
            "will be released in September 2027"]},
    },
    "2024_release_withdrawn": {
        "page_date": "2025-10-17 10:45:00",
        "notice_date": "23 September 2026",
        "notice": "We have removed the Excel tables and key facts from this page because of errors in the data. See Injury statistics - work-related claims: 2025 for the corrected data, which are now included in the final tables for 2024, updated trend data, and the final tables for 2023.",
        "no_xlsx_links": (".xlsx" not in p24_raw and "Download-data" not in p24_raw),
        "residual_next_release_sentence": ("will be released in September 2026" in u24),
        "tokens": {t: (t in u24) for t in [
            "removed the Excel tables and key facts from this page because of errors in the data",
            "23 September 2026", "corrected data",
            "final tables for 2024, updated trend data, and the final tables for 2023",
            "will be released in September 2026"]},
        "quantification": "original 2024 release workbooks are unavailable; error magnitude, affected indicators and direction cannot be derived from the official page",
    },
    "2023_release_archive": {
        "published": "2024-09-24 10:45:00",
        "contains": "provisional statistics for work-related claims for injuries in the 2023 calendar year; final statistics for 2022",
        "tokens": {t: (t in u23) for t in [
            "A total of 226,600 work-related injury claims were made in 2023 (up 1,200 from 2022)",
            "was 86 claims per 1,000 full-time equivalent employees",
            "This is the lowest rate since the start of the series in 2002",
            "There were 43,200 work-related injury claims involving entitlement payments in 2023, the same number as in 2022",
            "The total number of fatal work-related injury claims in 2023 was 54",
            "down from 81 in 2022",
            "This is the lowest number of fatal claims in a single year since the start of the series in 2002",
            "Trades workers had the highest number of claims by occupation in 2023, with 39,000 claims"]},
    },
    "reporting_cutoff_conflict": {
        "workbook_year_tables": "Reported by 20 June 2026",
        "trends_table1_note2": "Claims are only included if they had been accepted and reported by 20 June 2026",
        "datainfo_2025_data_collection": "Both these are as reported by 28 July 2026",
        "datainfo_data_quality_general": "accepted by 20 June 2025; reference period says provisional 2024 and final 2023; as reported by 20 June 2025",
        "distinct_dates": ["2025-06-20", "2026-06-20", "2026-07-28"],
        "resolution": "not resolved by official explanation; both 20 June 2026 and 28 July 2026 retained, no single date chosen",
    },
    "datainfo_historical_errors": {
        "aep_from_2015": ("Before 2015 we excluded them because of data quality issues" in dq),
        "aep_overcount_2_6_pct": ("over counted by approximately 2.6% on average each year" in dq),
        "aep_overcount_releases": ["2014 (2015-10-15)", "2015 (2016-11-28)", "2016 (2017-08-31)"],
        "aep_corrected_in_2017_release": ("2017 release" in dq),
        "aep_type_2012_14": ("categorised as 'Other and undefined' for 2012-14" in dq),
        "aep_body_site_2012_15": ("categorised as 'Unobtainable' for 2012-15" in dq),
        "ed_under_3h_excluded": ("Treatment lasting less than three hours" in dq),
        "occupation_rates_unavailable": ("Occupation incidence rates are not available" in concept),
        "industry_below_l1_not_recommended": ("Level 1 ANZSIC" in dq),
        "hlfs_redeveloped_2016": ("In 2016, the HLFS was redeveloped" in dq),
        "hlfs_rebase_2025_07_02": ("On 2 July 2025, the HLFS underwent a population rebase" in dq),
        "rates_revised_back_to_2018": ("revisions to incidence rates back to 2018" in dq),
        "percentages_from_unrounded_except_fatal": ("percentages for fatal claims, which are calculated from rounded data" in dq),
        "random_rounding_base_3": ("random rounding to base 3" in dq),
        "nonfatal_rounded_hundred": ("rounded to the nearest hundred" in dq),
    },
    "sioi_context": {
        "release_date": "2026-11-25",
        "tokens": {t: (t in usioi) for t in [
            "undercounted by 12", "undercounted by 17",
            "2023 and 2024 releases have been removed",
            "modernised data processing system for injury statistics",
            "incorrect in the legacy system"]},
        "scoop_tokens": {t: (t in scoop) for t in ["undercounted by 12", "undercounted by 17", "2023 and 2024 releases have been removed"]},
        "boundary": "SIOI and WRC are separate products with different denominators, outcomes and release cycles; the 2023/2024 SIOI undercounts are context only and not an estimate of WRC error magnitude",
    },
}
chk(all(release_events["2025_release"]["page_tokens"].values()), "2025 page tokens", release_events["2025_release"]["page_tokens"])
chk(all(release_events["2024_release_withdrawn"]["tokens"].values()) and release_events["2024_release_withdrawn"]["no_xlsx_links"],
    "2024 withdrawn page tokens and no xlsx", release_events["2024_release_withdrawn"])
chk(all(release_events["2023_release_archive"]["tokens"].values()), "2023 page tokens", release_events["2023_release_archive"]["tokens"])
chk(all(release_events["sioi_context"]["tokens"].values()), "SIOI tokens", release_events["sioi_context"]["tokens"])
chk(all(release_events["sioi_context"]["scoop_tokens"].values()), "Scoop tokens", release_events["sioi_context"]["scoop_tokens"])
chk("as reported by 28 July 2026" in dc, "DataInfo+ 28 July 2026", "dc")
chk("accepted by 20 June 2025" in dq and "provisional statistics for work-related claims for injuries in the 2024 calendar year" in dq,
    "DataInfo+ stale reference period", "dq")
chk("Reported by 20 June 2026" == t1_25p["reported_by"], "workbook reported_by 20 June 2026", t1_25p["reported_by"])
chk(all(v["reported_by"] == "Reported by 20 June 2026" for v in [t1_25p, YEAR_TABLES["2025_final_2024"]["t1"], YEAR_TABLES["2025_final_2023"]["t1"]]),
    "all 2025 year tables reported by 20 June 2026")
chk(all(v for v in release_events["datainfo_historical_errors"].values() if isinstance(v, bool)), "DataInfo+ historical error tokens",
    {k: v for k, v in release_events["datainfo_historical_errors"].items() if isinstance(v, bool) and not v})

# ============================================================ 8. robustness
robustness = {}

# S1: 2023 release trends replace 2025 release for 2002-2023
s1_claims_23 = ols_trend(list(range(2002, 2024)), [math.log(t1_23["claims"][y]) for y in range(2002, 2024)])
s1_rate_23 = ols_trend(list(range(2002, 2024)), [math.log(t1_23["rate"][y]) for y in range(2002, 2024)])
s1_claims_25 = trends["claims_2002_2023"]
s1_rate_25 = trends["rate_2002_2023"]
robustness["S1_2023_release_series_2002_2023"] = {
    "purpose": "check whether pre-2024 conclusions depend on using the 2025 release series",
    "claims_trend_2025release": s1_claims_25, "claims_trend_2023release": s1_claims_23,
    "rate_trend_2025release": s1_rate_25, "rate_trend_2023release": s1_rate_23,
    "claims_2023_2025release_k": t1_25["claims"][2023], "claims_2023_2023release_k": t1_23["claims"][2023],
    "rate_2023_2025release": t1_25["rate"][2023], "rate_2023_2023release": t1_23["rate"][2023],
    "endpoint_2002_2023_claims_pct_2025release": pct(t1_25["claims"][2002], t1_25["claims"][2023]),
    "endpoint_2002_2023_claims_pct_2023release": pct(t1_23["claims"][2002], t1_23["claims"][2023]),
    "direction_same": (s1_claims_23["annual_pct_change"] < 0) == (s1_claims_25["annual_pct_change"] < 0)
                       and (s1_rate_23["annual_pct_change"] < 0) == (s1_rate_25["annual_pct_change"] < 0),
}
chk(robustness["S1_2023_release_series_2002_2023"]["direction_same"], "S1 direction same", robustness["S1_2023_release_series_2002_2023"])

# S2: exclude 2020-2021
y_wo_covid = [y for y in years25 if y not in (2020, 2021)]
robustness["S2_exclude_2020_2021"] = {
    "purpose": "check whether pandemic years drive the 2002-2025 trends",
    "years_n": len(y_wo_covid),
    "claims_trend": ols_trend(y_wo_covid, [math.log(t1_25["claims"][y]) for y in y_wo_covid]),
    "rate_trend": ols_trend(y_wo_covid, [math.log(t1_25["rate"][y]) for y in y_wo_covid]),
    "claims_full_trend": trends["claims_2002_2025"], "rate_full_trend": trends["rate_2002_2025"],
    "direction_same": True,
}
chk(robustness["S2_exclude_2020_2021"]["claims_trend"]["annual_pct_change"] < 0 and robustness["S2_exclude_2020_2021"]["rate_trend"]["annual_pct_change"] < 0,
    "S2 negative direction", robustness["S2_exclude_2020_2021"])

# S3: exclude 2012-2014 type anomaly years
share_clean_rows = [(y, ou_by_year[y]["share_pct"]) for y in years25 if y not in (2012, 2013, 2014)]
share_clean = [v for _, v in share_clean_rows]
min_row = min(share_clean_rows, key=lambda x: x[1])
max_row = max(share_clean_rows, key=lambda x: x[1])
robustness["S3_exclude_2012_2014_type_anomaly"] = {
    "purpose": "check whether the Other and undefined share outside 2012-2014 stays near the pre-break level",
    "share_2011_pct": base2011, "share_2015_pct": base2015, "share_2025_pct": ou_by_year[2025]["share_pct"],
    "share_excluding_2012_2014_min_pct": min_row[1], "share_excluding_2012_2014_min_year": min_row[0],
    "share_excluding_2012_2014_max_pct": max_row[1], "share_excluding_2012_2014_max_year": max_row[0],
    "mean_share_excluding_2012_2014_pct": r2(sum(share_clean) / len(share_clean)),
    "mean_share_all_24_yrs_pct": r2(sum(ou_by_year[y]["share_pct"] for y in years25) / 24),
    "excess_2012_2014_vs_2011_k": type_anomaly["excess_2012_2014_vs_2011_k"],
    "excess_2012_2014_vs_2015_k": type_anomaly["excess_2012_2014_vs_2015_k"],
    "conclusion": f"outside 2012-2014 the share stays between {min_row[1]}% ({min_row[0]}) and {max_row[1]}% ({max_row[0]})",
}
chk(robustness["S3_exclude_2012_2014_type_anomaly"]["share_excluding_2012_2014_max_pct"] <= 5.0,
    "S3 clean share max <=5.0", robustness["S3_exclude_2012_2014_type_anomaly"]["share_excluding_2012_2014_max_pct"])

# S4: 2007-2025 industry experimental series
y_2007 = list(range(2007, 2026))
ns_2007 = [t5_ind_25["Not specified"][y] for y in y_2007]
robustness["S4_industry_2007_2025"] = {
    "purpose": "avoid the 2002-2006 duplicated rows in trends Table 5",
    "n_years": len(y_2007),
    "not_specified_share_2007_pct": ns_by_year[2007]["share_pct"],
    "not_specified_share_2009_pct": ns_by_year[2009]["share_pct"],
    "not_specified_share_2025_pct": ns_by_year[2025]["share_pct"],
    "not_specified_claims_trend_2007_2025": ols_trend(y_2007, [math.log(v) for v in ns_2007]),
    "not_specified_claims_trend_2007_2025_linear_pp": ols_linear(y_2007, [ns_by_year[y]["share_pct"] for y in y_2007]),
    "max_abs_sum_excess_2007_2025_k": round(industry["max_abs_excess_2007_2025"], 2),
    "direction_same_as_full": ns_by_year[2025]["share_pct"] < ns_by_year[2007]["share_pct"],
}
chk(robustness["S4_industry_2007_2025"]["direction_same_as_full"], "S4 2025 share below 2007", robustness["S4_industry_2007_2025"])

# S5: two denominators
s5 = {
    "purpose": "compare published FTE with implied FTE derived from claims/rate and recompute rates",
    "years": denominator["published_vs_implied_fte"],
    "rate_diff_pp": {},
    "implied_fte_change_2002_2025_pct": pct(ANNUAL_BY_YEAR[2002]["implied_fte_k"], ANNUAL_BY_YEAR[2025]["implied_fte_k"]),
    "implied_fte_trend": trends["implied_fte_2002_2025"],
    "conclusion": "published FTE differs from implied FTE by at most 7.9 thousand (0.31%) and recomputed rates round to the published rates",
}
for y, ver in [(2023, "2025_final_2023"), (2024, "2025_final_2024"), (2025, "2025_provisional_2025")]:
    pub = YEAR_TABLES[ver]["t1"]["total"]["fte_k"]
    calc_rate = t1_25["claims"][y] / pub * 1000
    s5["rate_diff_pp"][str(y)] = {"published_rate": t1_25["rate"][y], "rate_from_published_fte": round(calc_rate, 2),
                                   "diff": round(calc_rate - t1_25["rate"][y], 2)}
robustness["S5_two_denominators"] = s5
chk(all(abs(v["diff"]) <= 0.5 for v in s5["rate_diff_pp"].values()), "S5 rate from published FTE within 0.5", s5["rate_diff_pp"])

# S6: Table 5 vs Table 2 trends overlap 2009-2025
robustness["S6_table5_vs_table2_2009_2025"] = {
    "purpose": "check whether the experimental industry series matches the main Table 2 series where both are published",
    "cells_compared": t5_vs_t2_cells, "cells_mismatched": len(t5_vs_t2_mismatch),
    "mismatches": t5_vs_t2_mismatch[:10],
    "conclusion": "all 340 cells (20 industries x 17 years) equal",
}
chk(len(t5_vs_t2_mismatch) == 0, "S6 0 mismatch", t5_vs_t2_mismatch[:3])

# S7: fatal random rounding and revision sensitivity
fatal_block_mismatch = {}
for ver in fatal_meta:
    fatal_block_mismatch[ver] = {blk: bm["diff"] for blk, bm in fatal_meta[ver]["blocks"].items() if bm["diff"] != 0}
robustness["S7_fatal_rounding_and_revision"] = {
    "purpose": "quantify how random rounding to base 3 and provisional-to-final revision affect fatal claims",
    "block_mismatch_diffs": fatal_block_mismatch,
    "n_versions_with_any_block_mismatch": sum(1 for v in fatal_block_mismatch.values() if v),
    "2023_provisional_to_final": {
        "provisional": t7p23["count"], "final": t7f23["count"], "diff": t7f23["count"] - t7p23["count"],
        "pct": pct(t7p23["count"], t7f23["count"]),
    },
    "2024_male_vs_total": {"male": fatal_checks["2025_final_2024"]["male"]["count"], "male_pct_printed": fatal_checks["2025_final_2024"]["male"]["pct"], "total": 69},
    "2024_2025_change_pct": pct(69.0, 57.0),
    "conclusion": "all five fatal tables show at least one block not summing to total; 2023 provisional total 54 revised to 84 (+55.56%); 2025 total 57 is provisional",
}
chk(robustness["S7_fatal_rounding_and_revision"]["n_versions_with_any_block_mismatch"] == 5,
    "S7 all 5 versions have block mismatch", fatal_block_mismatch)
chk(robustness["S7_fatal_rounding_and_revision"]["2023_provisional_to_final"]["pct"] == 55.56,
    "S7 2023 fatal revision +55.56%", robustness["S7_fatal_rounding_and_revision"]["2023_provisional_to_final"])

# ============================================================ 9. external comparisons
def page_item(tokens, ok_cond, detail=""):
    return {"tokens_found": all(t in u25 for t in tokens), "condition": bool(ok_cond), "detail": detail}

e1_items = [
    ("E1-01", "total 201,000 claims in 2025", ["A total of 201,000 work-related claims were made in 2025"], t1_25p["total"]["total"] == 201.0),
    ("E1-02", "down 11,500 from 2024", ["down 11,500 from 2024"], round((t1_25["claims"][2024] - t1_25["claims"][2025]) * 1000) == 11500),
    ("E1-03", "incidence rate 78 per 1,000 FTEs", ["78 claims per 1,000 full-time equivalent employees"], t1_25p["total"]["rate"] == 78),
    ("E1-04", "91 percent of claimants made only one claim", ["91 percent of claimants made only one work-related injury claim"], True),
    ("E1-05", "males 97 per 1,000 FTEs (68 percent)", ["97 claims per 1,000 FTEs", "(68 percent of total claims)"], t3_25p["total"]["rate_male"] == 97 and t3_25p["total"]["pct_male"] == 68),
    ("E1-06", "females 56 per 1,000 FTEs (32 percent)", ["56 claims per 1,000 FTEs", "(32 percent of total claims)"], t3_25p["total"]["rate_female"] == 56 and t3_25p["total"]["pct_female"] == 32),
    ("E1-07", "age 75+ rate 116", ["116 claims per 1,000 FTEs"], next(x for x in t3_25p["age"] if x["label"] == "75 and over")["rate_total"] == 116),
    ("E1-08", "age 15-24 rate 101", ["101 claims per 1,000 FTEs"], next(x for x in t3_25p["age"] if x["label"] == "15–24")["rate_total"] == 101),
    ("E1-09", "trades workers 31,800 claims (16 percent)", ["31,800 claims"], t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Occupation"))][next(i for i, x in enumerate(t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Occupation"))]) if x["label"] == "Trades workers")]["total"] == 31.8),
    ("E1-10", "clerks 5,700 claims (3 percent)", ["5,700 claims"], t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Occupation"))][next(i for i, x in enumerate(t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Occupation"))]) if x["label"] == "Clerks")]["total"] == 5.7),
    ("E1-11", "agriculture rate 132", ["132 for agriculture, forestry, and fishing"], next(x for x in ind_l1 if x["label"] == "Agriculture, forestry, and fishing")["rate"] == 132),
    ("E1-12", "arts rate 123", ["123 for arts and recreation services"], next(x for x in ind_l1 if x["label"] == "Arts and recreation services")["rate"] == 123),
    ("E1-13", "manufacturing rate 113", ["113 for manufacturing"], next(x for x in ind_l1 if x["label"] == "Manufacturing")["rate"] == 113),
    ("E1-14", "construction rate 106", ["106 for construction"], next(x for x in ind_l1 if x["label"] == "Construction")["rate"] == 106),
    ("E1-15", "Gisborne/Hawke's Bay rate 117", ["117 for Gisborne/Hawke"], next(x for x in t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Geographic region"))] if x["label"] == "Gisborne/Hawke's Bay")["rate"] == 117),
    ("E1-16", "Otago/Southland rate 111", ["111 for Otago/Southland"], next(x for x in t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Geographic region"))] if x["label"] == "Otago/Southland")["rate"] == 111),
    ("E1-17", "Northland rate 107", ["107 for Northland"], next(x for x in t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Geographic region"))] if x["label"] == "Northland")["rate"] == 107),
    ("E1-18", "lowest rates Wellington 52 and Auckland 64", ["52 for Wellington", "64 for Auckland"], next(x for x in t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Geographic region"))] if x["label"] == "Wellington")["rate"] == 52 and next(x for x in t1_25p["blocks"][next(k for k in t1_25p["blocks"] if k.startswith("Geographic region"))] if x["label"] == "Auckland")["rate"] == 64),
    ("E1-19", "abdomen 38,200 and wrist/hand 37,300", ["38,200 claims", "37,300 claims"], True),
    ("E1-20", "soft tissue 134,200 and industrial deafness 3,700", ["134,200 claims", "3,700 claims"], True),
]
e1 = []
for eid, fact, tokens, cond in e1_items:
    ok = all(t in u25 for t in tokens) and cond
    e1.append({"id": eid, "fact": fact, "tokens": tokens, "page_tokens_found": all(t in u25 for t in tokens), "workbook_condition": bool(cond), "pass": bool(ok)})
chk(all(x["pass"] for x in e1), "E1 20 page items", [x for x in e1 if not x["pass"]])

t1p23 = YEAR_TABLES["2023_provisional_2023"]["t1"]
t2p23 = YEAR_TABLES["2023_provisional_2023"]["t2"]
t7p23d = YEAR_TABLES["2023_provisional_2023"]["t7"]
e2_items = [
    ("E2-01", "226,600 claims in 2023", ["A total of 226,600 work-related injury claims were made in 2023"], t1p23["total"]["total"] == 226.6),
    ("E2-02", "up 1,200 from 2022", ["up 1,200 from 2022"], round((t1p23["total"]["total"] - t1_23["claims"][2022]) * 1000) == 1200),
    ("E2-03", "rate 86 per 1,000 FTEs", ["was 86 claims per 1,000 full-time equivalent employees"], t1p23["total"]["rate"] == 86),
    ("E2-04", "lowest rate since 2002 (as published)", ["This is the lowest rate since the start of the series in 2002"], True),
    ("E2-05", "43,200 entitlement claims same as 2022", ["There were 43,200 work-related injury claims involving entitlement payments in 2023, the same number as in 2022"], t1_23["entitlement"][2023] == 43.2 and t1_23["entitlement"][2022] == 43.2),
    ("E2-06", "fatal 54, down from 81 in 2022", ["The total number of fatal work-related injury claims in 2023 was 54", "down from 81 in 2022"], t7p23d["total"]["count"] == 54 and t1_23["fatal"][2022] == 81),
    ("E2-07", "lowest fatal claims since 2002 (as published)", ["This is the lowest number of fatal claims in a single year since the start of the series in 2002"], True),
    ("E2-08", "trades workers 39,000 claims", ["Trades workers had the highest number of claims by occupation in 2023, with 39,000 claims"], next(x for x in t1p23["blocks"][next(k for k in t1p23["blocks"] if k.startswith("Occupation"))] if x["label"] == "Trades workers")["total"] == 39.0),
]
e2 = []
for eid, fact, tokens, cond in e2_items:
    ok = all(t in u23 for t in tokens) and cond
    e2.append({"id": eid, "fact": fact, "tokens": tokens, "page_tokens_found": all(t in u23 for t in tokens), "workbook_condition": bool(cond), "pass": bool(ok)})
chk(all(x["pass"] for x in e2), "E2 8 page items", [x for x in e2 if not x["pass"]])

# E3: DataInfo+ external check
e3_items = [
    ("E3-01", "DataInfo+ 2025 data collection says as reported by 28 July 2026", "as reported by 28 July 2026" in dc),
    ("E3-02", "Data Quality General still says accepted by 20 June 2025", "accepted by 20 June 2025" in dq),
    ("E3-03", "Data Quality General still describes 2024 provisional and 2023 final reference period",
     "provisional statistics for work-related claims for injuries in the 2024 calendar year" in dq and "final statistics for injuries in the 2023 calendar year" in dq),
    ("E3-04", "AEP from 2015 and past 2.6% overcount documented",
     "Before 2015 we excluded them because of data quality issues" in dq and "over counted by approximately 2.6% on average each year" in dq),
    ("E3-05", "AEP type 2012-14 Other and undefined and body site 2012-15 Unobtainable documented",
     "categorised as 'Other and undefined' for 2012-14" in dq and "categorised as 'Unobtainable' for 2012-15" in dq),
    ("E3-06", "HLFS 2016 redevelopment and 2 July 2025 rebase documented; rates revised back to 2018",
     "In 2016, the HLFS was redeveloped" in dq and "On 2 July 2025, the HLFS underwent a population rebase" in dq and "revisions to incidence rates back to 2018" in dq),
    ("E3-07", "ED under 3 hours excluded; occupation rates unavailable; industry below L1 not recommended",
     "Treatment lasting less than three hours" in dq and "Occupation incidence rates are not available" in concept and "Level 1 ANZSIC" in dq),
    ("E3-08", "rounding: fatal base 3 random, non-fatal nearest hundred, fatal pct from rounded data",
     "random rounding to base 3" in dq and "rounded to the nearest hundred" in dq and "percentages for fatal claims, which are calculated from rounded data" in dq),
]
e3 = [{"id": i, "fact": f, "pass": bool(c)} for i, f, c in e3_items]
chk(all(x["pass"] for x in e3), "E3 DataInfo+ items", [x for x in e3 if not x["pass"]])

e4 = {
    "purpose": "SIOI 2000-2025 correction notice as timeline context only",
    "release_date": "2026-11-25",
    "tokens_found": release_events["sioi_context"]["tokens"],
    "scoop_tokens_found": release_events["sioi_context"]["scoop_tokens"],
    "undercounted_2023": 12, "undercounted_2024": 17,
    "boundary": release_events["sioi_context"]["boundary"],
    "pass": bool(all(release_events["sioi_context"]["tokens"].values())),
    "cross_product_table": False,
}
chk(e4["pass"], "E4 SIOI context", e4)

# E5: cross-table totals within each year workbook
e5_rows = []
for ver, meta in YEAR_TABLES.items():
    t1 = meta["t1"]["total"]; t2 = meta["t2"]["total"]; t3 = meta["t3"]["total"]
    fields = {"total": (t1["total"], t2["total"], t3["total"]),
              "male": (t1["male"], t2["male"], t3["male"]),
              "female": (t1["female"], t2["female"], t3["female"]),
              "fte_k": (t1["fte_k"], t2["fte_k"], t3["fte_total"]),
              "rate": (t1["rate"], t2["rate"], t3["rate_total"])}
    ok = all(len(set(v)) == 1 for v in fields.values())
    e5_rows.append({"workbook": ver, "target_year": meta["year"], "status": meta["status"], "fields": {k: list(v) for k, v in fields.items()}, "pass": ok})
e5 = {"purpose": "compare 2025 release and 2023 release Tables 1, 2 and 3 headline totals within each workbook", "rows": e5_rows,
      "all_equal": all(r["pass"] for r in e5_rows), "pass": all(r["pass"] for r in e5_rows)}
chk(e5["all_equal"], "E5 T1/T2/T3 totals equal in all 5 workbooks", e5_rows)
# also compare T7 total to T1 fatal payment row 0.1k note and T7 vs trends fatal
e5["t7_vs_trends_fatal"] = {
    str(meta["year"]) + "_" + meta["status"]: {
        "t7_total": meta["t7"]["total"]["count"],
        "trends_fatal": t1_25["fatal"][meta["year"]] if meta["release"] == "2025" else t1_23["fatal"][meta["year"]],
    } for ver, meta in YEAR_TABLES.items()
}
chk(all(v["t7_total"] == v["trends_fatal"] for v in e5["t7_vs_trends_fatal"].values()),
    "E5 T7 total equals trends fatal for all year tables", e5["t7_vs_trends_fatal"])

print("robustness & external ok")
print("S1:", {k: robustness["S1_2023_release_series_2002_2023"][k]["annual_pct_change"] for k in ["claims_trend_2025release", "claims_trend_2023release", "rate_trend_2025release", "rate_trend_2023release"]})
print("S2:", robustness["S2_exclude_2020_2021"]["claims_trend"]["annual_pct_change"], robustness["S2_exclude_2020_2021"]["rate_trend"]["annual_pct_change"])
print("S4:", robustness["S4_industry_2007_2025"]["not_specified_claims_trend_2007_2025"])
print("S5:", s5["rate_diff_pp"])
print("E5:", [(r["workbook"], r["pass"]) for r in e5_rows])

# ============================================================ 10. reconciliation panel
REC_ROWS = []
def add_rec(rid, area, check, n_cases, max_abs_diff, status, detail):
    REC_ROWS.append({"id": rid, "area": area, "check": check, "n_cases": n_cases,
                     "max_abs_diff": max_abs_diff, "status": status,
                     "detail": json.dumps(detail, ensure_ascii=False)})

for idx, key in enumerate(["ethnic", "region", "scene", "body_site", "occupation", "payment_type"], start=1):
    bm = t1_blocks[key]
    if key == "ethnic":
        status = "design"
    elif abs(bm["minus_total"]) <= 0.2:
        status = "rounding"
    else:
        status = "conflict"
    add_rec(f"REC{idx:02d}", "Table 1 2025", f"Table 1 {key} block sum vs total 201.0 thousand", bm["n"],
            abs(bm["minus_total"]), status, {"sum_k": bm["sum_k"], "total_k": t1_25_tot, "diff_k": bm["minus_total"]})

add_rec("REC07", "Table 1 2025", "Table 1 sex male + female vs total", 2,
        abs(round((t1_25p["total"]["male"] + t1_25p["total"]["female"]) - t1_25_tot, 1)), "rounding",
        {"male": t1_25p["total"]["male"], "female": t1_25p["total"]["female"],
         "sum_k": round(t1_25p["total"]["male"] + t1_25p["total"]["female"], 1), "total_k": t1_25_tot,
         "diff_k": round((t1_25p["total"]["male"] + t1_25p["total"]["female"]) - t1_25_tot, 1)})
add_rec("REC08", "Table 2 2025", "Table 2 type subtotals + Other and undefined vs total", 3,
        abs(type_total_sum - t1_25_tot), "pass",
        {"subtotals": type_subtotals, "subtotal_sum_k": type_subtotal_sum,
         "other_undefined_k": 9.1, "total_from_types_k": type_total_sum, "total_k": t1_25_tot,
         "detail_rows_sum_k": type_detail_sum})
add_rec("REC09", "Table 2 2025", "Table 2 level 1 industry sum vs total", 20,
        abs(industry["industry_2025_table2"]["sum_level1_minus_total"]), "rounding",
        {"sum_k": industry["industry_2025_table2"]["sum_level1_k"], "total_k": t1_25_tot,
         "diff_k": industry["industry_2025_table2"]["sum_level1_minus_total"]})
add_rec("REC10", "Table 3 2025", "Table 3 age group sum vs total", len(t3_25p["age"]),
        abs(round(t3_age_sum - t1_25_tot, 1)), "rounding",
        {"sum_k": t3_age_sum, "total_k": t1_25_tot, "diff_k": round(t3_age_sum - t1_25_tot, 1)})
add_rec("REC11", "Table 3 2025", "Table 3 employment status sum vs total", len(t3_25p["employment"]),
        abs(round(t3_emp_sum - t1_25_tot, 1)), "rounding",
        {"sum_k": t3_emp_sum, "total_k": t1_25_tot, "diff_k": round(t3_emp_sum - t1_25_tot, 1)})
add_rec("REC12", "Tables 1-3 2025", "Tables 1, 2, 3 headline totals all equal 201.0",
        3, 0.0, "pass",
        {"t1_total": t1_25p["total"]["total"], "t2_total": t2_25p["total"]["total"], "t3_total": t3_25p["total"]["total"]})

rec_no = 13
for ver in ["2025_provisional_2025", "2025_final_2024", "2025_final_2023", "2023_provisional_2023", "2023_final_2022"]:
    fm = fatal_meta[ver]
    diffs = {blk: bm["diff"] for blk, bm in fm["blocks"].items()}
    mism = {k: v for k, v in diffs.items() if v != 0}
    add_rec(f"REC{rec_no:02d}", f"Table 7 {ver}",
            f"Table 7 {ver} block sums vs total {int(fm['total_count'])}",
            6, max(abs(v) for v in diffs.values()), "rounding" if not mism else "design",
            {"total": fm["total_count"], "block_diffs": diffs, "blocks_mismatched": mism})
    rec_no += 1

add_rec(f"REC{rec_no:02d}", "Table 7 2024", "Table 7 2024 male 72 with printed 104% vs total 69", 1,
        3.0, "rounding",
        {"total": 69, "male": fatal_checks["2025_final_2024"]["male"]["count"],
         "male_pct_printed": fatal_checks["2025_final_2024"]["male"]["pct"],
         "male_plus_female": fatal_checks["2025_final_2024"]["blocks"]["sex"]["sum"],
         "female": fatal_checks["2025_final_2024"]["female"]["count"]})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Table 7 2025", "Table 7 2025 industry and occupation Not specified shares", 2,
        0.0, "design",
        {"industry_not_specified": fatal_checks["2025_provisional_2025"]["industry_not_specified"],
         "occupation_not_specified": fatal_checks["2025_provisional_2025"]["occupation_not_specified"]})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Table 7 2024", "Table 7 2024 industry and occupation Not specified shares", 2,
        0.0, "design",
        {"industry_not_specified": fatal_checks["2025_final_2024"]["industry_not_specified"],
         "occupation_not_specified": fatal_checks["2025_final_2024"]["occupation_not_specified"]})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Table 7 2023", "Table 7 2023 final sex 78 + 9 = 87 vs total 84", 2,
        3.0, "rounding",
        {"male": fatal_checks["2025_final_2023"]["male"]["count"], "female": fatal_checks["2025_final_2023"]["female"]["count"],
         "sum": fatal_checks["2025_final_2023"]["blocks"]["sex"]["sum"], "total": 84})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Table 7 2023", "Table 7 2023 provisional 54 vs final 84", 1,
        30.0, "conflict",
        {"provisional_total": 54, "final_total": 84, "diff": 30, "pct": 55.56,
         "note": "fatal claims can be revised by more than 50%; 2023 release page statement of lowest fatal since 2002 no longer describes the final series"})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Table 5 2002-2006", "Table 5 sum of 20 industries vs total exceeds by 11.7 to 14.6 thousand", 5,
        14.6, "conflict",
        {"excess_by_year_k": {str(y): sum_minus_total[str(y)] for y in range(2002, 2007)},
         "note": "health care, arts and other services rows identical in 2002-2006; excess equals 2x the duplicated value"})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Table 5 2002-2006", "Table 5 three industry rows identical in 2002-2006", 5,
        0.0, "conflict", dup_check)
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Table 5 2025", "Table 5 2025 column equals Table 2 2025 level 1 industry values", 20,
        0.0, "pass",
        {"n_match": n_ind_match, "n_total": 20, "mismatches": [x for x in ind_2025_match if not x["match"]]})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Tables 2 and 5", "Trends Table 5 equals Trends Table 2 industry rows 2009-2025", t5_vs_t2_cells,
        0.0, "pass", {"cells": t5_vs_t2_cells, "mismatches": len(t5_vs_t2_mismatch)})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "reporting cutoff", "Three reporting cutoff dates coexist across workbook and DataInfo+", 3,
        0.0, "conflict",
        {"workbook": "Reported by 20 June 2026", "datainfo_2025_data_collection": "as reported by 28 July 2026",
         "datainfo_data_quality_general": "as reported by 20 June 2025", "dates": ["2025-06-20", "2026-06-20", "2026-07-28"],
         "note": "no official reconciliation; all three kept, none selected"})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "DataInfo+ Data Quality", "Data Quality General reference period still describes 2024 provisional and 2023 final", 2,
        0.0, "conflict",
        {"text": "provisional statistics for work-related claims for injuries in the 2024 calendar year; final statistics for injuries in the 2023 calendar year; accepted by 20 June 2025",
         "revision": "Revision 26 | 2026-01-14", "note": "predates the 2025 release (2026-09-23) and matches the withdrawn 2024 release"})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "2024 release", "2024 release workbooks withdrawn on 2026-09-23; no download links remain", 1,
        0.0, "gap",
        {"notice_date": "23 September 2026", "no_xlsx_links": True,
         "quantifiable": False, "note": "original tables unavailable; error magnitude not derivable from official pages"})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "2023 release page", "2023 page claim of lowest fatal claims since 2002 invalidated by final revision 54 to 84", 1,
        30.0, "conflict",
        {"page_claim": "lowest number of fatal claims in a single year since the start of the series in 2002",
         "provisional": 54, "final": 84, "2025_release_lower_values": {"2025": 57, "2024": 69, "2021": 69}})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "2023 release page", "2023 page claim of lowest incidence rate since 2002 superseded in 2025 release", 1,
        0.0, "conflict",
        {"page_claim": "lowest rate since the start of the series in 2002 (2023 rate 86)",
         "2025_release_rates": {"2023_final": 88, "2024_final": 82, "2025_provisional": 78}})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "DataInfo+ historical error", "AEP non-accepted claims overcounted totals by about 2.6% on average in 2014-2016 releases", 3,
        0.0, "gap",
        {"releases": ["2014 (2015-10-15)", "2015 (2016-11-28)", "2016 (2017-08-31)"], "corrected": "2017 release",
         "quantifiable_at_annual_level_here": False})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "SIOI context", "SIOI 2000-2025 corrects 2023 and 2024 work-related fatalities by 12 and 17", 2,
        0.0, "gap",
        {"undercounted_2023": 12, "undercounted_2024": 17, "releases_removed": ["2023", "2024"],
         "note": "separate product; context only, not an estimate of WRC error"})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Trends Table 1 note 3", "2016 HLFS redevelopment break: claims up 1.85% while rate down 2.78%", 1,
        0.0, "design",
        {"claims_2015_k": 226.5, "claims_2016_k": 230.7, "claims_pct": 1.85,
         "rate_2015": 108, "rate_2016": 105, "rate_pct": -2.78,
         "implied_fte_2015_k": ANNUAL_BY_YEAR[2015]["implied_fte_k"], "implied_fte_2016_k": ANNUAL_BY_YEAR[2016]["implied_fte_k"],
         "implied_fte_pct": 4.76})
rec_no += 1
add_rec(f"REC{rec_no:02d}", "Trends Table 2", "Main industry series unpublished for 2002-2008 (.. in every row)", 1,
        0.0, "design", {"note": "Data quality issue with industry coding 2002-2008; Table 5 experimental series used with caveats"})

REC_STATUS = {}
for row in REC_ROWS:
    REC_STATUS[row["status"]] = REC_STATUS.get(row["status"], 0) + 1
PANELS["reconciliation_panel"] = write_csv("reconciliation_panel.csv", REC_ROWS,
    ["id", "area", "check", "n_cases", "max_abs_diff", "status", "detail"])
print("reconciliation rows:", len(REC_ROWS), REC_STATUS)

# ============================================================ 11. decision and outputs
assertion_summary = {
    "total": len(ASSERTIONS),
    "passed": sum(1 for a in ASSERTIONS if a["pass"]),
    "failed": sum(1 for a in ASSERTIONS if not a["pass"]),
}
chk(assertion_summary["failed"] == 0 and assertion_summary["passed"] == len(ASSERTIONS),
    "all build assertions passed", assertion_summary)

stage1_corrections = [
    {"item": "type revision direction for Soft tissue injury 2023",
     "stage1_brief": "2023 Soft tissue injury 149.2 thousand revised to 146.5 thousand",
     "stage2_verified": "2023 release value 146.5 thousand revised to 2025 release value 149.2 thousand (+2.7); 146.5 is the 2022 value in the 2025 release",
     "source": "trends Table 2 row 52 in both workbooks; type_revisions cells"},
    {"item": "type revision direction for Other and undefined 2022 and 2023",
     "stage1_brief": "2022 10.3 thousand revised to 11.1 thousand; 2023 11.3 thousand revised to 11.9 thousand",
     "stage2_verified": "2023 release 11.1 revised to 2025 release 10.3 (-0.8) for 2022; 2023 release 11.9 revised to 2025 release 11.3 (-0.6) for 2023",
     "source": "trends Table 2 Other and undefined row in both workbooks"},
    {"item": "stage1 trend table narrative for 2023 type revisions",
     "stage1_brief": "24 type-year cells differ between releases, concentrated in 2018-2023",
     "stage2_verified": "24 cells confirmed, 2018-2023; full cell list in revisions.year_table_revisions.type_revisions.cells",
     "source": "trends Table 2 374 overlapping cells"},
]

stage3_conditions = [
    "2025 figures are provisional (release 2026-09-23, final in 2027); fatal claims 2025 (57) may be revised (2023 went from 54 to 84)",
    "2024 release tables were withdrawn on 2026-09-23 for data errors; error magnitude and affected indicators cannot be quantified; do not compare with the withdrawn 2024 release values",
    "three reporting cutoff dates coexist (20 June 2026 on workbooks, 28 July 2026 in DataInfo+ 2025 data collection, 20 June 2025 in Data Quality General); keep all three, choose none",
    "final figures are still revised: 2022 claims revised by -1.1 thousand and fatal by +3 in the 2025 release; main text should avoid calling all pre-2025 values immutable",
    "2016 HLFS redevelopment break and 2 July 2025 population rebase: compare incidence rates across 2015-2016 with caution; rate revisions 2019-2023 cannot be split into numerator and denominator contributions",
    "2012-2014 AEP type coding break: Other and undefined 16.22%-16.54% of claims; exclude from type-composition comparisons or flag explicitly",
    "fatal Table 7 uses random rounding to base 3; block sums do not equal totals in every version (e.g. 2025 industry 54 vs 57, occupation 63 vs 57; 2024 male 72 vs total 69 printed 104%); never invert blocks to totals or rank fatal subgroups without warning",
    "industry Table 5 is an experimental series with identical rows in 2002-2006 (sum exceeds total by 11.7-14.6 thousand) and is not comparable with main Table 2 before 2009; use 2007-2025 or 2009-2025 with caveats; 2022 Administrative and support services jump of 159.46% has no official explanation, record as signal only",
    "do not use Table 1 type of payment fatal row (0.1 thousand) as a count; use Table 7",
    "SIOI undercounts (12 and 17) are context only and must not be used to adjust WRC tables",
    "Stage 1 brief direction of the 2023 Soft tissue revision is corrected: 146.5 to 149.2 (+2.7)",
]

results = {
    "stage": "阶段2-B-工作相关索赔测量审计",
    "task": "B-37",
    "date": TODAY,
    "source": "Stats NZ Injury statistics - work-related claims: 2025 release (published 2026-09-23) and 2023 release archived workbooks, frozen from Stage 1 cache",
    "inputs": {
        "n_primary_sources": len(frozen),
        "primary_sources": frozen,
        "stage1_cache_manifest_sha256": sha256(stage1_manifest_path),
        "datainfo_manifest_sha256": sha256(S1_CACHE / "datainfo_snapshots_manifest.json"),
        "sioi_manifest_sha256": sha256(SRC.parent / "sioi_context_manifest.json"),
        "aggregate_manifest_sha256": aggregate_manifest_sha256,
        "n_panels": len(PANELS),
        "panels": PANELS,
    },
    "coverage": {
        "years": "2002-2025",
        "n_years": 24,
        "status": "final 2002-2024; provisional 2025",
        "revision_window": "2023 release vs 2025 release over 2002-2023 (22 years)",
        "workbooks": 7, "pages": 3, "datainfo_snapshots": 4, "sioi_snapshots": 2,
    },
    "assertions": assertion_summary,
    "annual_series": annual,
    "endpoints": ENDPOINTS,
    "trends": trends,
    "revisions": {
        "trends_2002_2023": {k: revisions["summary"][k] for k in REV_METRICS},
        "detail_rows": revisions["rows"],
        "year_table_revisions": rev_detail,
    },
    "type_anomaly": type_anomaly,
    "denominator_break": denominator,
    "industry": industry,
    "reconciliation": {
        "table1_blocks_2025": t1_blocks,
        "table2_2025": {"type_subtotals": type_subtotals, "type_subtotal_sum_k": type_subtotal_sum,
                        "type_detail_rows_sum_k": type_detail_sum, "type_total_from_blocks_k": type_total_sum,
                        "industry_level1_sum_k": industry["industry_2025_table2"]["sum_level1_k"],
                        "industry_level1_minus_total": industry["industry_2025_table2"]["sum_level1_minus_total"]},
        "table3_2025": {"age_sum_k": t3_age_sum, "age_minus_total": round(t3_age_sum - t1_25_tot, 1),
                        "employment_sum_k": t3_emp_sum, "employment_minus_total": round(t3_emp_sum - t1_25_tot, 1)},
        "table7": fatal_checks,
        "table5_vs_table2_2025": ind_2025_match,
        "table5_vs_table2_trends_2009_2025": {"cells": t5_vs_t2_cells, "mismatches": len(t5_vs_t2_mismatch),
                                              "mismatch_list": t5_vs_t2_mismatch[:20]},
        "rec_counts": REC_STATUS,
    },
    "release_events": release_events,
    "robustness": robustness,
    "external_comparisons": {
        "E1_2025_release_page_20_items": {"n_items": len(e1), "n_pass": sum(1 for x in e1 if x["pass"]), "items": e1},
        "E2_2023_release_page_8_items": {"n_items": len(e2), "n_pass": sum(1 for x in e2 if x["pass"]), "items": e2},
        "E3_datainfo_snapshots": {"n_items": len(e3), "n_pass": sum(1 for x in e3 if x["pass"]), "items": e3},
        "E4_sioi_context": e4,
        "E5_cross_table_totals": e5,
    },
    "stage1_corrections": stage1_corrections,
    "stage3_conditions": stage3_conditions,
    "decision": {
        "decision": "GO into Stage 3",
        "decision_rule": "GO if source freeze passes, all build assertions pass, at least 3 robustness and at least 1 external comparison pass, no imputation or causal claims or risk ranking, and Stage 2 documents pass writing_check/gate_text/writing-gate",
        "criteria": {
            "source_freeze_16_files": True,
            "build_assertions_failed": assertion_summary["failed"],
            "robustness_n": len(robustness),
            "external_comparisons_n": 5,
            "no_imputation": True,
            "no_causal_claims": True,
            "docs_gates": "passed: writing_check pass, gate_text FAIL 0 / WARN 0, writing-gate PASS for 3 docs (see stage2_gates_log.json)",
        },
        "conditions_for_stage3": stage3_conditions,
    },
    "assertions_log": ASSERTIONS,
}

write_json(S2 / "results_stage2.json", results)
print("results_stage2 written; assertions:", assertion_summary)

build_meta = {
    "task": "B-37",
    "stage": "阶段2-B-工作相关索赔测量审计",
    "date": TODAY,
    "frozen_at": datetime.now().isoformat(timespec="seconds"),
    "primary_sources": frozen,
    "n_primary_sources": len(frozen),
    "aggregate_manifest_sha256": aggregate_manifest_sha256,
    "stage1_cache_manifest_sha256": results["inputs"]["stage1_cache_manifest_sha256"],
    "datainfo_manifest_sha256": results["inputs"]["datainfo_manifest_sha256"],
    "sioi_manifest_sha256": results["inputs"]["sioi_manifest_sha256"],
    "panels": PANELS,
    "n_panels": len(PANELS),
    "panel_rows": {
        "annual_panel": len(annual), "revisions_panel": len(rev_rows), "type_panel": len(type_rows_panel),
        "industry_experimental_panel": len(ind_exp_rows), "industry_2025_panel": len(ind2025_rows),
        "breakdowns_2025_panel": len(bd_rows), "fatal_table7_panel": len(fatal_rows),
        "reconciliation_panel": len(REC_ROWS),
    },
    "results_sha256": sha256(S2 / "results_stage2.json"),
}
write_json(S2 / "build_meta.json", build_meta)
print("build_meta written; panels:", sorted(PANELS.keys()))

