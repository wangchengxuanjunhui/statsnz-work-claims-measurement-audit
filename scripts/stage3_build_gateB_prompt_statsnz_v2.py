# -*- coding: utf-8 -*-
"""Build Gate B v2 re-review prompts for B-38 (SHAW)."""
import hashlib
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
S3 = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-工作相关索赔测量审计")
OUT = Path(__file__).resolve().parent
MS = S3 / "Manuscript_en_v2_SHAW.md"
APPX = S3 / "Appendix_en_v2_SHAW.md"

COMMON = """You are a peer reviewer conducting a Gate B independent review for Safety and Health at Work \
(SH@W / SHAW; Elsevier for OSHRI, KOSA; ISSN 2093-7911; SCIE and SSCI; JCR Q2 120/445 in 2026; non-Top; IF 3.2; \
acceptance 11%; APC covered by OSHRI; double-anonymized review). Scope covers occupational health and safety, \
occupational epidemiology, work safety, safety management and policy, and analysis of occupational accident and disease \
data. Guide for Authors: Original Article up to 5,000 words including all text, abstract, figures, tables and \
references; abstract up to 250 words with sections Background, Methods, Results, Conclusion; 3-5 keywords alphabetical; \
Vancouver square-bracket numbered references in first-appearance order; tables/figures separate files; >=500 dpi; \
double-anonymized manuscript with no author names or affiliations; no prior publication including preprint. The \
manuscript is a retrospective measurement audit of Stats NZ national work-related injury claims statistics (2002-2025), \
using the 2025 release (provisional 2025, updated 2023/2024 tables) and archived 2023 release, plus DataInfo+ metadata. \
It is descriptive and makes no causal claims. Be concrete, terse and evidence-grounded. Do not invent literature, \
numbers, DOIs or reviewer opinions. Respond in English.

"""

VERSION_SUMMARY = """VERSION NOTE: this is v2, revised after three independent Gate B v1 reviews (DeepSeek v4-pro \
adversarial, Zhipu glm-4-flash verification, Kimi K2.6 third vendor). DeepSeek and Kimi reported P0: none. Zhipu \
returned P0_REMAINS: yes with one P0 asking the authors to "clearly state the official cutoff date used for all \
analyses and citations"; because the official products themselves publish three conflicting dates, the audit cannot \
invent a single official date. v2 addresses the concern by stating that all calculations reproduce workbook values as \
published under the 20 June 2026 header (the operative cutoff for the calculations), while the 28 July 2026 and 20 \
June 2025 statements are retained as documented conflicts rather than resolved. Zhipu P1 (estimate the magnitude of \
the withdrawn 2024 release error) is not actionable because no official error magnitude, affected-indicator list, or \
archived workbook exists; estimating it would fabricate data, so v2 explicitly states no imputation. Zhipu P2 (SIOI \
limitations) addressed by a sentence on differing outcomes, denominators and reporting cycles. DeepSeek P1-1 \
(entitlement-share slope mislabeled) fixed: labeled OLS linear slope +0.3395 percentage points/year with 95% CI \
0.2298 to 0.4493. DeepSeek P1-2 (rate decomposition too broad) fixed: most revised years cannot be fully separated; \
2023 published FTE allows approximate separation. DeepSeek P2 items: abstract adds "because of base-3 random rounding"; \
"duplicated rows" changed to "identical values consistent with duplication or misalignment"; "driven mainly by the \
numerator" changed to arithmetic-contribution wording; published-minus-implied FTE direction clarified; Table 2 \
rewritten as an explicit release-page reading vs audited finding benchmark table. P2-8: Appendix Tables A1-A7 are \
labeled supplementary and excluded from main word count, as stated on the title page. P2-9: anonymized manuscript \
contains no author name, affiliation, email, ORCID or GitHub username; the repository URL is only on the title page. \
Kimi P1 (STROBE adaptation) fixed by stating that a supplementary checklist maps all 34 STROBE sub-items to the \
aggregate-table audit, marking individual-participant items as not applicable or recasting them for workbook cells. \
Kimi P2 items fixed: entitlement slope labeled with CI; Appendix Table A4c note that published percentages are rounded \
and may not sum to 100%; Methods states the full-period trend is a descriptive summary across break periods, not a \
smooth underlying process; Data availability states the repository URL will be inserted in the accepted version. \
Main text is now 2,761 words; abstract 246 words; total strict count 4,066 words; 2 main tables; 3 figures; 18 \
references including 5 SHAW self-citations; STROBE 33 Reported + 1 N/A (6b), 33/33 applicable = 100%. Please review v2 \
independently and state whether any P0 remains.
"""

FOUR_QUESTIONS = """Answer ALL FOUR questions explicitly, each under its own heading:
Q1. In one sentence, what is the paper's contribution?
Q2. How much better is the paper than the dumbest reasonable benchmark (quoting the 2025 release page: 201,000 claims in \
2025, down 11,500 from 2024, incidence rate 78 per 1,000 FTE, "lowest since 2002", read as one continuous decline \
without checking revisions, the 2012-2014 injury-type break, the 2015-2016 HLFS denominator break, the 2002-2006 \
industry rows, base-3 random rounding, three reporting cutoffs or the withdrawn 2024 release)? Does Table 1, Table 2, \
Figures 1-3 or the Appendix give the comparison? Is the contribution substantive or only a data-quality checklist?
Q3. Does the strength of the conclusions exceed the evidence? Point to specific sentences if yes. Check no causal or \
risk-ranking claim, 2025 consistently labeled provisional, withdrawn 2024 error not quantified, SIOI used only as \
context, and no correction or replacement of source tables.
Q4. Would Safety and Health at Work accept this kind of paper (scope fit, study type, data type, method, geography)? \
Give a judgement: clear fit / borderline / not fit, with reasons.

Then provide:
- A severity-classified list of issues: P0 (must fix before submission), P1 (major revision), P2 (minor). For each issue \
give a short title, location, problem, and concrete fix. If you find no P0, say "P0: none" explicitly.
- Your overall recommendation: Accept / Minor revision / Major revision / Reject.
- A final line exactly: "P0_REMAINS: yes" or "P0_REMAINS: no".
"""

