# -*- coding: utf-8 -*-
"""Generate the three 600-dpi manuscript figures for the Stats NZ work-related
claims measurement audit (B-38). All plotted values come from the stage-2 panels.
"""
import csv
import hashlib
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

sys.stdout.reconfigure(encoding="utf-8")
S2 = r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段2-B-工作相关索赔测量审计"
S3 = r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-工作相关索赔测量审计"
FIG = os.path.join(S3, "figures")
os.makedirs(FIG, exist_ok=True)

annual = list(csv.DictReader(open(os.path.join(S2, "annual_panel.csv"), encoding="utf-8-sig")))
type_rows = list(csv.DictReader(open(os.path.join(S2, "type_panel.csv"), encoding="utf-8-sig")))
ind_rows = list(csv.DictReader(open(os.path.join(S2, "industry_experimental_panel.csv"), encoding="utf-8-sig")))
fatal_rows = list(csv.DictReader(open(os.path.join(S2, "fatal_table7_panel.csv"), encoding="utf-8-sig")))
res = json.load(open(os.path.join(S2, "results_stage2.json"), encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.6, "axes.titlesize": 8.2,
    "axes.labelsize": 7.6, "xtick.labelsize": 6.6, "ytick.labelsize": 6.6,
    "legend.fontsize": 6.4, "axes.linewidth": 0.7, "savefig.dpi": 600, "figure.dpi": 600,
})
C_BLUE = "#0072B2"
C_ORANGE = "#D55E00"
C_GREEN = "#009E73"
C_GREY = "#7A7A7A"
C_PURPLE = "#CC79A7"


def save(fig, stem):
    png = os.path.join(FIG, stem + ".png")
    tif = os.path.join(FIG, stem + ".tif")
    fig.savefig(png, dpi=600, bbox_inches="tight", facecolor="white")
    fig.savefig(tif, dpi=600, bbox_inches="tight", facecolor="white", pil_kwargs={"compression": "tiff_lzw"})
    plt.close(fig)
    return png, tif


sources = {}

# ---------------------------------------------------------------- Figure 1
years = [int(r["year"]) for r in annual]
claims = [float(r["claims_k"]) for r in annual]
rate = [float(r["rate_per_1000_fte"]) for r in annual]
fte = [float(r["implied_fte_k"]) for r in annual]
fig, axes = plt.subplots(1, 3, figsize=(6.7, 2.45))
for ax, vals, color, ylab, title, fmt in [
    (axes[0], claims, C_BLUE, "Claims (thousands)", "A  Claims", "{:.1f}"),
    (axes[1], rate, C_ORANGE, "Claims per 1,000 FTE", "B  Incidence rate", "{:.0f}"),
    (axes[2], fte, C_GREEN, "Implied FTE (thousands)", "C  Implied FTE", "{:,.0f}"),
]:
    ax.axvspan(2011.5, 2014.5, color="#F0E8E8", zorder=0)
    ax.axvline(2015.5, color="#555555", lw=0.8, ls=(0, (3, 2)), zorder=1)
    ax.plot(years[:-1], vals[:-1], color=color, lw=1.4, marker="o", ms=2.4)
    ax.plot([years[-2], years[-1]], [vals[-2], vals[-1]], color=color, lw=1.0, ls="--")
    ax.plot([years[-1]], [vals[-1]], marker="o", ms=4.0, mfc="white", mec=color, mew=1.2)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_xlabel("Year")
    ax.set_ylabel(ylab)
    ax.set_xlim(2001, 2026.5)
    ax.set_xticks([2002, 2010, 2020, 2025])
    ax.spines[["top", "right"]].set_visible(False)
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.18
    ax.set_ylim(lo - pad, hi + pad)
    ax.annotate(fmt.format(vals[0]), (years[0], vals[0]), textcoords="offset points",
                xytext=(3, 7), fontsize=6.0, color="#222222")
    off = -12 if title.startswith("B") else 7
    ax.annotate(fmt.format(vals[-1]), (years[-1], vals[-1]), textcoords="offset points",
                xytext=(-18 if title.startswith("A") else 2, off), ha="right" if title.startswith("A") else "left",
                fontsize=6.0, color=color, fontweight="bold")
