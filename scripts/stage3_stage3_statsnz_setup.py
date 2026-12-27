# -*- coding: utf-8 -*-
"""Stage 3 setup for B-38 Stats NZ work-related claims measurement audit.

Freezes the stage-3 inputs by copying the stage 1/2 cache and the official SHAW
snapshots into the stage-3 directory, records hashes and a fresh (read-only)
lock/ledger snapshot. Does not modify A-lane files, locks or the ledger.
"""
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork")
S1 = ROOT / "论文流水线" / "阶段1-B-工作相关索赔测量审计"
S2 = ROOT / "论文流水线" / "阶段2-B-工作相关索赔测量审计"
S3 = ROOT / "论文流水线" / "阶段3-B-工作相关索赔测量审计"
SHAW_SNAP = ROOT / "论文流水线" / "阶段3-B-工作相关成本测量审计" / "官方快照_SHAW"
SRC = ROOT / "_src" / "round024_statsnz" / "stage3"

for d in [S3 / "figures", S3 / "gate_a_pages", S3 / "_cache", S3 / "_cache" / "official_snapshots",
          S3 / "_cache" / "official_snapshots_shaw", S3 / "_cache" / "panels"]:
    d.mkdir(parents=True, exist_ok=True)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return {"name": str(dst.relative_to(S3)).replace("\\", "/"), "bytes": dst.stat().st_size,
            "sha256": sha256(dst), "source": str(src)}


files = []
# Stage 1 and stage 2 official cache (16 files)
for src_dir in [S1 / "_cache", S2 / "_cache"]:
    for p in sorted(src_dir.iterdir()):
        if p.is_file() and p.name not in ("shaw_aims_scope_snapshot.md", "shaw_guide_snapshot.md"):
            files.append(copy(p, S3 / "_cache" / "official_snapshots" / p.name))
# SHAW official snapshots from B-34 (same-day official pages, preserved byte-for-byte)
for p in sorted(SHAW_SNAP.iterdir()):
    if p.is_file():
        files.append(copy(p, S3 / "_cache" / "official_snapshots_shaw" / p.name))
# Stage 2 panels for figures and number checks
for p in sorted(S2.glob("*panel.csv")):
    files.append(copy(p, S3 / "_cache" / "panels" / p.name))

# Fresh lock + ledger read (read-only)
locks_p = ROOT / "_ops" / "submission-locks.json"
ledger_p = ROOT / "投稿台账.md"
locks = json.loads(locks_p.read_text(encoding="utf-8"))
items = list(locks.get("locks", {}).values())
ledger_lines = ledger_p.read_text(encoding="utf-8").splitlines()
targets = [
    "Safety and Health at Work", "International Journal of Occupational Medicine and Environmental Health",
    "Public Health", "Annals of Work Exposures and Health", "Journal of Occupational Medicine and Toxicology",
    "BMC Public Health", "Occupational and Environmental Medicine", "Occupational Medicine",
    "Journal of Occupational Health", "American Journal of Industrial Medicine", "Industrial Health",
    "Safety Science", "Journal of Safety Research", "Public Health (Elsevier)",
]
lock_summary = {}
for t in targets:
    hits = []
    s = t.lower()
    for it in items:
        outlets = []
        tg = it.get("targets") or {}
        if isinstance(tg, dict):
            outlets.extend(tg.keys())
            outlets.extend(str(v.get("outlet", "")) for v in tg.values() if isinstance(v, dict))
        if any(s in str(o).lower() for o in outlets):
            hits.append({"title": it.get("title"), "state": it.get("state"),
                         "outlets": sorted({str(o) for o in outlets}),
                         "refs": [v.get("ref") for v in tg.values() if isinstance(v, dict)],
                         "locked_at": it.get("locked_at"), "note": str(it.get("note", ""))[:120]})
    lock_summary[t] = {
        "locks_n": len(hits),
        "locked_n": sum(1 for h in hits if str(h.get("state", "")).lower() == "locked"),
        "released_n": sum(1 for h in hits if str(h.get("state", "")).lower() == "released"),
        "locks": hits,
        "ledger_hits": sum(1 for l in ledger_lines if s in l.lower()),
    }
lock_snapshot = {
    "read_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "locks_file": str(locks_p), "ledger_file": str(ledger_p),
    "locks_total": len(items), "locks_updated": locks.get("updated"),
    "sha256_locks": sha256(locks_p), "state_counts": {
        str(st): sum(1 for it in items if str(it.get("state", "")).lower() == st)
        for st in sorted({str(it.get("state", "")).lower() for it in items})
    },
    "ledger_lines": len(ledger_lines), "sha256_ledger": sha256(ledger_p),
    "journals": lock_summary,
}
(S3 / "_cache" / "journal_lock_check_stage3.json").write_text(
    json.dumps(lock_snapshot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

# Cache manifest
manifest = {"stage": "阶段3-B-工作相关索赔测量审计", "task": "B-38",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "n_files": len(files), "files": files,
            "journal_snapshot": {"read_at": lock_snapshot["read_at"],
                                 "sha256_locks": lock_snapshot["sha256_locks"],
                                 "sha256_ledger": lock_snapshot["sha256_ledger"]}}
(S3 / "_cache" / "stage3_cache_manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

print("frozen files", len(files))
for t in ["Safety and Health at Work", "International Journal of Occupational Medicine and Environmental Health", "Public Health"]:
    v = lock_summary[t]
    print(t, "locks", v["locks_n"], "locked", v["locked_n"], "released", v["released_n"], "ledger", v["ledger_hits"])
print("locks", len(items), locks.get("updated"), "ledger lines", len(ledger_lines))
