# -*- coding: utf-8 -*-
"""Render Gate A proof PDF pages to PNG at 110 dpi for page-by-page inspection."""
import os
import sys

import pymupdf

sys.stdout.reconfigure(encoding="utf-8")
S3 = r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-工作相关索赔测量审计"
OUT = os.path.join(S3, "gate_a_pages_v2")
os.makedirs(OUT, exist_ok=True)
for label, pdf in [("Manuscript", "GateA_proof_Manuscript_en_v2_SHAW.pdf"),
                   ("Appendix", "GateA_proof_Appendix_en_v2_SHAW.pdf")]:
    d = pymupdf.open(os.path.join(S3, pdf))
    for i, pg in enumerate(d, 1):
        pix = pg.get_pixmap(dpi=110)
        pix.save(os.path.join(OUT, f"{label}_page_{i:02d}.png"))
    print(label, len(d), "pages")
    d.close()
