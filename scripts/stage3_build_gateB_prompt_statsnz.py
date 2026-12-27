# -*- coding: utf-8 -*-
"""Build Gate B independent review prompts for B-38 (Safety and Health at Work)."""
import hashlib
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
S3 = Path(r"C:\Users\ThinkBook\Desktop\MyAIWork\论文流水线\阶段3-B-工作相关索赔测量审计")
OUT = Path(__file__).resolve().parent
MS = S3 / "Manuscript_en_v1_SHAW.md"
APPX = S3 / "Appendix_en_v1_SHAW.md"

COMMON = """You are a peer reviewer conducting a Gate B independent review for Safety and Health at Work \
(SH@W / SHAW; Elsevier for the Occupational Safety and Health Research Institute, Korea Occupational Safety and \
Health Agency; ISSN 2093-7911; SCIE and SSCI; JCR Q2, 120/445 in 2026; non-Top; IF 3.2; acceptance rate 11%; APC \
covered by OSHRI so authors pay nothing; double-anonymized review; Editorial Manager). The journal's Aims and Scope \
covers the broad field of occupational health and safety, occupational epidemiology, work safety, safety management \
and policy, and analysis of occupational accident and disease data. Guide for Authors: Original Article up to 5,000 \
words including all text, abstract, figures, tables and references; abstract up to 250 words with sections Background, \
Methods, Results, Conclusion; 3-5 keywords in alphabetical order; Vancouver square-bracket numbered references in \
first-appearance order; tables and figures in separate files; figures at least 500 dpi; double-anonymized manuscript \
must contain no author names or affiliations; no prior publication including preprint. The manuscript is a \
retrospective measurement audit of Stats NZ national work-related injury claims statistics (2002-2025), using the 2025 \
release (provisional 2025, updated 2023 and 2024 tables) and the archived 2023 release, plus DataInfo+ metadata. It is \
descriptive and makes no causal claims. Be concrete, terse and evidence-grounded. Do not invent literature, numbers, \
DOIs or reviewer opinions. Respond in English.

"""

FOUR_QUESTIONS = """Answer ALL FOUR questions explicitly, each under its own heading:
Q1. In one sentence, what is the paper's contribution?
Q2. How much better is the paper than the dumbest reasonable benchmark (quoting the 2025 release page: 201,000 claims in \
2025, down 11,500 from 2024, incidence rate 78 per 1,000 FTE, "lowest since 2002", and treating the 2002-2025 series as \
one continuous decline without checking revisions, the 2012-2014 injury-type coding break, the 2015-2016 HLFS \
denominator break, the duplicated 2002-2006 industry rows, random rounding in Table 7, three reporting cutoffs or the \
withdrawn 2024 release)? Does Table 1, Table 2, Figure 1-3 or the Appendix give the comparison? Is the stated \
contribution substantive or only a data-quality checklist?
Q3. Does the strength of the conclusions exceed the evidence? Point to specific sentences if yes. Check that no causal \
or risk-ranking claim is made, that 2025 is consistently labeled provisional, that the withdrawn 2024 release error is \
not quantified, that SIOI undercounts are used only as context, and that the paper does not correct or replace the \
source tables.
Q4. Would Safety and Health at Work accept this kind of paper (scope fit, study type, data type, method, geography)? \
Give a judgement: clear fit / borderline / not fit, with reasons.

Then provide:
- A severity-classified list of issues: P0 (must fix before submission), P1 (major revision), P2 (minor). For each issue \
give a short title, the location, the problem, and a concrete suggested fix. If you find no P0, say "P0: none" explicitly.
- Your overall recommendation: Accept / Minor revision / Major revision / Reject.
- A final line exactly in this format: "P0_REMAINS: yes" or "P0_REMAINS: no".
"""

ROLE_ADV = """ROLE: ADVERSARIAL REVIEWER. Your job is to try to refute the manuscript's main claims and find any \
internal contradiction, arithmetic error, overstatement, hidden causal language, or scope/reporting weakness. Check \
especially: (a) the claim that the incidence-rate decline (-49.35%) is larger than the claims decline (-22.21%) and \
the implied FTE growth (+53.58%); (b) whether the 2012-2014 type excess calculation (105.6 observed, 21.4 expected, \
84.2 excess, 79.7% of observed) is arithmetically right and whether the baseline choice is transparent; (c) whether \
the 2015-2016 and 2018-2025 denominator breaks are correctly described; (d) whether the 2002-2006 industry duplicate \
finding is overstated; (e) whether fatal table rounding is correctly interpreted; (f) whether the three reporting \
cutoff dates and the 23 September 2026 withdrawal are accurately stated; (g) whether the abstract and conclusions \
overclaim relative to a descriptive audit; (h) whether the anonymized manuscript really contains no identifying \
information; (i) whether 5 SHAW self-citations out of 18 references is defensible; (j) scope fit.
"""