lo0, hi0 = min(claims), max(claims)
axes[0].text(2013, hi0 + (hi0 - lo0) * 0.12, "2012–2014 shaded", ha="center", va="top", fontsize=5.2, color="#7A3B3B")
lo1, hi1 = min(rate), max(rate)
axes[1].text(2015.9, hi1 + (hi1 - lo1) * 0.14, "2015/16 HLFS break", ha="left", va="top", fontsize=5.2, color="#555555")
lo2, hi2 = min(fte), max(fte)
axes[2].text(2015.9, hi2 + (hi2 - lo2) * 0.14, "HLFS redevelopment", ha="left", va="top", fontsize=5.2, color="#555555")
fig.tight_layout(w_pad=1.0)
save(fig, "Figure1")
src1 = os.path.join(FIG, "Figure1_source.csv")
with open(src1, "w", encoding="utf-8", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["year", "claims_k", "rate_per_1000_fte", "implied_fte_k", "status"])
    for r in annual:
        wr.writerow([r["year"], r["claims_k"], r["rate_per_1000_fte"], r["implied_fte_k"], r["status"]])
sources["Figure1"] = {"source_csv": os.path.basename(src1), "n_rows": len(annual),
                      "caption_hint": "Annual claims, incidence rate and implied FTE, 2002-2025; 2025 provisional (open marker)."}

# ---------------------------------------------------------------- Figure 2
other = {int(r["year"]): (float(r["claims_k"]), float(r["share_pct"]))
         for r in type_rows if r["type"] == "Other and undefined"}
ind_ns = {int(r["year"]): (float(r["claims_k"]), float(r["share_pct"]))
          for r in ind_rows if r["industry"] == "Not specified"}
yrs = sorted(other)
vals_share = [other[y][1] for y in yrs]
vals_k = [other[y][0] for y in yrs]
ind_share = [ind_ns[y][1] for y in yrs]

fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.45))
ax = axes[0]
ax.axvspan(2011.5, 2014.5, color="#F6E7DC", zorder=0)
ax.bar([y for y in yrs], vals_k, color="#F0B36B", width=0.72, label="Count (thousand)")
ax.set_xlabel("Year")
ax.set_ylabel("Claims (thousands)")
ax.set_title("A  Type: Other and undefined", loc="left", fontweight="bold")
ax.set_xlim(2001, 2026)
ax.set_xticks([2002, 2010, 2020, 2025])
ax.spines[["top", "right"]].set_visible(False)
ax2 = ax.twinx()
ax2.plot(yrs, vals_share, color=C_ORANGE, lw=1.4, marker="o", ms=2.2, label="Share (%)")
ax2.set_ylabel("Share of annual claims (%)", color=C_ORANGE)
ax2.tick_params(axis="y", colors=C_ORANGE)
ax2.set_ylim(0, 20)
for y, txt in [(2011, "3.31%"), (2014, "16.54%"), (2015, "4.11%"), (2025, "4.53%")]:
    i = yrs.index(y)
    ax2.annotate(txt, (y, vals_share[i]), textcoords="offset points",
                 xytext=(-10, -12) if y == 2011 else (0, 6),
                 ha="center", fontsize=5.7, color=C_ORANGE)
ax.text(2002.3, 36.6, "2012–2014 AEP coding", ha="left", va="top", fontsize=5.2, color="#7A4A20")

ax = axes[1]
ax.axvspan(2001.5, 2006.5, color="#EFEFEF", zorder=0)
ax.plot(yrs, ind_share, color=C_BLUE, lw=1.4, marker="o", ms=2.2)
ax.set_xlabel("Year")
ax.set_ylabel("Not specified share of annual claims (%)")
ax.set_title("B  Industry: Not specified", loc="left", fontweight="bold")
ax.set_xlim(2001, 2026)
ax.set_ylim(0, 28)
ax.set_xticks([2002, 2010, 2020, 2025])
ax.spines[["top", "right"]].set_visible(False)
for y, txt, dy in [(2007, "24.62%", 6), (2012, "8.21%", -11), (2025, "14.53%", 6)]:
    i = yrs.index(y)
    ax.annotate(txt, (y, ind_share[i]), textcoords="offset points", xytext=(0, dy),
                ha="center", fontsize=5.7, color=C_BLUE)
ax.text(2002.2, 3.0, "experimental table:\nidentical rows", ha="left", va="bottom", fontsize=5.0, color="#555555")
fig.tight_layout(w_pad=1.2)
save(fig, "Figure2")
src2 = os.path.join(FIG, "Figure2_source.csv")
with open(src2, "w", encoding="utf-8", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["year", "type_other_undefined_k", "type_other_undefined_share_pct",
                 "industry_not_specified_k", "industry_not_specified_share_pct"])
    for y in yrs:
        wr.writerow([y, other[y][0], other[y][1], ind_ns[y][0], ind_ns[y][1]])
sources["Figure2"] = {"source_csv": os.path.basename(src2), "n_rows": len(yrs),
                      "caption_hint": "Type coding break (Other and undefined) and industry Not specified share."}