ROLE_ADV = """ROLE: ADVERSARIAL RE-REVIEWER. You reviewed v1 and raised P1/P2 issues. Verify whether v2 truly \
addresses each of your v1 points and whether the revisions introduced new errors. Focus on the entitlement-share \
slope label and CI, the rate-revision decomposition restriction, the release-vs-audited Table 2, the wording about \
identical 2002-2006 industry rows, the base-3 rounding qualifier in the abstract, the published-implied FTE direction, \
the operative-cutoff sentence, the no-imputation and SIOI sentences, the total word count and anonymization. List any \
remaining P0, P1 or P2 issues only if substantiated. Verify they are resolved or correctly characterized and state \
whether any P0 remains.
"""

ROLE_VERIFY = """ROLE: VERIFICATION REVIEWER. Verify v2 factual, arithmetic and reporting integrity: check abstract, \
main text, Tables 1-2, Figures 1-3, Appendix Tables A1-A7 and STROBE consistency. Check key values: endpoints 258.4 \
to 201.0 thousand (-22.21%), rate 154 to 78 (-49.35%), implied FTE 1,677.9 to 2,576.9 thousand (+53.58%); trends \
-0.724% (-0.985 to -0.463) and -2.638% (-2.796 to -2.480); entitlement 33.4 to 44.6 thousand, share 12.93% to 22.19% \
with OLS slope +0.3395 pp/year (95% CI 0.2298 to 0.4493); fatal 123 to 57; 2023 revisions claims 226.6 to 228.7 \
(+2.1, +0.93%), rate 86 to 88, FTE 2,627 to 2,600 (-1.03%), entitled 43.2 to 47.1 (+9.03%), fatal 54 to 84 (+55.56%); \
2022 claims 225.4 to 224.3 (-1.1, -0.49%), rate 88 to 89, fatal 81 to 84; Other and undefined 3.31% (2011), 16.22% \
(2012), 16.20% (2013), 16.54% (2014), 4.11% (2015), 4.53% (2025), excess 84.2 thousand (79.7%), baseline-2015 excess \
79.0; 2015-2016 claims 226.5 to 230.7 (+1.85%), rate 108 to 105 (-2.78%), implied FTE 2,097.2 to 2,197.1 (+4.76%); \
published FTE exceeded implied by 1.1 (2023) and 1.5 (2024), lower by 7.9 (2025); industry Not specified 14.53% \
(2025), 24.62% (2007), 8.21% (2012); admin support 3.7 to 9.6 (+159.46%), 7.1 (+91.89%); 2002-2006 three rows identical \
(7.3 each in 2002), sum excess 11.7-14.6/year, 62.5 total, <=0.3 in 2007-2025; 340 cells 0 differences; 2025 industry \
sum 201.1 vs 201.0; Table 1 block sums 209.5, 200.9, 201.1, 200.8, 200.8, 201.0; Table 7 block-minus-total -6 to +6 \
in 5/5; 2025 fatal total 57, industry 54, occupation 63, not specified 27 (47%) and 36 (63%); 2024 male 72 vs total 69 \
(104%), female 0; 2023 final 78+9=87 vs 84; cutoffs 20 June 2026, 28 July 2026, 20 June 2025; 2.6% AEP overcount \
2014-2016 corrected 2017; S1-S7; E1-E5; 18 refs first-appearance order; 5 SHAW self-citations; abstract 246 words; \
total strict 4,066 words; 2 tables; 3 figures; STROBE 33 Reported + 1 N/A (6b). Check v2 fixes and list any remaining \
P0/P1/P2. State explicitly whether any P0 remains.
"""

ROLE_SEED = """ROLE: INDEPENDENT NEW-VENDOR REVIEWER. You have not seen the v1 reviews or author responses except \
the version note above. Provide a fresh independent assessment of v2: judge whether the audit asks a question of \
occupational health and safety importance, whether tables and figures support each claim, whether conclusions are \
calibrated to the descriptive design and the no-correction boundary, whether references and STROBE mapping are \
adequate, and whether the manuscript fits Safety and Health at Work. Identify strongest and weakest points and list \
only issues you can substantiate from the manuscript and appendix.
"""


def main():
    ms = MS.read_text(encoding="utf-8")
    app = APPX.read_text(encoding="utf-8")
    for key, role in [("deepseek", ROLE_ADV), ("zhipu", ROLE_VERIFY), ("seed", ROLE_SEED)]:
        prompt = (COMMON + "\n" + VERSION_SUMMARY + "\n" + role + "\n" + FOUR_QUESTIONS
                  + "\n\n=== MANUSCRIPT v2 (anonymized) ===\n" + ms + "\n\n=== APPENDIX v2 ===\n" + app + "\n")
        p = OUT / f"gateB_en_v2_prompt_{key}.txt"
        p.write_text(prompt, encoding="utf-8")
        print(key, len(prompt), "chars", hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16])


if __name__ == "__main__":
    main()