ROLE_VERIFY = """ROLE: VERIFICATION REVIEWER. Verify factual, arithmetic and reporting integrity. Check that the \
abstract, main text, Tables 1-2, Figures 1-3, Appendix Tables A1-A7 and STROBE checklist are mutually consistent. \
Check key values: 2002 claims 258.4 thousand, 2025 claims 201.0 thousand (provisional), change -57.4 thousand / \
-22.21%; rate 154 to 78, -49.35%; implied FTE 1,677.9 to 2,576.9 thousand, +53.58%; log-linear trends -0.724% \
(95% CI -0.985 to -0.463) and -2.638% (-2.796 to -2.480); entitled claims 33.4 to 44.6 thousand, share 12.93% to \
22.19%; fatal claims 123 to 57; 2023 revisions claims 226.6 to 228.7 (+2.1, +0.93%), rate 86 to 88, FTE 2,627 to \
2,600 (-1.03%), entitled 43.2 to 47.1 (+9.03%), fatal 54 to 84 (+55.56%); 2022 claims 225.4 to 224.3 (-1.1, -0.49%), \
rate 88 to 89, fatal 81 to 84; 2002-2017 unchanged, 2018-2023 changes in 6 claims years, 4 rate years, 3 entitlement \
years, 5 fatal years; Other and undefined 3.31% (2011), 16.22% (2012), 16.20% (2013), 16.54% (2014), 4.11% (2015), \
4.53% (2025); 105.6/646.9 thousand, expected 21.4, excess 84.2 (79.7%), vs 2015 baseline 26.6 and 79.0; outside \
2012-2014 range 2.79%-4.94%, mean 3.83%; 2015-2016 claims 226.5 to 230.7 (+1.85%), rate 108 to 105 (-2.78%), implied \
FTE 2,097.2 to 2,197.1 (+4.76%); published vs implied FTE +1.1, +1.5, -7.9 thousand in 2023-2025; industry Not \
specified 14.53% in 2025 (29.2/201.0), 24.62% in 2007, 8.21% in 2012; administrative and support services 3.7 to 9.6 \
(+159.46%) in 2021-2022, 7.1 (+91.89%) in 2025; duplicate rows 7.3 each in 2002, sum excess 11.7-14.6 thousand/year \
in 2002-2006, 62.5 total, <=0.3 in 2007-2025; 340 overlapping cells 0 differences; 2025 industry sum 201.1 vs 201.0; \
Table 1 block sums 209.5 (ethnicity), 200.9, 201.1, 200.8, 200.8, 201.0; Table 7 block-minus-total -6 to +6 in 5/5 \
versions; 2025 fatal total 57, industry 54, occupation 63, not specified 27 (47%) and 36 (63%); 2024 male 72 vs total \
69 (104%), female 0; 2023 final 78+9=87 vs 84; three cutoffs 20 June 2026, 28 July 2026, 20 June 2025; 2.6% AEP \
overcount in 2014-2016 releases corrected 2017; S1-S7 and E1-E5; 18 references first-appearance order; 5 SHAW \
self-citations; abstract 238 words; total strict count 3,823 words; 2 main tables; 3 figures; STROBE 33 Reported + 1 \
N/A (6b). Flag any inconsistency you can substantiate. Then answer the four questions and list P0/P1/P2 issues. State \
explicitly whether any P0 remains.
"""

ROLE_SEED = """ROLE: INDEPENDENT NEW-VENDOR REVIEWER. You have not seen earlier reviews. Provide a fresh independent \
assessment: judge whether the audit asks a question of occupational health and safety importance, whether the tables \
and figures support each claim, whether the conclusions are calibrated to the descriptive design and the no-correction \
boundary, whether the references and STROBE mapping are adequate, and whether the manuscript fits Safety and Health at \
Work. Identify the strongest and weakest points and list only issues you can substantiate from the manuscript and \
appendix.
"""


def main():
    ms = MS.read_text(encoding="utf-8")
    app = APPX.read_text(encoding="utf-8")
    for key, role in [("deepseek", ROLE_ADV), ("zhipu", ROLE_VERIFY), ("kimi", ROLE_SEED)]:
        prompt = (COMMON + "\n" + role + "\n" + FOUR_QUESTIONS + "\n\n=== MANUSCRIPT v1 (anonymized) ===\n" + ms
                  + "\n\n=== APPENDIX v1 ===\n" + app + "\n")
        p = OUT / f"gateB_en_v1_prompt_{key}.txt"
        p.write_text(prompt, encoding="utf-8")
        print(key, len(prompt), "chars", hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16])


if __name__ == "__main__":
    main()