# ---------------------------------------------------------------- Figure 3
fatal = {int(r["year"]): float(r["fatal_claims"]) for r in annual}
fy = sorted(fatal)
fv = [fatal[y] for y in fy]
fig, axes = plt.subplots(1, 2, figsize=(6.7, 2.45), gridspec_kw={"width_ratios": [1.25, 1.0]})
ax = axes[0]
ax.plot(fy[:-1], fv[:-1], color=C_PURPLE, lw=1.4, marker="o", ms=2.3)
ax.plot([fy[-2], fy[-1]], [fv[-2], fv[-1]], color=C_PURPLE, lw=1.0, ls="--")
ax.plot([fy[-1]], [fv[-1]], marker="o", ms=4.0, mfc="white", mec=C_PURPLE, mew=1.2)
ax.set_xlabel("Year")
ax.set_ylabel("Fatal claims (n)")
ax.set_title("A  Fatal work-related claims", loc="left", fontweight="bold")
ax.set_xlim(2001, 2026)
ax.set_ylim(0, 205)
ax.set_xticks([2002, 2010, 2020, 2025])
ax.spines[["top", "right"]].set_visible(False)
ax.annotate("123", (2002, 123), textcoords="offset points", xytext=(2, 6), fontsize=5.8)
ax.annotate("171", (2011, 171), textcoords="offset points", xytext=(0, 7), fontsize=5.8)
ax.annotate("57*", (2025, 57), textcoords="offset points", xytext=(-8, -12), ha="right", fontsize=5.8, color=C_PURPLE)
ax.text(2002.5, 190, "*2025 provisional; random rounding to base 3", fontsize=5.2, color="#555555")

# block-minus-total deviations for the 5 table-7 versions
versions = ["2025_provisional_2025", "2025_final_2024", "2025_final_2023",
            "2023_provisional_2023", "2023_final_2022"]
labels = ["2025P", "2024F", "2023F", "2023P", "2022F"]
blocks = ["sex", "age", "ethnic", "region", "industry", "occupation"]
block_labels = ["Sex", "Age", "Ethnicity", "Region", "Industry", "Occupation"]
mat = np.zeros((len(blocks), len(versions)))
for r in fatal_rows:
    if r["block"] in blocks and r["version_id"] in versions:
        mat[blocks.index(r["block"]), versions.index(r["version_id"])] = float(r["block_minus_total"])
ax = axes[1]
im = ax.imshow(mat, cmap="RdBu_r", vmin=-6, vmax=6, aspect="auto")
ax.set_xticks(range(len(versions)))
ax.set_xticklabels(labels)
ax.set_yticks(range(len(blocks)))
ax.set_yticklabels(block_labels)
ax.set_title("B  Table 7 block sum minus total", loc="left", fontweight="bold")
for i in range(len(blocks)):
    for j in range(len(versions)):
        v = int(mat[i, j])
        ax.text(j, i, f"{v:+d}" if v != 0 else "0", ha="center", va="center", fontsize=5.6,
                color="white" if abs(v) >= 3 else "#222222")
ax.tick_params(length=0)
ax.set_xlabel("Release version (P provisional, F final)")
fig.tight_layout(w_pad=1.0)
save(fig, "Figure3")
src3 = os.path.join(FIG, "Figure3_source.csv")
with open(src3, "w", encoding="utf-8", newline="") as fh:
    wr = csv.writer(fh)
    wr.writerow(["version", "block", "block_sum_minus_total"])
    seen_pairs = set()
    for r in fatal_rows:
        pair = (r["version_id"], r["block"])
        if r["block"] in blocks and r["version_id"] in versions and pair not in seen_pairs:
            seen_pairs.add(pair)
            wr.writerow([r["version_id"], r["block"], r["block_minus_total"]])
sources["Figure3"] = {"source_csv": os.path.basename(src3), "n_rows": len(blocks) * len(versions),
                      "caption_hint": "Fatal claims 2002-2025 and Table 7 block-minus-total differences in five versions."}

# manifest
manifest = {"generated_at": "2026-12-27", "dpi": 600, "figures": {}}
for stem in ["Figure1", "Figure2", "Figure3"]:
    entry = sources[stem]
    entry["png_sha256"] = hashlib.sha256(open(os.path.join(FIG, stem + ".png"), "rb").read()).hexdigest()
    entry["tif_sha256"] = hashlib.sha256(open(os.path.join(FIG, stem + ".tif"), "rb").read()).hexdigest()
    entry["source_csv_sha256"] = hashlib.sha256(open(os.path.join(FIG, stem + "_source.csv"), "rb").read()).hexdigest()
    manifest["figures"][stem] = entry
json.dump(manifest, open(os.path.join(FIG, "figure_sources.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=2)
print("figures written:", sorted(os.listdir(FIG)))
